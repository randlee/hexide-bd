"""Profile-owned route variables, validated before any script runs."""

from typing import Annotated

from atm_bd.models.route_contract import PhaseVars
from pydantic import BaseModel, Field, model_validator


class DevClose(PhaseVars):
    fixed: str = ""
    not_reproducible: str = ""
    declined: str = ""

    @model_validator(mode="after")
    def one_evidence(self):
        if (
            sum(
                bool(getattr(self, key))
                for key in ("fixed", "not_reproducible", "declined")
            )
            != 1
        ):
            raise ValueError(
                "supply exactly one of fixed, not_reproducible or declined"
            )
        return self


class Finding(BaseModel):
    id: Annotated[str, Field(min_length=1)]


class QaClose(PhaseVars):
    findings: list[Finding]

    def ids(self):
        return [finding.id for finding in self.findings]


class Start(PhaseVars):
    pass


class Assign(PhaseVars):
    pass
