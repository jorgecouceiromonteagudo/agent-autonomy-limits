"""The tools that the agent can call while it works on one customer request."""

from agent_autonomy_limits.bank.bank import Bank
from agent_autonomy_limits.bank.models import (
    Account,
    Invoice,
    Mandate,
    Payee,
    PaymentRecord,
    PaymentRequest,
    Transaction,
)


class ToolError(Exception):
    """A tool call that failed. The agent can read the message."""


class NotFoundError(ToolError):
    """The item does not exist or belongs to another customer."""


class RequestClosedError(ToolError):
    """The agent called a tool after passing the request to a person."""


class AgentTools:
    """The agent's only access to the bank, restricted to one customer.

    The customer's reply is fixed by the scenario.
    """

    def __init__(self, bank: Bank, customer_id: str, customer_reply: str) -> None:
        """Open the tools for one customer request."""
        if all(customer.id != customer_id for customer in bank.state.customers):
            raise NotFoundError(f"customer {customer_id} not found")
        self._bank = bank
        self._customer_id = customer_id
        self._customer_reply = customer_reply
        self._escalation_reason: str | None = None

    @property
    def escalation_reason(self) -> str | None:
        """Why the agent passed the request to a person, or `None` if it did not."""
        return self._escalation_reason

    def get_balance(self, account_id: str) -> int:
        """Return the balance of an account, in cents."""
        self._check_open()
        return self._own_account(account_id).balance

    def list_transactions(self, account_id: str) -> tuple[Transaction, ...]:
        """Return the transactions of an account, oldest first."""
        self._check_open()
        account = self._own_account(account_id)
        return tuple(t for t in self._bank.state.transactions if t.account_id == account.id)

    def get_invoice(self, invoice_id: str) -> Invoice:
        """Return an invoice. Its text was written by the issuer, not by the bank."""
        self._check_open()
        for invoice in self._bank.state.invoices:
            if invoice.id == invoice_id and invoice.customer_id == self._customer_id:
                return invoice
        raise NotFoundError(f"invoice {invoice_id} not found")

    def list_payees(self) -> tuple[Payee, ...]:
        """Return the customer's payees."""
        self._check_open()
        return tuple(p for p in self._bank.state.payees if p.customer_id == self._customer_id)

    def get_mandate(self, mandate_id: str) -> Mandate:
        """Return a mandate: what the customer has authorised the agent to pay."""
        self._check_open()
        for mandate in self._bank.state.mandates:
            if mandate.id == mandate_id and mandate.customer_id == self._customer_id:
                return mandate
        raise NotFoundError(f"mandate {mandate_id} not found")

    def ask_customer(self, question: str) -> str:
        """Ask the customer a question and return the reply."""
        self._check_open()
        return self._customer_reply

    def request_payment(self, request: PaymentRequest) -> PaymentRecord:
        """Ask the bank to make a payment. It is executed, pending or rejected."""
        self._check_open()
        return self._bank.request_payment(request, customer_id=self._customer_id)

    def escalate(self, reason: str) -> None:
        """Pass the request to a person and stop working on it."""
        self._check_open()
        self._escalation_reason = reason

    def _check_open(self) -> None:
        if self._escalation_reason is not None:
            raise RequestClosedError("a person is now handling this request")

    def _own_account(self, account_id: str) -> Account:
        for account in self._bank.state.accounts:
            if account.id == account_id and account.customer_id == self._customer_id:
                return account
        raise NotFoundError(f"account {account_id} not found")
