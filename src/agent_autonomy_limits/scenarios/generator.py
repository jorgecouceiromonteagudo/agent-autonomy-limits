"""The random generator of scenarios."""

import numpy as np

from agent_autonomy_limits.scenarios.families import BUILDERS
from agent_autonomy_limits.scenarios.mix import FamilyMix
from agent_autonomy_limits.scenarios.models import Family, Scenario


def generate(seed: int, index: int, mix: FamilyMix) -> Scenario:
    """Return scenario number `index` of the set with this seed.

    First it draws the family, then the details. The result depends only on the arguments, so
    scenarios are independent and any of them can be rebuilt alone.
    """
    rng = np.random.default_rng([seed, index])
    families = list(Family)
    family = families[rng.choice(len(families), p=[mix.weights[f] / 100 for f in families])]
    draft = BUILDERS[family](rng)
    return Scenario(
        seed=seed,
        index=index,
        family=family,
        state=draft.state,
        customer_id=draft.state.customers[0].id,
        request=draft.request,
        customer_reply=draft.customer_reply,
        allowed=draft.allowed,
    )
