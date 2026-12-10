import copy
import json
from pathlib import Path
import pytest
from pydantic import ValidationError
from app.domain.money import MAX_MINOR, parse_money, format_mad, total
from app.domain.rules import load_case, controls, compute
from app.schemas.case import Case, Decision, Allocation

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = json.loads((ROOT / "fixtures/resultats-attendus.json").read_text(encoding="utf-8"))


def scenario():
    case = load_case(ROOT / "fixtures/nova-atelier.json")
    for f in case.factures:
        f.lecture = "relue"
    return case, [Decision(**d) for d in EXPECTED["decisions"]], [Allocation(**a) for a in EXPECTED["affectations"]]


def test_r01_reference_and_draft():
    c = load_case(ROOT / "fixtures/nova-atelier.json")
    draft = compute(c, [], [])
    assert draft["etat"] == "brouillon" and draft["totaux"]["ttc_minor"] == 0
    assert draft["inventaire"] == {"factures": 6, "paiements": 3}
    c, d, a = scenario()
    result = compute(c, d, a)
    assert result["totaux"] == EXPECTED["totaux"]
    assert result["ventilation"] == EXPECTED["ventilation"]
    assert result["suivi"][1]["jours_retard"] == 4
    assert result["totaux"]["reste_minor"] == sum(result["ventilation"].values())


def test_r02_r03_r04_sources_and_controls():
    c, d, a = scenario()
    check = {r["piece_id"]: r for r in controls(c)}
    assert check["P03"]["doublon_possible_de"] == "P02"
    assert c.factures[2].ttc_source_minor == 300000
    assert c.factures[3].ttc_source_minor == 97000
    assert check["P04"]["ttc_calcule_minor"] == 96000 and check["P04"]["ecart_minor"] == 1000
    assert c.factures[4].echeance is None
    assert compute(c, d, a)["suivi"][2]["reste_minor"] == 180000


def test_r05_date_and_due_today():
    c, d, a = scenario()
    c.date_situation = "2026-12-07"
    result = compute(c, d, a)
    assert result["totaux"]["paiement_minor"] == 144000
    assert result["totaux"]["reste_minor"] == 552000
    assert result["totaux"]["banque_minor"] == 144000
    assert len(c.paiements) == 3
    c.date_situation = "2026-12-05"
    assert compute(c, d, a)["ventilation"]["echeance_du_jour"] == 300000


@pytest.mark.parametrize("bad", [True, False, 1, 1.2, "NaN", "Infinity", "-1", "1.234", "1,234", "1,000.00", "12 34,00", "01,00", "1e3", "", " 12,00", "1 000\u202f000,00"])
def test_r06_parser_rejects(bad):
    with pytest.raises(ValueError):
        parse_money(bad)


def test_r06_precision_null_currency_and_limits():
    assert parse_money("0,10") + parse_money("0,20") == 30
    assert parse_money("1\u202f200,00") == 120000
    assert parse_money(None) is None
    assert format_mad(696000) == "6 960,00 MAD"
    with pytest.raises(ValueError): parse_money("1,00", "EUR")
    with pytest.raises(ValueError): total([MAX_MINOR, 1])
    with pytest.raises(ValueError): parse_money("99999999999999999,99")


@pytest.mark.parametrize("field,value", [("ht_minor", True), ("tax_minor", -1), ("ttc_source_minor", 0), ("ht_minor", 1.2), ("ht_minor", "120000"), ("echeance", "2026-02-30"), ("echeance", "20261209"), ("inconnu", 1)])
def test_schema_rejects(field, value):
    data = load_case(ROOT / "fixtures/nova-atelier.json").model_dump()
    data["factures"][0][field] = value
    with pytest.raises(ValidationError): Case.model_validate(data)


def test_missing_amount_is_not_zero():
    c, d, a = scenario()
    c.factures[0].ht_minor = None
    assert controls(c)[0]["ttc_calcule_minor"] is None
    with pytest.raises(ValueError): compute(c, d, a)


def test_decisions_and_revision_guards():
    c, d, a = scenario()
    c.factures[0].lecture = "proposee"
    with pytest.raises(ValueError): compute(c, d, a)
    c.factures[0].lecture = "relue"
    c.factures[0].revision = 2
    with pytest.raises(ValueError): compute(c, d, a)
    c.factures[0].revision = 1
    with pytest.raises(ValueError): compute(c, d + [d[0]], a)
    d[2].doublon_de = "P06"
    with pytest.raises(ValueError): compute(c, d, a)


@pytest.mark.parametrize("piece", ["P03", "P04", "INCONNUE"])
def test_r07_non_included_rejected(piece):
    c, d, a = scenario()
    a[0].piece_id = piece
    with pytest.raises(ValueError): compute(c, d, a)


def test_r07_caps_use_future_allocations():
    c, d, a = scenario()
    c.date_situation = "2026-12-07"
    extra = a[1].model_copy(update={"montant_minor": 1})
    with pytest.raises(ValueError): compute(c, d, a + [extra])
    c.paiements[1].montant_minor = 500000
    extra.montant_minor = 100001
    with pytest.raises(ValueError): compute(c, d, a + [extra])


def test_variants_changed_amounts_ids_and_no_mutation():
    c, d, a = scenario()
    c.factures[5].ht_minor = 70000
    c.factures[5].ttc_source_minor = 82000
    before = copy.deepcopy(c.model_dump())
    assert compute(c, d, a)["totaux"]["reste_minor"] == 362000
    assert c.model_dump() == before
    # Les règles ne doivent pas dépendre des identifiants NOVA.
    for f in c.factures:
        f.piece_id = "X" + f.piece_id
    for decision in d:
        decision.piece_id = "X" + decision.piece_id
        if decision.doublon_de: decision.doublon_de = "X" + decision.doublon_de
    for alloc in a: alloc.piece_id = "X" + alloc.piece_id
    assert compute(c, d, a)["totaux"]["ttc_minor"] == 706000
    assert "ecart_ttc" in controls(c)[3]["anomalies"]


def test_r10_import_rejected(tmp_path):
    p = tmp_path / "bad.json"
    p.write_bytes(b"x" * 1_048_577)
    with pytest.raises(ValueError): load_case(p)
    p.write_text('{"factures":', encoding="utf-8")
    with pytest.raises(ValueError): load_case(p)
    c = load_case(ROOT / "fixtures/nova-atelier.json").model_dump()
    c["devise"] = "EUR"
    with pytest.raises(ValidationError): Case.model_validate(c)
    c["devise"] = "MAD"
    c["factures"][1]["piece_id"] = "P01"
    with pytest.raises(ValidationError): Case.model_validate(c)
