import json
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "suite-hub"))

import suite_hub  # noqa: E402


class TestSuiteHub(unittest.TestCase):
    def test_catalog_contains_all_required_apps(self) -> None:
        manager = suite_hub.ServiceManager()
        ids = {app["id"] for app in manager.list_apps()}
        expected = {
            "khemsar",
            "md-prep",
            "oncoscout",
            "protnexus",
            "biodock-3d",
            "jupyter-docking",
            "docking-terminal",
            "chimerax",
            "pymol",
        }
        self.assertTrue(expected.issubset(ids))

    def test_http_api_health_and_apps(self) -> None:
        manager = suite_hub.ServiceManager()
        server = ThreadingHTTPServer(("127.0.0.1", 0), suite_hub.make_handler(manager))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=5) as r:
                health = json.loads(r.read().decode("utf-8"))
                self.assertTrue(health["ok"])

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/apps", timeout=5) as r:
                payload = json.loads(r.read().decode("utf-8"))
                self.assertGreaterEqual(len(payload["apps"]), 9)
                self.assertEqual(len(payload["notebooks"]), 4)
                self.assertIn("tools", payload["system"])

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as r:
                html = r.read().decode("utf-8")
                self.assertIn("Suite de Química Computacional", html)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
