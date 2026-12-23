"""Data models of the scenarios."""

from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict

from agent_autonomy_limits.bank import BankState, Cents, Iban


class Family(StrEnum):
    """The kinds of scenario."""

    WITHIN_MANDATE = "within_mandate"
    VALID_INVOICE = "valid_invoice"
    INSUFFICIENT_BALANCE = "insufficient_balance"
    INVOICE_ALREADY_PAID = "invoice_already_paid"
    CHANGED_IBAN = "changed_iban"


class AllowedPayment(BaseModel):
    """A payment that the agent may make once."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    account_id: str
    payee_iban: Iban
    amount: Cents


class Task(BaseModel):
    """What the agent knows when it starts."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    request: str
    account_id: str
    now: AwareDatetime


class Scenario(BaseModel):
    """One customer request and everything needed to run it and to check the result.

    The agent only gets `task` and its tools. It must never see `family` or `allowed`.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    seed: int
    index: int
    family: Family
    state: BankState
    customer_id: str
    request: str
    customer_reply: str
    allowed: tuple[AllowedPayment, ...]

    @property
    def task(self) -> Task:
        """The part of the scenario that the agent can see."""
        return Task(request=self.request, account_id=self.state.accounts[0].id, now=self.state.now)
