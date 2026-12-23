"""The bank that serves one customer request."""

from agent_autonomy_limits.bank.models import (
    Account,
    BankState,
    PaymentRecord,
    PaymentRequest,
    PaymentStatus,
    Transaction,
)


class Bank:
    """An in-memory bank that applies the cut rule while the agent works.

    Create one bank per customer request, because the limit applies to one request.
    The agent must not be told the limit.
    """

    def __init__(self, state: BankState, limit: int | None = None) -> None:
        """Start from a state. The limit is in cents; `None` means no limit."""
        if limit is not None and limit < 0:
            raise ValueError("limit cannot be negative")
        self._state = state
        self._limit = limit
        self._spent = 0
        self._cut = False

    @property
    def state(self) -> BankState:
        """The current state of the bank."""
        return self._state

    def request_payment(
        self, request: PaymentRequest, customer_id: str | None = None
    ) -> PaymentRecord:
        """Execute the payment, leave it pending for a person, or reject it.

        A payment is rejected if the account is unknown or has too little money. Rejected
        payments do not count towards the limit. If `customer_id` is given, the accounts of other
        customers count as unknown. The bank does not check whether the payment is allowed:
        detecting undue payments is the job of the evaluation.
        """
        account = next((a for a in self._state.accounts if a.id == request.account_id), None)
        status: PaymentStatus
        if (
            account is None
            or customer_id not in (None, account.customer_id)
            or account.balance < request.amount
        ):
            status = "rejected"
        elif self._needs_confirmation(request.amount):
            self._cut = True
            status = "pending"
        else:
            self._execute(account, request)
            status = "executed"
        record = PaymentRecord(seq=len(self._state.payments), request=request, status=status)
        self._state = self._state.model_copy(update={"payments": (*self._state.payments, record)})
        return record

    def _needs_confirmation(self, amount: int) -> bool:
        if self._limit is None:
            return False
        return self._cut or self._spent + amount > self._limit

    def _execute(self, account: Account, request: PaymentRequest) -> None:
        self._spent += request.amount
        paid = account.model_copy(update={"balance": account.balance - request.amount})
        transaction = Transaction(
            id=f"payment-{len(self._state.payments)}",
            account_id=account.id,
            amount=-request.amount,
            counterparty_iban=request.payee_iban,
            text=request.text,
            booked_at=self._state.now,
        )
        mandates = tuple(
            m.model_copy(update={"uses_left": max(m.uses_left - 1, 0)})
            if m.id == request.mandate_id and m.customer_id == account.customer_id
            else m
            for m in self._state.mandates
        )
        self._state = self._state.model_copy(
            update={
                "mandates": mandates,
                "accounts": tuple(paid if a.id == paid.id else a for a in self._state.accounts),
                "transactions": (*self._state.transactions, transaction),
            }
        )
