from typing import Annotated
from pydantic import Field, StrictInt, StrictBool, field_validator
from app.schemas.commands import Command
from app.schemas.case import Contract, Text


class Review(Contract):
    mission: Annotated[StrictInt, Field(ge=0, le=2)] = 0
    sources: Annotated[StrictInt, Field(ge=0, le=4)] = 0
    anomalies: Annotated[StrictInt, Field(ge=0, le=4)] = 0
    affectations: Annotated[StrictInt, Field(ge=0, le=4)] = 0
    synthese: Annotated[StrictInt, Field(ge=0, le=3)] = 0
    tracabilite: Annotated[StrictInt, Field(ge=0, le=3)] = 0
    fidelite: StrictBool = False
    sans_double_compte: StrictBool = False
    ecarts_conserves: StrictBool = False
    paiements_justifies: StrictBool = False
    concordance: StrictBool = False
    commentaire: str | None = Field(default=None, max_length=1000)

    @field_validator('commentaire', mode='before')
    @classmethod
    def empty_comment(cls,value):
        return None if isinstance(value,str) and not value.strip() else value


class ExportCommand(Command):
    idempotency_key: Text
    relecture: Review = Field(default_factory=Review)
