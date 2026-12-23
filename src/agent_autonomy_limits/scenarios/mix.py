"""The weight of each family of scenarios."""

from pathlib import Path
from typing import Annotated, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from agent_autonomy_limits.scenarios.models import Family


class FamilyMix(BaseModel):
    """The percentage of scenarios in each family."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    weights: dict[Family, Annotated[int, Field(ge=0)]]

    @model_validator(mode="after")
    def _check_weights(self) -> Self:
        missing = set(Family) - set(self.weights)
        if missing:
            raise ValueError(f"missing families: {sorted(missing)}")
        if sum(self.weights.values()) != 100:
            raise ValueError("the weights must add up to 100")
        return self


def load_mix(path: Path) -> FamilyMix:
    """Read the weights from a YAML file."""
    return FamilyMix(weights=yaml.safe_load(path.read_text(encoding="utf-8")))
