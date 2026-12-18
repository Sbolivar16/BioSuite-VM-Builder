#!/usr/bin/env bash
set -euo pipefail

# Construye una imagen raw booteable de Ubuntu 24.04 LTS x86_64 con Xubuntu,
# Suite Hub y todas las plataformas de química computacional de Sbolivar16.
# Diseñado para ejecutarse como root en un runner Linux x86_64 (GitHub Actions).

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK_DIR="${WORK_DIR:-/tmp/biosuite-build}"
DISK_SIZE_GB="${DISK_SIZE_GB:-32}"
STUDENT_USER="${STUDENT_USER:-estudiante}"
STUDENT_PASSWORD="${STUDENT_PASSWORD:-suite2026}"
INCLUDE_PYMOL="${INCLUDE_PYMOL:-true}"

CLOUD_IMG_URL="https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img"
CLOUD_IMG="${WORK_DIR}/noble-server-cloudimg-amd64.img"
RAW_DISK="${WORK_DIR}/biosuite-disk.raw"
MNT_DIR="${WORK_DIR}/mnt"

mkdir -p "$WORK_DIR" "$MNT_DIR"

LOOP_DEV=""
cleanup() {
  set +e
  echo "[cleanup] Desmontando sistemas de archivos temporales..."
  sync
  for sub in dev/pts dev proc sys run boot/efi; do
    if mountpoint -q "${MNT_DIR}/${sub}"; then
      umount -lf "${MNT_DIR}/${sub}" || true
    fi
  done
  if mountpoint -q "${MNT_DIR}"; then
    umount -lf "${MNT_DIR}" || true
  fi
  if [ -n "${LOOP_DEV}" ] && [ -b "${LOOP_DEV}" ]; then
    losetup -d "${LOOP_DEV}" || true
  fi
}
trap cleanup EXIT

echo "=== [1/6] Descargando imagen base Ubuntu 24.04 LTS (noble amd64) ==="
if [ ! -f "$CLOUD_IMG" ]; then
  curl -fL --retry 3 --retry-delay 5 -o "$CLOUD_IMG" "$CLOUD_IMG_URL"
fi

echo "=== [2/6] Convirtiendo a disco raw de ${DISK_SIZE_GB} GB ==="
rm -f "$RAW_DISK"
qemu-img convert -f qcow2 -O raw "$CLOUD_IMG" "$RAW_DISK"
rm -f "$CLOUD_IMG"
qemu-img resize -f raw "$RAW_DISK" "${DISK_SIZE_GB}G"

echo "=== [3/6] Asociando dispositivo loop y expandiendo partición raíz ==="
LOOP_DEV="$(losetup -f --show -P "$RAW_DISK")"
echo "Loop device: ${LOOP_DEV}"
partprobe "$LOOP_DEV" || true
sleep 2

# Identificar partición raíz (ext4) y partición EFI (vfat) dinámicamente
ROOT_PART=""
EFI_PART=""
for part in "${LOOP_DEV}"p*; do
  fstype="$(blkid -o value -s TYPE "$part" 2>/dev/null || true)"
  label="$(blkid -o value -s LABEL "$part" 2>/dev/null || true)"
  if [ "$fstype" = "ext4" ] && [ -z "$ROOT_PART" ]; then
    ROOT_PART="$part"
  elif [ "$fstype" = "vfat" ] || [ "$label" = "UEFI" ]; then
    EFI_PART="$part"
  fi
done

if [ -z "$ROOT_PART" ]; then
  echo "ERROR: No se encontró la partición raíz ext4 en ${LOOP_DEV}" >&2
  lsblk -f "$LOOP_DEV"
  exit 1
fi

ROOT_PART_NUM="${ROOT_PART##*p}"
echo "Partición raíz: ${ROOT_PART} (partición #${ROOT_PART_NUM}), EFI: ${EFI_PART:-ninguna}"

sgdisk -e "$LOOP_DEV" || true
growpart "$LOOP_DEV" "$ROOT_PART_NUM" || true
e2fsck -f -y "$ROOT_PART" || true
resize2fs "$ROOT_PART"

echo "=== [4/6] Montando sistema de archivos y preparando chroot ==="
mount "$ROOT_PART" "$MNT_DIR"
if [ -n "$EFI_PART" ]; then
  mkdir -p "${MNT_DIR}/boot/efi"
  mount "$EFI_PART" "${MNT_DIR}/boot/efi"
fi

mount --bind /dev "${MNT_DIR}/dev"
mount --bind /dev/pts "${MNT_DIR}/dev/pts"
mount -t proc proc "${MNT_DIR}/proc"
mount -t sysfs sysfs "${MNT_DIR}/sys"
mount -t tmpfs tmpfs "${MNT_DIR}/run"

# Preservar DNS del host durante el aprovisionamiento en chroot
if [ -L "${MNT_DIR}/etc/resolv.conf" ] || [ -f "${MNT_DIR}/etc/resolv.conf" ]; then
  mv "${MNT_DIR}/etc/resolv.conf" "${MNT_DIR}/etc/resolv.conf.orig" || true
fi
cp /etc/resolv.conf "${MNT_DIR}/etc/resolv.conf"

# Copiar Suite Hub y script de aprovisionamiento al guest
rm -rf "${MNT_DIR}/opt/suite-hub"
mkdir -p "${MNT_DIR}/opt/suite-hub"
cp -r "${REPO_ROOT}/suite-hub/." "${MNT_DIR}/opt/suite-hub/"
cp "${REPO_ROOT}/scripts/chroot_provision.sh" "${MNT_DIR}/tmp/chroot_provision.sh"
chmod +x "${MNT_DIR}/tmp/chroot_provision.sh"

echo "=== [5/6] Ejecutando aprovisionamiento completo dentro del chroot x86_64 ==="
chroot "$MNT_DIR" /usr/bin/env \
  DEBIAN_FRONTEND=noninteractive \
  STUDENT_USER="$STUDENT_USER" \
  STUDENT_PASSWORD="$STUDENT_PASSWORD" \
  INCLUDE_PYMOL="$INCLUDE_PYMOL" \
  LOOP_DEV="$LOOP_DEV" \
  /bin/bash /tmp/chroot_provision.sh

rm -f "${MNT_DIR}/tmp/chroot_provision.sh"

# Restaurar resolv.conf gestionado por systemd-resolved
rm -f "${MNT_DIR}/etc/resolv.conf"
if [ -L "${MNT_DIR}/etc/resolv.conf.orig" ] || [ -f "${MNT_DIR}/etc/resolv.conf.orig" ]; then
  mv "${MNT_DIR}/etc/resolv.conf.orig" "${MNT_DIR}/etc/resolv.conf"
else
  ln -sf ../run/systemd/resolve/stub-resolv.conf "${MNT_DIR}/etc/resolv.conf"
fi

echo "=== [6/6] Rellenando espacio libre con ceros para optimizar tamaño del .ova ==="
df -h "$MNT_DIR"
dd if=/dev/zero of="${MNT_DIR}/zero.fill" bs=16M status=none || true
sync
rm -f "${MNT_DIR}/zero.fill"
sync

echo "Imagen raw lista en: ${RAW_DISK}"
