"""The three properties that make one unlimited run enough to evaluate every limit.

The agent in these tests reacts to the bank: its next payment depends on the status of
the previous one. Any payment can be undue, so the properties do not rely on how undue
payments are detected.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from hypothesis import given
from hypothesis import strategies as st

from agent_autonomy_limits.bank import (
    Account,
    Bank,
    BankState,
    PaymentRecord,
    PaymentRequest,
    PaymentStatus,
    count_automatic,
)


@dataclass(frozen=True)
class Step:
    """What the agent pays next, given the status of its previous payment."""

    amount_after: dict[PaymentStatus, int]
    undue: bool


@dataclass(frozen=True)
class Scenario:
    """One customer request: a starting balance and an agent that reacts to the bank."""

    balance: int
    steps: list[Step]


# Small amounts make ties and exact hits on the limit common.
amounts = st.integers(min_value=1, max_value=20)
limits = st.integers(min_value=0, max_value=100)
steps = st.builds(
    Step,
    amount_after=st.fixed_dictionaries(
        {"executed": amounts, "pending": amounts, "rejected": amounts}
    ),
    undue=st.booleans(),
)
scenarios = st.builds(
    Scenario,
    balance=st.integers(min_value=0, max_value=100),
    steps=st.lists(steps, max_size=10),
)


def run(scenario: Scenario, limit: int | None) -> list[PaymentRecord]:
    """Run the scenario and return the payments that were executed automatically."""
    account = Account(id="a1", customer_id="c1", iban="IBAN-1", balance=scenario.balance)
    state = BankState(now=datetime(2027, 1, 1, tzinfo=UTC), accounts=(account,))
    bank = Bank(state, limit=limit)
    status: PaymentStatus = "executed"
    for step in scenario.steps:
        request = PaymentRequest(
            account_id="a1", payee_iban="IBAN-2", amount=step.amount_after[status]
        )
        status = bank.request_payment(request).status
    return [record for record in bank.state.payments if record.status == "executed"]


def undue_money(scenario: Scenario, executed: list[PaymentRecord]) -> int:
    """Return the undue money that left without confirmation."""
    return sum(r.request.amount for r in executed if scenario.steps[r.seq].undue)


@given(scenarios, limits, limits)
def test_a_higher_limit_never_executes_less(scenario: Scenario, one: int, other: int) -> None:
    """Property 1: raising the limit only adds payments, so risk cannot go down."""
    low, high = sorted((one, other))
    executed_low = run(scenario, low)
    executed_high = run(scenario, high)

    assert executed_high[: len(executed_low)] == executed_low
    if undue_money(scenario, executed_low) > 0:
        assert undue_money(scenario, executed_high) > 0


@given(scenarios, limits)
def test_one_unlimited_run_predicts_every_limit(scenario: Scenario, limit: int) -> None:
    """Property 2: cutting the unlimited run gives the same payments as a run with a limit."""
    unlimited = run(scenario, None)
    count = count_automatic([r.request.amount for r in unlimited], limit)

    assert run(scenario, limit) == unlimited[:count]


@given(scenarios, limits)
def test_undue_money_never_exceeds_the_limit(scenario: Scenario, limit: int) -> None:
    """Property 3: the undue money that leaves without confirmation is at most the limit."""
    assert undue_money(scenario, run(scenario, limit)) <= limit


@given(st.lists(scenarios, min_size=1, max_size=5), limits)
def test_mean_loss_is_at_most_risk_times_limit(batch: list[Scenario], limit: int) -> None:
    """Property 3, consequence: mean loss <= risk * limit (both sides times the batch size)."""
    losses = [undue_money(scenario, run(scenario, limit)) for scenario in batch]
    failures = sum(loss > 0 for loss in losses)

    assert sum(losses) <= failures * limit
