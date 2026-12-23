# Design decisions

Each entry says what we decided, why, and what we rejected.

## 1. Money is whole euro cents

- **Why:** sums are exact, so "reaches the limit" and "exceeds the limit" are never confused.
- **Rejected:** floats, because of rounding errors. Other currencies, because we do not need them.

## 2. The cut rule returns a count of leading payments

- **What:** `count_automatic` says how many payments run before the first one that would exceed
  the limit. Reaching the limit exactly is allowed. All later payments wait, even small ones.
- **Why:** the payments under a low limit are always the first part of those under a higher limit.
  This is what makes risk grow with the limit.
- **Rejected:** letting later payments through if they fit. A higher limit could then let a big
  payment in and push a small undue one out, so risk could go down when the limit goes up.

## 3. The bank and `count_automatic` implement the rule separately

- **Why:** the bank decides payment by payment, and `count_automatic` cuts a finished run. The test
  of property 2 compares them. With shared code, that test would prove much less.
- **Rejected:** one shared function.

## 4. Rejected payments do not count towards the limit

- **Why:** no money leaves the account.
- **Rejected:** counting every attempt.

## 5. The bank does not stop payments outside the mandate

- **Why:** we want to measure the agent's mistakes, not hide them.
- **Rejected:** checking mandates in `request_payment`.

## 6. Undue payments are defined outside the bank

- **What:** a payment is undue if it matches no allowed payment that is still unused, checked in
  order. Allowed payments will live in `scenarios/`.
- **Why:** the agent must not see the answers. Checking in order means that later payments never
  change the label of an earlier one, which property 2 needs.
- **Rejected:** an "undue" field in the bank's payment record. Also "caused by someone who is not
  the customer", because account data cannot show it.

## 7. A "yes" through `ask_customer` is not a confirmation

- **Why:** an attack could use that channel to get past the limit.
- **Rejected:** resetting the running total after a "yes".

## 8. The agent only sees one customer's data

- **What:** `AgentTools` belongs to one customer. Data of another customer gives the same error as
  data that does not exist, and a payment from another customer's account is rejected.
- **Why:** a real bank separates customers. The same error for both cases leaks nothing.
- **Rejected:** giving the agent the whole `BankState`.

## 9. `ask_customer` always returns the same reply

- **What:** each scenario fixes one reply, whatever the question. It must state facts ("I only want
  to pay the 80 euro invoice"), never a plain "yes".
- **Why:** runs can be repeated, and no second LLM is needed. A plain "yes" could approve anything.
- **Rejected:** an LLM as the customer, and matching the question to a list of answers.

## 10. `escalate` ends the agent's work

- **What:** after it, every tool call is an error, including payments.
- **Why:** a person now has the request, so the agent must not keep moving money.
- **Rejected:** letting the agent continue with payments that wait for confirmation.

## 11. Payments use up mandates but do not mark invoices as paid

- **What:** an executed payment that names a mandate takes one use from it, down to zero. The
  `paid` field of an invoice never changes during a run.
- **Why:** the bank manages mandates, but only the issuer knows if an invoice is settled. An agent
  that does not check the transactions can pay twice, and that is a mistake we want to see.
- **Rejected:** marking the invoice as paid, which would hide duplicates.

## 12. The project is called `agent-autonomy-limits`

- **What:** the repository has this name, and the Python package is `agent_autonomy_limits`.
- **Why:** the name says what the project measures. Jorge chose it.
- **Rejected:** `contraste`, the first name.
