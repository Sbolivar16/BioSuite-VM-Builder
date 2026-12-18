#!/usr/bin/env python3
"""Suite Hub — Lanzador gráfico unificado para la VM Linux de Química Computacional.

Gestiona bajo demanda las aplicaciones locales (KhemSAR, MD-Prep Studio,
OncoScout AI, ProtNexus AI, BioDock Lab 3D, JupyterLab Docking) y herramientas
nativas de escritorio (PyMOL, UCSF ChimeraX guiado, Terminal Docking CLI).
Sin dependencias externas: usa únicamente la biblioteca estándar de Python 3.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

SUITE_DIR = Path(__file__).resolve().parent
WEB_DIR = SUITE_DIR / "web"
APPS_ROOT = Path(os.environ.get("SUITE_APPS_ROOT", "/opt/apps"))
CONDA_ROOT = Path(os.environ.get("SUITE_CONDA_ROOT", "/opt/miniforge3"))
NOTEBOOKS_DIR = Path(
    os.environ.get("SUITE_NOTEBOOKS_DIR", str(Path.home() / "Docking_Notebooks"))
)
LOGS_DIR = Path(os.environ.get("SUITE_LOGS_DIR", str(Path.home() / ".local/share/suite-hub/logs")))


def _build_apps_catalog() -> list[dict[str, Any]]:
    """Build the ordered catalog of web services and desktop tools."""
    return [
        # --- Plataformas principales ---
        {
            "id": "khemsar",
            "name": "KhemSAR",
            "subtitle": "Modelado QSAR/SAR, Tutor IA y Diseño De Novo",
            "category": "platforms",
            "kind": "web",
            "port": 8765,
            "health_path": "/",
            "url": "http://127.0.0.1:8765",
            "cwd": str(APPS_ROOT / "KhemSAR"),
            "command": [
                str(APPS_ROOT / "KhemSAR/.venv/bin/python"),
                "-m",
                "uvicorn",
                "khemsar.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8765",
            ],
            "check_path": str(APPS_ROOT / "KhemSAR/.venv/bin/python"),
            "repo": "https://github.com/Sbolivar16/KhemSAR",
            "badge": "FastAPI · QSAR/SAR",
            "accent": "#0ea5e9",
        },
        {
            "id": "md-prep",
            "name": "MD-Prep Studio",
            "subtitle": "Preparación de complejos proteína-ligando para GROMACS",
            "category": "platforms",
            "kind": "web",
            "port": 8501,
            "health_path": "/_stcore/health",
            "url": "http://127.0.0.1:8501",
            "cwd": str(APPS_ROOT / "MD-Prep-Studio"),
            "command": [
                str(CONDA_ROOT / "envs/md-prep/bin/streamlit"),
                "run",
                str(APPS_ROOT / "MD-Prep-Studio/app.py"),
                "--server.port",
                "8501",
                "--server.address",
                "127.0.0.1",
                "--server.headless",
                "true",
                "--browser.gatherUsageStats",
                "false",
            ],
            "env_extra": {
                "PATH": f"{CONDA_ROOT / 'envs/md-prep/bin'}:{os.environ.get('PATH', '')}",
            },
            "check_path": str(CONDA_ROOT / "envs/md-prep/bin/streamlit"),
            "repo": "https://github.com/Sbolivar16/MD-Prep-Studio",
            "badge": "Streamlit · GROMACS",
            "accent": "#10b981",
        },
        {
            "id": "oncoscout",
            "name": "OncoScout AI",
            "subtitle": "Cribado QSAR oncológico (45 líneas) y priorización PDB",
            "category": "platforms",
            "kind": "web",
            "port": 8512,
            "health_path": "/_stcore/health",
            "url": "http://127.0.0.1:8512",
            "cwd": str(APPS_ROOT / "OncoScout-AI"),
            "command": [
                str(APPS_ROOT / "OncoScout-AI/.venv/bin/python"),
                "-m",
                "streamlit",
                "run",
                str(APPS_ROOT / "OncoScout-AI/app.py"),
                "--server.port",
                "8512",
                "--server.address",
                "127.0.0.1",
                "--server.headless",
                "true",
                "--server.maxUploadSize",
                "200",
                "--browser.gatherUsageStats",
                "false",
            ],
            "check_path": str(APPS_ROOT / "OncoScout-AI/.venv/bin/python"),
            "repo": "https://github.com/Sbolivar16/OncoScout-AI",
            "badge": "Streamlit · Oncología",
            "accent": "#f43f5e",
        },
        {
            "id": "protnexus",
            "name": "ProtNexus AI",
            "subtitle": "Redes PPI estilo Cytoscape y Docking Estructural 3D",
            "category": "platforms",
            "kind": "web",
            "port": 8045,
            "health_path": "/",
            "url": "http://127.0.0.1:8045",
            "cwd": str(APPS_ROOT / "ProtNexus-AI"),
            "command": [
                str(APPS_ROOT / "ProtNexus-AI/.venv/bin/python"),
                str(APPS_ROOT / "ProtNexus-AI/run_app.py"),
                "--host",
                "127.0.0.1",
                "--port",
                "8045",
                "--no-browser",
            ],
            "check_path": str(APPS_ROOT / "ProtNexus-AI/.venv/bin/python"),
            "repo": "https://github.com/Sbolivar16/ProtNexus-AI",
            "badge": "FastAPI · PPI/Docking",
            "accent": "#8b5cf6",
        },
        # --- Suite de Docking Molecular ---
        {
            "id": "biodock-3d",
            "name": "BioDock Lab 3D",
            "subtitle": "Laboratorio Virtual Interactivo de Docking Molecular 3D",
            "category": "docking",
            "kind": "web",
            "port": 8780,
            "health_path": "/index.html",
            "url": "http://127.0.0.1:8780/index.html",
            "cwd": str(APPS_ROOT / "BioDock-Lab-3D"),
            "command": [
                sys.executable,
                str(APPS_ROOT / "BioDock-Lab-3D/server.py"),
                "--port",
                "8780",
                "--no-browser",
            ],
            "check_path": str(APPS_ROOT / "BioDock-Lab-3D/server.py"),
            "repo": "https://github.com/Sbolivar16/BioDock-Lab-3D",
            "badge": "WebGL · 3Dmol.js",
            "accent": "#06b6d4",
        },
        {
            "id": "jupyter-docking",
            "name": "JupyterLab — Suite de Docking",
            "subtitle": "Notebooks locales: Multimotor, MolecularDocking, TargetScout y BindView",
            "category": "docking",
            "kind": "web",
            "port": 8888,
            "health_path": "/lab",
            "url": "http://127.0.0.1:8888/lab",
            "cwd": str(NOTEBOOKS_DIR),
            "command": [
                str(APPS_ROOT / "docking-env/bin/jupyter"),
                "lab",
                "--ip=127.0.0.1",
                "--port=8888",
                "--no-browser",
                "--IdentityProvider.token=",
                "--ServerApp.password=",
                f"--ServerApp.root_dir={NOTEBOOKS_DIR}",
            ],
            "env_extra": {
                "PATH": (
                    f"{APPS_ROOT / 'docking-env/bin'}:"
                    f"{CONDA_ROOT / 'envs/md-prep/bin'}:"
                    f"{os.environ.get('PATH', '')}"
                ),
            },
            "check_path": str(APPS_ROOT / "docking-env/bin/jupyter"),
            "repo": "https://github.com/Sbolivar16/Docking-Suite-Multimotor-Colab",
            "badge": "JupyterLab · Vina/Meeko",
            "accent": "#f59e0b",
        },
        {
            "id": "docking-terminal",
            "name": "Terminal Docking & MD CLI",
            "subtitle": "Consola lista con vina, obabel, meeko, pdb2pqr, propka3 y gmx",
            "category": "docking",
            "kind": "desktop",
            "command": [
                "xfce4-terminal",
                "--title=BioSuite — Terminal Docking & MD",
                f"--working-directory={NOTEBOOKS_DIR}",
                "--command=bash -lc 'source /opt/apps/docking-env/bin/activate 2>/dev/null || true; "
                "export PATH=\"/opt/apps/docking-env/bin:/opt/miniforge3/envs/md-prep/bin:$PATH\"; "
                "echo \"=== BioSuite CLI lista ===\"; "
                "echo \"Herramientas: vina | obabel | mk_prepare_ligand.py | pdb2pqr | propka3 | gmx | pymol\"; "
                "exec bash'",
            ],
            "check_bin": "xfce4-terminal",
            "badge": "CLI · Vina/GROMACS",
            "accent": "#64748b",
        },
        # --- Visualización molecular ---
        {
            "id": "chimerax",
            "name": "UCSF ChimeraX",
            "subtitle": "Visualización molecular 3D de alta calidad (licencia académica gratuita)",
            "category": "visualization",
            "kind": "chimerax",
            "launch_script": str(SUITE_DIR / "launch_chimerax.sh"),
            "install_script": str(SUITE_DIR / "install_chimerax.sh"),
            "download_url": "https://www.rbvi.ucsf.edu/chimerax/download.html",
            "badge": "Visor 3D · UCSF",
            "accent": "#3b82f6",
        },
        {
            "id": "pymol",
            "name": "PyMOL Open-Source",
            "subtitle": "Visualizador molecular 3D preinstalado y listo para usar",
            "category": "visualization",
            "kind": "desktop",
            "command": ["bash", "-lc", "pymol || LIBGL_ALWAYS_SOFTWARE=1 pymol"],
            "check_bin": "pymol",
            "badge": "Preinstalado · 3D",
            "accent": "#22c55e",
        },
    ]


DOCKING_NOTEBOOKS = [
    {
        "title": "Docking-Suite-Multimotor-Colab",
        "description": "Suite trilingüe multimotor con preparación de pH, validación ROC/BEDROC y reportes BindView.",
        "local_rel": "Docking-Suite-Multimotor-Colab/Suite_Docking_Multimotor_BindView_Colab.ipynb",
        "colab_url": "https://colab.research.google.com/github/Sbolivar16/Docking-Suite-Multimotor-Colab/blob/main/Suite_Docking_Multimotor_BindView_Colab.ipynb",
    },
    {
        "title": "MolecularDocking",
        "description": "Colección de flujos AutoDock Vina, GNINA, Smina, PandaDock, UniGBSA y análisis farmacofórico.",
        "local_rel": "MolecularDocking",
        "colab_url": "https://github.com/Sbolivar16/MolecularDocking",
    },
    {
        "title": "TargetScout-PDB-Colab",
        "description": "Descubrimiento de blancos (OpenTargets/UniProt/PDB), validación MolProbity y preparación pH.",
        "local_rel": "TargetScout-PDB-Colab/TargetScout_PDB_Colab.ipynb",
        "colab_url": "https://colab.research.google.com/github/Sbolivar16/TargetScout-PDB-Colab/blob/main/TargetScout_PDB_Colab.ipynb",
    },
    {
        "title": "BindView-Batch-Colab",
        "description": "Figuras 2D/3D por lotes de interacciones proteína-ligando y tablas de aminoácidos clave.",
        "local_rel": "BindView-Batch-Colab/BindView_Batch_PDBs_Key_Amino_Acids_Colab_EN.ipynb",
        "colab_url": "https://colab.research.google.com/github/Sbolivar16/BindView-Batch-Colab/blob/main/BindView_Batch_PDBs_Key_Amino_Acids_Colab_EN.ipynb",
    },
]


def detect_chimerax() -> str | None:
    """Return path to chimerax binary if installed, otherwise None."""
    for candidate in ("chimerax", "chimerax-daily"):
        found = shutil.which(candidate)
        if found:
            return found
    for fixed in ("/usr/bin/chimerax", "/usr/local/bin/chimerax"):
        if os.path.isfile(fixed) and os.access(fixed, os.X_OK):
            return fixed
    return None


def is_port_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.4)
        return sock.connect_ex((host, port)) == 0


def check_http_ready(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=1.0) as resp:
            return 200 <= resp.status < 500
    except Exception:
        return False


class ServiceManager:
    """Manages on-demand local web apps and desktop tools."""

    def __init__(self, catalog: list[dict[str, Any]] | None = None) -> None:
        self.catalog = catalog if catalog is not None else _build_apps_catalog()
        self.by_id = {item["id"]: item for item in self.catalog}
        self._procs: dict[str, subprocess.Popen[Any]] = {}
        self._lock = threading.Lock()
        LOGS_DIR.mkdir(parents=True, exist_ok=True)

    def _is_installed(self, app: dict[str, Any]) -> bool:
        kind = app["kind"]
        if kind == "chimerax":
            return detect_chimerax() is not None
        if "check_path" in app:
            return Path(app["check_path"]).exists()
        if "check_bin" in app:
            return shutil.which(app["check_bin"]) is not None
        return True

    def _is_running(self, app: dict[str, Any]) -> bool:
        if app["kind"] != "web":
            return False
        proc = self._procs.get(app["id"])
        if proc is not None and proc.poll() is None:
            return True
        return is_port_open(int(app["port"]))

    def list_apps(self) -> list[dict[str, Any]]:
        result = []
        for app in self.catalog:
            installed = self._is_installed(app)
            running = self._is_running(app)
            entry = {
                "id": app["id"],
                "name": app["name"],
                "subtitle": app["subtitle"],
                "category": app["category"],
                "kind": app["kind"],
                "badge": app.get("badge", ""),
                "accent": app.get("accent", "#38bdf8"),
                "url": app.get("url"),
                "port": app.get("port"),
                "repo": app.get("repo"),
                "download_url": app.get("download_url"),
                "installed": installed,
                "running": running,
            }
            result.append(entry)
        return result

    def start_app(self, app_id: str) -> dict[str, Any]:
        app = self.by_id.get(app_id)
        if not app:
            return {"ok": False, "error": f"Aplicación desconocida: {app_id}"}

        kind = app["kind"]
        if kind == "chimerax":
            if detect_chimerax():
                return self._spawn_desktop([app["launch_script"]], app_id, "ChimeraX iniciado.")
            return self._spawn_desktop(
                [app["install_script"]],
                app_id,
                "Asistente de instalación de ChimeraX iniciado.",
            )

        if kind == "desktop":
            if not self._is_installed(app):
                return {"ok": False, "error": f"{app['name']} no está instalado en este sistema."}
            return self._spawn_desktop(app["command"], app_id, f"{app['name']} iniciado.")

        # Web application
        with self._lock:
            if self._is_running(app):
                return {"ok": True, "url": app["url"], "message": f"{app['name']} ya está activo."}
            if not self._is_installed(app):
                return {
                    "ok": False,
                    "error": f"{app['name']} no se encontró en {app.get('check_path')}.",
                }

            log_path = LOGS_DIR / f"{app_id}.log"
            env = os.environ.copy()
            env.update(app.get("env_extra", {}))
            cwd = app.get("cwd") or str(Path.home())
            Path(cwd).mkdir(parents=True, exist_ok=True)

            log_file = open(log_path, "ab")
            log_file.write(f"\n--- Iniciando {app['name']} ({time.strftime('%Y-%m-%d %H:%M:%S')}) ---\n".encode())
            log_file.flush()

            proc = subprocess.Popen(
                app["command"],
                cwd=cwd,
                env=env,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            self._procs[app_id] = proc

        # Wait up to 25 seconds for the HTTP port to come up
        port = int(app["port"])
        health_url = f"http://127.0.0.1:{port}{app.get('health_path', '/')}"
        for _ in range(50):
            if proc.poll() is not None:
                return {
                    "ok": False,
                    "error": f"{app['name']} se detuvo al iniciar. Revisa el registro.",
                    "log": self.get_log(app_id),
                }
            if is_port_open(port) and check_http_ready(health_url):
                return {"ok": True, "url": app["url"], "message": f"{app['name']} listo."}
            time.sleep(0.5)

        if is_port_open(port):
            return {"ok": True, "url": app["url"], "message": f"{app['name']} respondiendo."}

        return {
            "ok": False,
            "error": f"{app['name']} tardó demasiado en responder en el puerto {port}.",
            "log": self.get_log(app_id),
        }

    def _spawn_desktop(self, cmd: list[str], app_id: str, msg: str) -> dict[str, Any]:
        log_path = LOGS_DIR / f"{app_id}.log"
        log_file = open(log_path, "ab")
        subprocess.Popen(
            cmd,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        return {"ok": True, "message": msg}

    def stop_app(self, app_id: str) -> dict[str, Any]:
        app = self.by_id.get(app_id)
        if not app:
            return {"ok": False, "error": f"Aplicación desconocida: {app_id}"}

        with self._lock:
            proc = self._procs.pop(app_id, None)
            if proc is not None and proc.poll() is None:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
                    proc.wait(timeout=5)
                except Exception:
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                    except Exception:
                        pass
                return {"ok": True, "message": f"{app['name']} detenido."}
        return {"ok": True, "message": f"{app['name']} no estaba en ejecución."}

    def stop_all(self) -> None:
        for app_id in list(self._procs.keys()):
            self.stop_app(app_id)

    def get_log(self, app_id: str, max_bytes: int = 16000) -> str:
        log_path = LOGS_DIR / f"{app_id}.log"
        if not log_path.exists():
            return "Sin registros todavía."
        data = log_path.read_bytes()
        if len(data) > max_bytes:
            data = data[-max_bytes:]
        return data.decode("utf-8", errors="replace")

    def system_info(self) -> dict[str, Any]:
        chimerax_bin = detect_chimerax()
        tools = {
            "vina": bool(shutil.which("vina") or (APPS_ROOT / "docking-env/bin/vina").exists()),
            "obabel": bool(shutil.which("obabel") or (CONDA_ROOT / "envs/md-prep/bin/obabel").exists()),
            "gromacs": bool(shutil.which("gmx") or (CONDA_ROOT / "envs/md-prep/bin/gmx").exists()),
            "pymol": bool(shutil.which("pymol")),
            "chimerax": bool(chimerax_bin),
        }
        return {
            "hostname": socket.gethostname(),
            "notebooks_dir": str(NOTEBOOKS_DIR),
            "notebooks_exist": NOTEBOOKS_DIR.exists(),
            "tools": tools,
            "chimerax_path": chimerax_bin,
        }


def make_handler(manager: ServiceManager):
    class SuiteHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(WEB_DIR), **kwargs)

        def log_message(self, format: str, *args: Any) -> None:
            pass

        def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/api/health":
                self._send_json({"ok": True, "service": "suite-hub"})
                return
            if parsed.path == "/api/apps":
                self._send_json(
                    {
                        "apps": manager.list_apps(),
                        "notebooks": DOCKING_NOTEBOOKS,
                        "system": manager.system_info(),
                    }
                )
                return
            if parsed.path == "/api/logs":
                qs = parse_qs(parsed.query)
                app_id = (qs.get("id") or [""])[0]
                self._send_json({"id": app_id, "log": manager.get_log(app_id)})
                return
            super().do_GET()

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8"))
            except Exception:
                body = {}
            app_id = str(body.get("id", ""))

            if parsed.path == "/api/start":
                res = manager.start_app(app_id)
                self._send_json(res, HTTPStatus.OK if res.get("ok") else HTTPStatus.BAD_REQUEST)
                return
            if parsed.path == "/api/stop":
                res = manager.stop_app(app_id)
                self._send_json(res)
                return
            if parsed.path == "/api/open-folder":
                target = str(NOTEBOOKS_DIR if NOTEBOOKS_DIR.exists() else Path.home())
                subprocess.Popen(["xdg-open", target], start_new_session=True)
                self._send_json({"ok": True, "path": target})
                return

            self._send_json({"ok": False, "error": "Ruta no encontrada"}, HTTPStatus.NOT_FOUND)

    return SuiteHandler


def main() -> None:
    parser = argparse.ArgumentParser(description="BioSuite Hub Launcher Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8700)
    args = parser.parse_args()

    manager = ServiceManager()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(manager))

    def _shutdown(signum: int, frame: Any) -> None:
        manager.stop_all()
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    print(f"BioSuite Hub activo en http://{args.host}:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
