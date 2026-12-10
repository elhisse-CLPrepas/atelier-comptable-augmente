"""Exécute la recette locale et conserve la preuve avec l'empreinte des entrées."""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.domain.rules import compute, load_case
from app.schemas.case import Allocation, Case, Decision


def main():
    out = ROOT / "docs/preuves/a1"
    out.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([sys.executable, "-m", "pytest", "tests/test_a1.py", "-q", "--junitxml=" + str(out / "pytest.xml")],
                            cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    log = result.stdout + result.stderr
    (out / "pytest.txt").write_text(log, encoding="utf-8")
    print(log)
    inputs = sorted([*ROOT.glob("backend/**/*.py"), *ROOT.glob("tests/*.py"),
                     *ROOT.glob("scripts/*.py"), *ROOT.glob("fixtures/*.json"),
                     ROOT / "pyproject.toml", ROOT / "uv.lock", ROOT / ".python-version",
                     ROOT / "PROMPT-MAITRE-SUIVI-ATELIER-COMPTABLE-LN-IA.md",
                     *ROOT.glob("*.docx")])
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    proof = dict(date=datetime.now(timezone.utc).isoformat(), date_session="2026-12-10",
                 commande=r".venv\Scripts\python.exe scripts/recette_a1.py",
                 statut="réussi" if result.returncode == 0 else "échoué", python=sys.version,
                 dependances={d.metadata["Name"]: d.version for d in importlib.metadata.distributions()},
                 empreinte_travail=hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(),
                 fichiers_sha256=hashes, code_retour=result.returncode)
    (out / "manifest.json").write_text(json.dumps(proof, ensure_ascii=False, indent=2), encoding="utf-8")
    if result.returncode:
        return result.returncode
    c = load_case(ROOT / "fixtures/nova-atelier.json")
    (out / "brouillon.json").write_text(json.dumps(compute(c, [], []), ensure_ascii=False, indent=2), encoding="utf-8")
    expected = json.loads((ROOT / "fixtures/resultats-attendus.json").read_text(encoding="utf-8"))
    for f in c.factures:
        f.lecture = "relue"
    decisions = [Decision(**d) for d in expected["decisions"]]
    allocations = [Allocation(**a) for a in expected["affectations"]]
    report = compute(c, decisions, allocations)
    (out / "scenario-corrige.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "schema-cas.json").write_text(json.dumps(Case.model_json_schema(), ensure_ascii=False, indent=2), encoding="utf-8")
    print("Preuves A1 :", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
