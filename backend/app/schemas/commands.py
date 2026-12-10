from typing import Annotated, Literal
from pydantic import Field, StrictInt, model_validator
from app.schemas.case import Contract, Text, Case, Decision, Allocation

Revision = Annotated[StrictInt, Field(ge=1)]


class CreateDossier(Contract):
    titre: Text
    date_situation: str
    devise: Literal["MAD"] = "MAD"
    processing_mode: Literal["donnees_structurees"] = "donnees_structurees"
    acteur: Text


class Command(Contract):
    expected_revision: Revision
    acteur: Text
    motif: Text


class Mission(Command):
    titre: Text | None = None
    date_situation: str | None = None

    @model_validator(mode="after")
    def nonempty(self):
        if self.titre is None and self.date_situation is None:
            raise ValueError("Aucune modification de mission")
        return self


class Trace(Contract):
    consigne: Text
    contexte: dict
    outil: Literal["import_structure", "saisie_manuelle"]
    reponse_initiale: dict


class Import(Command):
    idempotency_key: Text
    lot: Case


class Correct(Command):
    modifications: dict = Field(min_length=1, max_length=20)


class Decide(Command):
    decision: Decision


class Affect(Command):
    idempotency_key: Text
    action: Literal["ajouter", "revoquer", "confirmer"]
    affectation: Allocation | None = None
    affectation_id: Text | None = None

    @model_validator(mode="after")
    def shape(self):
        if self.action == "ajouter":
            if self.affectation is None or self.affectation_id is not None:
                raise ValueError("Affectation seule requise pour ajouter")
        elif self.affectation_id is None or self.affectation is not None:
            raise ValueError("Identifiant seul requis pour confirmer ou révoquer")
        return self


class Extraction(Command):
    trace: Trace
