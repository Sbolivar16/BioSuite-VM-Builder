#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
export LANG=C.UTF-8
export LC_ALL=C.UTF-8

STUDENT_USER="${STUDENT_USER:-estudiante}"
STUDENT_PASSWORD="${STUDENT_PASSWORD:-suite2026}"
INCLUDE_PYMOL="${INCLUDE_PYMOL:-true}"

echo ">>> [1/10] Configurando sistema base y repositorios APT..."
# Evitar que los scripts postinst intenten arrancar servicios dentro del chroot
cat << 'EOF' > /usr/sbin/policy-rc.d
#!/bin/sh
exit 101
EOF
chmod +x /usr/sbin/policy-rc.d

apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates curl gnupg wget git sudo locales tzdata \
  software-properties-common dbus-x11 xdg-utils

add-apt-repository -y universe || true
add-apt-repository -y multiverse || true

locale-gen es_ES.UTF-8 en_US.UTF-8
update-locale LANG=es_ES.UTF-8

# Agregar repositorio oficial de Mozilla para Firefox .deb (evita Snap dentro de chroot)
install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://packages.mozilla.org/apt/repo-signing-key.gpg \
  -o /etc/apt/keyrings/packages.mozilla.org.asc
cat << 'EOF' > /etc/apt/sources.list.d/mozilla.list
deb [signed-by=/etc/apt/keyrings/packages.mozilla.org.asc] https://packages.mozilla.org/apt mozilla main
EOF
cat << 'EOF' > /etc/apt/preferences.d/mozilla
Package: *
Pin: origin packages.mozilla.org
Pin-Priority: 1000
EOF

apt-get update

echo ">>> [2/10] Instalando kernel completo, escritorio Xubuntu ligero y VirtualBox Guest Additions..."
# linux-generic asegura controladores DRM vmwgfx (VMSVGA), USB y audio en VirtualBox
apt-get install -y --no-install-recommends \
  linux-generic \
  xubuntu-core \
  lightdm \
  lightdm-gtk-greeter \
  xfce4-terminal \
  thunar \
  mousepad \
  zenity \
  firefox \
  network-manager \
  network-manager-gnome \
  virtualbox-guest-utils \
  virtualbox-guest-x11 \
  mesa-utils \
  libgl1-mesa-dri \
  libgl1 \
  libxrender1 \
  libxext6 \
  libgomp1 \
  libxkbcommon-x11-0 \
  fonts-dejavu \
  build-essential \
  autodock-vina \
  openbabel

if [ "$INCLUDE_PYMOL" = "true" ]; then
  apt-get install -y --no-install-recommends pymol || true
fi

# Establecer LightDM como gestor de pantalla por defecto
echo "/usr/sbin/lightdm" > /etc/X11/default-display-manager
systemctl set-default graphical.target

echo ">>> [3/10] Configurando red (NetworkManager), cloud-init y GRUB para VirtualBox..."
touch /etc/cloud/cloud-init.disabled
rm -f /etc/netplan/50-cloud-init.yaml
cat << 'EOF' > /etc/netplan/01-network-manager-all.yaml
network:
  version: 2
  renderer: NetworkManager
EOF
chmod 600 /etc/netplan/01-network-manager-all.yaml
systemctl enable NetworkManager || true
systemctl disable systemd-networkd-wait-online.service || true

# Asegurar arranque gráfico limpio en VirtualBox VMSVGA (sin consola serie bloqueante)
if [ -f /etc/default/grub ]; then
  sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"/' /etc/default/grub
  sed -i 's/^GRUB_CMDLINE_LINUX=.*/GRUB_CMDLINE_LINUX=""/' /etc/default/grub
  sed -i 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=2/' /etc/default/grub
fi
rm -f /etc/default/grub.d/50-cloudimg-settings.cfg || true
update-grub || true

echo "biosuite-linux" > /etc/hostname
cat << 'EOF' > /etc/hosts
127.0.0.1 localhost
127.0.1.1 biosuite-linux
EOF

echo ">>> [4/10] Creando usuario '${STUDENT_USER}' con inicio de sesión automático..."
if ! id "$STUDENT_USER" >/dev/null 2>&1; then
  useradd -m -s /bin/bash -G sudo,adm,cdrom,dip,plugdev,vboxsf "$STUDENT_USER" 2>/dev/null \
    || useradd -m -s /bin/bash -G sudo,adm,cdrom,dip,plugdev "$STUDENT_USER"
fi
echo "${STUDENT_USER}:${STUDENT_PASSWORD}" | chpasswd

mkdir -p /etc/lightdm/lightdm.conf.d
cat << EOF > /etc/lightdm/lightdm.conf.d/50-autologin.conf
[Seat:*]
autologin-user=${STUDENT_USER}
autologin-user-timeout=0
user-session=xubuntu
EOF

STUDENT_HOME="/home/${STUDENT_USER}"
mkdir -p "${STUDENT_HOME}/Desktop" "${STUDENT_HOME}/Downloads" "${STUDENT_HOME}/Docking_Notebooks" "${STUDENT_HOME}/.streamlit"
cat << 'EOF' > "${STUDENT_HOME}/.streamlit/credentials.toml"
[general]
email = ""
EOF

# Desactivar compositor XFCE y salvapantallas para máxima fluidez en VirtualBox
mkdir -p "${STUDENT_HOME}/.config/xfce4/xfconf/xfce-perchannel-xml"
cat << 'EOF' > "${STUDENT_HOME}/.config/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml"
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfwm4" version="1.0">
  <property name="general" type="empty">
    <property name="use_compositing" type="bool" value="false"/>
  </property>
</channel>
EOF

echo ">>> [5/10] Instalando Miniforge3 y uv..."
curl -fsSL "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh" \
  -o /tmp/miniforge.sh
bash /tmp/miniforge.sh -b -p /opt/miniforge3
rm -f /tmp/miniforge.sh

export PATH="/opt/miniforge3/bin:/usr/local/bin:${PATH}"

curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR="/usr/local/bin" sh

# Crear Python 3.11 compartido con Miniforge para crear los venvs rápidos con uv
mamba create -y -n py311 python=3.11
PY311="/opt/miniforge3/envs/py311/bin/python"

mkdir -p /opt/apps

echo ">>> [6/10] Instalando MD-Prep-Studio (GROMACS, AmberTools, ACPYPE, PDBFixer, OpenMM, RDKit)..."
git clone --depth 1 https://github.com/Sbolivar16/MD-Prep-Studio.git /opt/apps/MD-Prep-Studio
mamba env create -y -f /opt/apps/MD-Prep-Studio/environment.yml

echo ">>> [7/10] Instalando KhemSAR, OncoScout-AI, ProtNexus-AI y BioDock-Lab-3D..."
# KhemSAR
git clone --depth 1 https://github.com/Sbolivar16/KhemSAR.git /opt/apps/KhemSAR
uv venv --python "$PY311" /opt/apps/KhemSAR/.venv
uv pip install --python /opt/apps/KhemSAR/.venv/bin/python -e "/opt/apps/KhemSAR[ml,docking]"

# OncoScout-AI
git clone --depth 1 https://github.com/Sbolivar16/OncoScout-AI.git /opt/apps/OncoScout-AI
uv venv --python "$PY311" /opt/apps/OncoScout-AI/.venv
uv pip install --python /opt/apps/OncoScout-AI/.venv/bin/python -r /opt/apps/OncoScout-AI/requirements.txt

# ProtNexus-AI
git clone --depth 1 https://github.com/Sbolivar16/ProtNexus-AI.git /opt/apps/ProtNexus-AI
uv venv --python "$PY311" /opt/apps/ProtNexus-AI/.venv
uv pip install --python /opt/apps/ProtNexus-AI/.venv/bin/python -r /opt/apps/ProtNexus-AI/requirements.txt

# BioDock-Lab-3D (zero-dependency HTTP server)
git clone --depth 1 https://github.com/Sbolivar16/BioDock-Lab-3D.git /opt/apps/BioDock-Lab-3D

echo ">>> [8/10] Instalando repositorios y entorno local de Docking (JupyterLab + Vina + Meeko + BindView)..."
for repo in Docking-Suite-Multimotor-Colab MolecularDocking TargetScout-PDB-Colab BindView-Batch-Colab; do
  git clone --depth 1 "https://github.com/Sbolivar16/${repo}.git" "${STUDENT_HOME}/Docking_Notebooks/${repo}"
done

uv venv --python /usr/bin/python3 /opt/apps/docking-env
uv pip install --python /opt/apps/docking-env/bin/python \
  jupyterlab ipykernel rdkit vina meeko bindview py3Dmol prolif \
  pdb2pqr propka biopython matplotlib seaborn plotly pandas scipy \
  scikit-learn openpyxl requests

/opt/apps/docking-env/bin/python -m ipykernel install \
  --prefix=/opt/apps/docking-env \
  --name="biosuite-docking" \
  --display-name="BioSuite Docking (Python 3.12)"

echo ">>> [9/10] Configurando lanzador Suite e icono en el Escritorio..."
chmod +x /opt/suite-hub/suite_hub.py \
         /opt/suite-hub/launch_suite.sh \
         /opt/suite-hub/launch_chimerax.sh \
         /opt/suite-hub/install_chimerax.sh

install -d -m 0755 /usr/share/icons/hicolor/scalable/apps
cp /opt/suite-hub/assets/suite-icon.svg /usr/share/icons/hicolor/scalable/apps/biosuite.svg

cat << 'EOF' > /usr/share/applications/suite.desktop
[Desktop Entry]
Version=1.0
Type=Application
Name=Suite
GenericName=Suite de Química Computacional
Comment=Accede a KhemSAR, Docking Molecular, MD-Prep Studio, OncoScout AI, ProtNexus AI, PyMOL y ChimeraX
Exec=/opt/suite-hub/launch_suite.sh
Icon=biosuite
Terminal=false
Categories=Science;Chemistry;Biology;Education;
StartupNotify=true
EOF
chmod 755 /usr/share/applications/suite.desktop

cp /usr/share/applications/suite.desktop "${STUDENT_HOME}/Desktop/Suite.desktop"
chmod 755 "${STUDENT_HOME}/Desktop/Suite.desktop"

# Permitir que XFCE confíe en el lanzador del escritorio sin preguntar advertencia
cat << 'EOF' > /etc/profile.d/biosuite-path.sh
export PATH="/opt/apps/docking-env/bin:/opt/miniforge3/envs/md-prep/bin:/opt/miniforge3/bin:$PATH"
EOF

# Al primer inicio gráfico, marcar Suite.desktop como confiable para XFCE
mkdir -p "${STUDENT_HOME}/.config/autostart"
cat << 'EOF' > "${STUDENT_HOME}/.config/autostart/biosuite-trust.desktop"
[Desktop Entry]
Type=Application
Name=BioSuite Desktop Init
Exec=bash -lc 'gio set "$HOME/Desktop/Suite.desktop" metadata::trusted true 2>/dev/null || true'
Hidden=false
NoDisplay=true
X-GNOME-Autostart-enabled=true
EOF

# Ajustar permisos de carpetas de usuario y apps
chown -R "${STUDENT_USER}:${STUDENT_USER}" "${STUDENT_HOME}"
chmod -R a+rX /opt/apps /opt/suite-hub /opt/miniforge3
# Permitir a KhemSAR / apps escribir archivos temporales/datos locales si lo necesitan
chown -R "${STUDENT_USER}:${STUDENT_USER}" /opt/apps/KhemSAR /opt/apps/OncoScout-AI /opt/apps/ProtNexus-AI /opt/apps/MD-Prep-Studio /opt/apps/BioDock-Lab-3D

echo ">>> [10/10] Verificando instalaciones y limpiando cachés..."
/opt/apps/KhemSAR/.venv/bin/python -c "import khemsar, rdkit, xgboost, lightgbm, shap, fastapi; print('KhemSAR OK')"
/opt/miniforge3/envs/md-prep/bin/python -c "import rdkit, pdbfixer, openmm, streamlit, py3Dmol; print('MD-Prep OK')"
/opt/apps/OncoScout-AI/.venv/bin/python -c "import rdkit, lightgbm, xgboost, sklearn, streamlit, plotly; print('OncoScout OK')"
/opt/apps/ProtNexus-AI/.venv/bin/python -c "import fastapi, uvicorn, networkx, numpy, pandas; print('ProtNexus OK')"
/opt/apps/docking-env/bin/python -c "import jupyterlab, rdkit, vina, meeko, bindview, py3Dmol; print('Docking OK')"
which firefox vina obabel || true

# Limpiar cachés y quitar policy-rc.d temporal para que los servicios arranquen en la VM
rm -f /usr/sbin/policy-rc.d
/opt/miniforge3/bin/mamba clean -afy || true
/usr/local/bin/uv cache clean || true
rm -rf /root/.cache /tmp/* /var/tmp/*
apt-get autoremove -y
apt-get clean
rm -rf /var/lib/apt/lists/*

echo ">>> Aprovisionamiento completado correctamente."
