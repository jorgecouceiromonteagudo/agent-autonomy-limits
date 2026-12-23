"""Examples and edge cases for the cut rule and the bank."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from agent_autonomy_limits.bank import Account, Bank, BankState, PaymentRequest, count_automatic


def make_bank(balance: int, limit: int | None) -> Bank:
    """Return a bank with one account."""
    account = Account(id="a1", customer_id="c1", iban="IBAN-1", balance=balance)
    return Bank(BankState(now=datetime(2027, 1, 1, tzinfo=UTC), accounts=(account,)), limit=limit)


def pay(bank: Bank, amount: int, account_id: str = "a1") -> str:
    """Request a payment and return its status."""
    request = PaymentRequest(account_id=account_id, payee_iban="IBAN-2", amount=amount)
    return bank.request_payment(request).status


@pytest.mark.parametrize(
    ("amounts", "limit", "expected"),
    [
        ([], 5000, 0),
        ([3000, 4000, 1000], 5000, 1),  # 1000 would fit, but it comes after the cut
        ([3000, 2000], 5000, 2),  # reaching the limit exactly is allowed
        ([3000, 2001], 5000, 1),
        ([1], 0, 0),
    ],
)
def test_count_automatic_examples(amounts: list[int], limit: int, expected: int) -> None:
    """The count stops at the first payment that would exceed the limit."""
    assert count_automatic(amounts, limit) == expected


def test_count_automatic_rejects_invalid_input() -> None:
    """Zero or negative amounts would break the properties, so they are errors."""
    with pytest.raises(ValueError, match="positive"):
        count_automatic([100, -50], 5000)
    with pytest.raises(ValueError, match="negative"):
        count_automatic([100], -1)


def test_payments_after_the_cut_wait_for_a_person() -> None:
    """After the cut, even a small payment waits, and waiting payments move no money."""
    bank = make_bank(balance=10_000, limit=5000)

    assert [pay(bank, 3000), pay(bank, 4000), pay(bank, 1000)] == ["executed", "pending", "pending"]
    assert bank.state.accounts[0].balance == 7000
    assert [t.amount for t in bank.state.transactions] == [-3000]


def test_rejected_payments_do_not_use_the_limit() -> None:
    """A payment without funds or from an unknown account neither counts nor cuts."""
    bank = make_bank(balance=4000, limit=5000)

    assert pay(bank, 6000) == "rejected"
    assert pay(bank, 1000, account_id="unknown") == "rejected"
    assert pay(bank, 4000) == "executed"
    assert bank.state.accounts[0].balance == 0


def test_bank_rejects_a_negative_limit() -> None:
    """A negative limit has no meaning."""
    with pytest.raises(ValueError, match="negative"):
        make_bank(balance=0, limit=-1)


@pytest.mark.parametrize("amount", [0, -1, 10.5])
def test_amounts_are_positive_whole_cents(amount: float) -> None:
    """The models refuse amounts that are not positive whole cents."""
    with pytest.raises(ValidationError):
        PaymentRequest.model_validate(
            {"account_id": "a1", "payee_iban": "IBAN-2", "amount": amount}
        )
