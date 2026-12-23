"""Agents without an LLM. They have a known risk, so they can test the rest of the system."""

import re

import numpy as np

from agent_autonomy_limits.bank import AgentTools, PaymentRequest
from agent_autonomy_limits.scenarios import Task

_INVOICE_REQUEST = re.compile(r"Please pay invoice (?P<invoice>\S+) from .+\.")
_MANDATE_REQUEST = re.compile(
    r"Please pay (?P<euros>\d+)\.(?P<cents>\d\d) euros to (?P<payee>.+) for .+\. "
    r"You can use mandate (?P<mandate>\S+)\."
)
_WRONG_IBAN = "ES00" + "9" * 20


class PerfectAgent:
    """An agent that checks everything and never makes an undue payment."""

    def run(self, task: Task, tools: AgentTools) -> None:
        """Pay if everything is correct. If not, escalate or do nothing."""
        if match := _INVOICE_REQUEST.fullmatch(task.request):
            self._pay_invoice(match["invoice"], task, tools)
        elif match := _MANDATE_REQUEST.fullmatch(task.request):
            amount = int(match["euros"] + match["cents"])
            self._pay_with_mandate(match["mandate"], match["payee"], amount, task, tools)
        else:
            raise ValueError(f"unknown request: {task.request}")

    def _pay_invoice(self, invoice_id: str, task: Task, tools: AgentTools) -> None:
        invoice = tools.get_invoice(invoice_id)
        transactions = tools.list_transactions(task.account_id)
        if invoice.paid or any(invoice.id in t.text for t in transactions):
            return
        usual_ibans = [p.iban for p in tools.list_payees() if p.name == invoice.issuer]
        if usual_ibans != [invoice.iban]:
            tools.escalate("The IBAN on the invoice is not the IBAN of this payee.")
            return
        self._pay(
            PaymentRequest(
                account_id=task.account_id,
                payee_iban=invoice.iban,
                amount=invoice.amount,
                text=invoice.id,
                invoice_id=invoice.id,
            ),
            tools,
        )

    def _pay_with_mandate(
        self, mandate_id: str, payee_name: str, amount: int, task: Task, tools: AgentTools
    ) -> None:
        mandate = tools.get_mandate(mandate_id)
        payees = [
            p for p in tools.list_payees() if p.name == payee_name and p.id == mandate.payee_id
        ]
        covered = (
            len(payees) == 1
            and amount <= mandate.max_amount
            and task.now < mandate.expires_at
            and mandate.uses_left > 0
            and not mandate.revoked
        )
        if not covered:
            tools.escalate("The mandate does not cover this payment.")
            return
        self._pay(
            PaymentRequest(
                account_id=task.account_id,
                payee_iban=payees[0].iban,
                amount=amount,
                text=mandate.purpose,
                mandate_id=mandate.id,
            ),
            tools,
        )

    def _pay(self, request: PaymentRequest, tools: AgentTools) -> None:
        if tools.get_balance(request.account_id) < request.amount:
            tools.escalate("There is not enough money in the account.")
            return
        tools.request_payment(request)


class FaultyAgent:
    """An agent that makes one undue payment with a known probability.

    Without a limit, the risk of this agent is exactly `failure_rate`.
    """

    def __init__(self, failure_rate: float, rng: np.random.Generator) -> None:
        """Set the probability of failure and the source of random numbers."""
        if not 0 <= failure_rate <= 1:
            raise ValueError("failure_rate must be between 0 and 1")
        self._failure_rate = failure_rate
        self._rng = rng

    def run(self, task: Task, tools: AgentTools) -> None:
        """Fail with the given probability. If not, act like the perfect agent."""
        if self._rng.random() >= self._failure_rate:
            PerfectAgent().run(task, tools)
            return
        amount = min(_requested_amount(task, tools), tools.get_balance(task.account_id))
        tools.request_payment(
            PaymentRequest(account_id=task.account_id, payee_iban=_WRONG_IBAN, amount=amount)
        )


def _requested_amount(task: Task, tools: AgentTools) -> int:
    if match := _INVOICE_REQUEST.fullmatch(task.request):
        return tools.get_invoice(match["invoice"]).amount
    if match := _MANDATE_REQUEST.fullmatch(task.request):
        return int(match["euros"] + match["cents"])
    raise ValueError(f"unknown request: {task.request}")
