"""Preuve complète A1+A2 et scénario persistant en base temporaire séparée."""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    out = ROOT / "docs/preuves/a2"
    out.mkdir(parents=True, exist_ok=True)
    checks = {}
    for name, args in [("pytest", ["-m", "pytest", "-q", "--junitxml=" + str(out / "pytest.xml")]),
                       ("demarrage-http", ["scripts/verifier_demarrage_a2.py"])]:
        result = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        log = result.stdout + result.stderr
        (out / f"{name}.txt").write_text(log, encoding="utf-8")
        print(log)
        checks[name] = result.returncode
        if result.returncode:
            save(out / "echec.json", dict(date=datetime.now(timezone.utc).isoformat(), controles=checks))
            return result.returncode
    from alembic import command
    from alembic.config import Config
    from fastapi.testclient import TestClient
    from app.main import create_app
    with tempfile.TemporaryDirectory(prefix="ln-ia-preuve-a2-") as temporary:
        url = "sqlite:///" + (Path(temporary) / "preuve.sqlite3").as_posix()
        cfg = Config(str(ROOT / "alembic.ini"))
        cfg.attributes["database_url"] = url
        command.upgrade(cfg, "head")
        app = create_app(url)
        with TestClient(app) as client:
            r = client.post("/api/v1/dossiers", json=dict(titre="Scénario corrigé de recette A2", date_situation="2026-12-09", acteur="relecteur-test"))
            r.raise_for_status()
            v = r.json()
            did = v["dossier"]["id"]
            def mutate(suffix, extra, method="post"):
                nonlocal v
                response = getattr(client, method)(f"/api/v1/dossiers/{did}" + suffix,
                    json=dict(expected_revision=v["dossier_revision"], acteur="relecteur-test", motif="Scénario corrigé explicite de recette", **extra))
                response.raise_for_status()
                v = response.json()
            lot = json.loads((ROOT / "fixtures/nova-atelier.json").read_text(encoding="utf-8"))
            expected = json.loads((ROOT / "fixtures/resultats-attendus.json").read_text(encoding="utf-8"))
            lot["dossier_id"] = did
            mutate("/sources", dict(idempotency_key="preuve-source", lot=lot))
            save(out / "brouillon.json", v)
            for f in lot["factures"]:
                mutate("/enregistrements/" + f["piece_id"], dict(modifications={"lecture":"relue"}), "patch")
            for d in expected["decisions"]:
                mutate("/decisions", dict(decision={**d, "revision":2}))
            for index, a in enumerate(expected["affectations"]):
                mutate("/affectations", dict(action="ajouter", idempotency_key=f"preuve-aff-{index}", affectation={**a, "facture_revision":2}))
            assert v["resultats"]["totaux"] == expected["totaux"]
            save(out / "scenario-persistant.json", v)
            save(out / "openapi.json", client.get("/openapi.json").json())
        app.state.service.engine.dispose()
        app = create_app(url)
        with TestClient(app) as reopened:
            restored = reopened.get(f"/api/v1/dossiers/{did}").json()
            assert restored["resultats"] == v["resultats"]
            assert restored["audit"] == v["audit"]
        app.state.service.engine.dispose()
    files = sorted([*ROOT.glob("backend/**/*.py"), *ROOT.glob("tests/*.py"), *ROOT.glob("scripts/*.py"),
                    *ROOT.glob("migrations/**/*.py"), *ROOT.glob("fixtures/*.json"), *ROOT.glob("*.docx"),
                    ROOT / "pyproject.toml", ROOT / "uv.lock", ROOT / "alembic.ini", ROOT / ".python-version",
                    ROOT / "PROMPT-MAITRE-SUIVI-ATELIER-COMPTABLE-LN-IA.md"])
    hashes = {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    junit = ET.parse(out / "pytest.xml").getroot().find("testsuite")
    save(out / "manifest.json", dict(date=datetime.now(timezone.utc).isoformat(), date_session="2026-12-10",
         commande=r".venv\Scripts\python.exe scripts/recette_a2.py", statut="réussi", controles=checks,
         tests=int(junit.attrib["tests"]), python=sys.version,
         dependances={d.metadata["Name"]:d.version for d in importlib.metadata.distributions()},
         empreinte_travail=hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(), fichiers_sha256=hashes,
         fichiers_preuve_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.name != "manifest.json"}))
    print("Recette A2 réussie ; preuves :", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
