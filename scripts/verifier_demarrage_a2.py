"""Démarre réellement Uvicorn en local, redémarre et vérifie la persistance HTTP."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory(prefix="ln-ia-a2-") as temporary:
        env = {**os.environ, "ATELIER_DATABASE_URL":"sqlite:///" + (Path(temporary) / "smoke.sqlite3").as_posix(),
               "PYTHONIOENCODING":"utf-8"}
        migrate = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT,
                                 env=env, capture_output=True, text=True, encoding="utf-8")
        if migrate.returncode:
            raise RuntimeError(migrate.stdout + migrate.stderr)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        def request(path, payload=None):
            data = None if payload is None else json.dumps(payload).encode()
            req = urllib.request.Request(base + path, data=data, headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=3) as response:
                return json.load(response)
        def start():
            process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", "backend",
                                        "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError("Uvicorn arrêté avant le contrôle HTTP")
                try:
                    health = request("/api/v1/sante")
                    if health["schema"] == "0002":
                        return process
                except (OSError, ValueError):
                    pass
                time.sleep(0.1)
            process.terminate()
            process.wait(timeout=5)
            raise RuntimeError("Serveur non prêt après dix secondes")
        def stop(process):
            process.terminate()
            process.wait(timeout=10)
        process = start()
        try:
            created = request("/api/v1/dossiers", dict(titre="Essai HTTP A2", date_situation="2026-12-09", acteur="test-http"))
            did = created["dossier"]["id"]
            lot = json.loads((ROOT / "fixtures/nova-atelier.json").read_text(encoding="utf-8"))
            lot["dossier_id"] = did
            imported = request(f"/api/v1/dossiers/{did}/sources", dict(expected_revision=1, acteur="test-http",
                               motif="Chargement structuré HTTP réel", idempotency_key="smoke-import", lot=lot))
            assert imported["resultats"]["inventaire"] == {"factures":6, "paiements":3}
            assert imported["dossier_revision"] == 2
        finally:
            stop(process)
        process = start()
        try:
            reopened = request(f"/api/v1/dossiers/{did}")
            assert reopened["dossier_revision"] == 2
            assert reopened["donnees"] == imported["donnees"]
            assert reopened["sources"] == imported["sources"]
            assert reopened["decisions"] == [] and reopened["affectations"] == []
            schema = request("/openapi.json")
            print(json.dumps(dict(statut="réussi", serveur="Uvicorn réel", port=port, schema="0002",
                  inventaire=reopened["resultats"]["inventaire"], dossier_revision=2,
                  redemarrage_et_persistance="réussi", routes=len(schema["paths"])), ensure_ascii=False))
        finally:
            stop(process)


if __name__ == "__main__":
    main()
