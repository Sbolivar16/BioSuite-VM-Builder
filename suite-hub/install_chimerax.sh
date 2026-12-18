#!/usr/bin/env bash
set -euo pipefail

DOWNLOAD_URL="https://www.rbvi.ucsf.edu/chimerax/download.html"

if command -v chimerax >/dev/null 2>&1; then
  exec /opt/suite-hub/launch_chimerax.sh
fi

if command -v zenity >/dev/null 2>&1; then
  if zenity --question \
    --title="Instalar UCSF ChimeraX" \
    --width=520 \
    --ok-label="Abrir página oficial de UCSF" \
    --cancel-label="Ya descargué el archivo .deb" \
    --text="Por términos de licencia académica de UCSF, cada estudiante debe aceptar la licencia gratuita directamente en la página oficial.\n\n1. Descarga el paquete <b>Ubuntu 24.04 (.deb)</b> desde el sitio oficial.\n2. Luego selecciona el archivo .deb descargado en la siguiente ventana y Suite lo instalará automáticamente."; then
    xdg-open "$DOWNLOAD_URL" >/dev/null 2>&1 &
    zenity --info \
      --title="Descargando ChimeraX" \
      --width=480 \
      --text="Se abrió la página oficial de UCSF ChimeraX en el navegador.\n\nDescarga la versión para <b>Ubuntu 24.04 (.deb)</b> y, cuando termine la descarga, presiona <b>Aceptar</b> para seleccionarlo e instalarlo." || true
  fi

  DEB_FILE="$(zenity --file-selection \
    --title="Selecciona el instalador .deb de UCSF ChimeraX" \
    --filename="${HOME}/Downloads/" \
    --file-filter="Paquetes Debian (*.deb) | *.deb" || true)"

  if [ -z "$DEB_FILE" ]; then
    exit 0
  fi

  xfce4-terminal --title="Instalando UCSF ChimeraX..." --hold -e \
    "bash -lc 'echo \"Instalando ${DEB_FILE}...\"; sudo apt-get update && sudo apt-get install -y \"${DEB_FILE}\"; echo \"\"; echo \"Listo. Ya puedes abrir ChimeraX desde Suite.\"; read -p \"Presiona Enter para cerrar...\"'"
else
  xdg-open "$DOWNLOAD_URL" >/dev/null 2>&1 &
  echo "Descarga el .deb de Ubuntu 24.04 desde ${DOWNLOAD_URL} y ejecuta: sudo apt install ./ucsf-chimerax_*.deb"
fi
