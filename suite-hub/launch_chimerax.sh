#!/usr/bin/env bash
set -euo pipefail

CHIMERAX_BIN="$(command -v chimerax || command -v chimerax-daily || true)"
if [ -z "$CHIMERAX_BIN" ]; then
  exec /opt/suite-hub/install_chimerax.sh
fi

# En VirtualBox, si no hay aceleración OpenGL 3.3 por hardware, usar Mesa software automáticamente
if glxinfo -B 2>/dev/null | grep -qiE "llvmpipe|softpipe"; then
  export LIBGL_ALWAYS_SOFTWARE=1
fi

if ! "$CHIMERAX_BIN" "$@"; then
  export LIBGL_ALWAYS_SOFTWARE=1
  export QT_XCB_GL_INTEGRATION=none
  exec "$CHIMERAX_BIN" "$@"
fi
