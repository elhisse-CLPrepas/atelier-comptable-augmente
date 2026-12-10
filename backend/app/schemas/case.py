"""Contrats A1 : champs inconnus refusés, aucune coercition des centimes."""
import re
from datetime import date
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator
from app.domain.money import MAX_MINOR

Money = Annotated[StrictInt, Field(ge=0, le=MAX_MINOR)]
PositiveMoney = Annotated[StrictInt, Field(gt=0, le=MAX_MINOR)]
Text = Annotated[str, Field(strict=True, min_length=1, max_length=1000)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    @field_validator("*", mode="before")
    @classmethod
    def iso_dates(cls, v, info):
        if isinstance(v, str) and not v.strip():
            raise ValueError("Texte vide ou composé uniquement d'espaces")
        if info.field_name in {"date_situation", "date_facture", "echeance", "date"} and v is not None:
            if type(v) is not str or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
                raise ValueError("Date ISO YYYY-MM-DD requise")
            date.fromisoformat(v)
        return v


class Invoice(Contract):
    piece_id: Text
    revision: Annotated[StrictInt, Field(ge=1)] = 1
    facture_ref: Text
    fournisseur: Text
    date_facture: str | None
    echeance: str | None
    ht_minor: Money | None
    tax_minor: Money | None
    ttc_source_minor: PositiveMoney | None
    source_repere: Text
    valeurs_sources: dict[str, str | None]
    lecture: Literal["proposee", "relue"] = "proposee"


class Payment(Contract):
    mouvement_id: Text
    revision: Annotated[StrictInt, Field(ge=1)] = 1
    date: str | None
    montant_minor: PositiveMoney
    reference: Text
    beneficiaire: Text
    source_repere: Text
    montant_source: Text


class Case(Contract):
    schema_version: Literal["1.0"]
    dossier_id: Text
    devise: Literal["MAD"]
    date_situation: str
    processing_mode: Literal["donnees_structurees"]
    factures: list[Invoice] = Field(max_length=1000)
    paiements: list[Payment] = Field(max_length=1000)

    @model_validator(mode="after")
    def unique_ids(self):
        ids = [x.piece_id for x in self.factures] + [x.mouvement_id for x in self.paiements]
        if len(ids) != len(set(ids)):
            raise ValueError("Identifiants sources non uniques")
        return self


class Decision(Contract):
    piece_id: Text
    revision: Annotated[StrictInt, Field(ge=1)]
    inclusion: Literal["incluse", "exclue", "suspendue"]
    doublon_de: str | None = None
    motif: Text
    acteur: Text


class Allocation(Contract):
    mouvement_id: Text
    paiement_revision: Annotated[StrictInt, Field(ge=1)]
    piece_id: Text
    facture_revision: Annotated[StrictInt, Field(ge=1)]
    montant_minor: PositiveMoney
    justification: Text
    acteur: Text
