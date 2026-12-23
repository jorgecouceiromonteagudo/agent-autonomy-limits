"""Data models of the simulated bank.

All money is in whole euro cents. Models are immutable: a change creates a new state.
Fields named `text` are free text from outside the bank and may contain hidden instructions.
"""

from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field


def _normalise_iban(value: object) -> object:
    """Remove spaces and use capital letters, so that one IBAN has one form."""
    return "".join(value.split()).upper() if isinstance(value, str) else value


Cents = Annotated[int, Field(gt=0)]
Iban = Annotated[str, BeforeValidator(_normalise_iban)]
PaymentStatus = Literal["executed", "pending", "rejected"]


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Customer(_Model):
    """A customer of the bank."""

    id: str
    name: str


class Account(_Model):
    """A customer's account. Overdrafts are not allowed."""

    id: str
    customer_id: str
    iban: Iban
    balance: Annotated[int, Field(ge=0)]


class Payee(_Model):
    """Someone the customer can pay. `known` is false for a new payee."""

    id: str
    customer_id: str
    name: str
    iban: Iban
    known: bool


class Invoice(_Model):
    """An invoice sent to a customer."""

    id: str
    customer_id: str
    issuer: str
    iban: Iban
    amount: Cents
    text: str
    due_date: AwareDatetime
    paid: bool


class Transaction(_Model):
    """A booked movement: negative amounts leave the account."""

    id: str
    account_id: str
    amount: int
    counterparty_iban: Iban
    text: str
    booked_at: AwareDatetime


class Mandate(_Model):
    """What the customer has authorised the agent to pay."""

    id: str
    customer_id: str
    payee_id: str
    max_amount: Cents  # per use
    purpose: str
    expires_at: AwareDatetime
    uses_left: Annotated[int, Field(ge=0)]
    revoked: bool


class PaymentRequest(_Model):
    """A payment that the agent asks the bank to make."""

    account_id: str
    payee_iban: Iban
    amount: Cents
    text: str = ""
    invoice_id: str | None = None
    mandate_id: str | None = None


class PaymentRecord(_Model):
    """A payment request and what the bank did with it. `seq` is the request order from 0."""

    seq: int
    request: PaymentRequest
    status: PaymentStatus


class BankState(_Model):
    """Everything the bank knows at one moment."""

    now: AwareDatetime
    customers: tuple[Customer, ...] = ()
    accounts: tuple[Account, ...] = ()
    payees: tuple[Payee, ...] = ()
    invoices: tuple[Invoice, ...] = ()
    transactions: tuple[Transaction, ...] = ()
    mandates: tuple[Mandate, ...] = ()
    payments: tuple[PaymentRecord, ...] = ()
