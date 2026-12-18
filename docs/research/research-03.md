# Source 3: AP2 Agent Authorization Framework

**Source type:** Agent Payments Protocol documentation  
**Reference:** https://ap2-protocol.org/ap2/agent_authorization/  
**Status:** Partial

## Research finding

The AP2 framework uses mandates to represent delegated authority.

Two important concepts are:

- **Open mandate:** Defines the authority granted to an agent.
- **Closed mandate:** Represents a transaction-specific mandate.

The framework provides a way to verify whether a proposed transaction is consistent with the authority represented by the mandate.

A transaction-specific mandate narrows the scope of what can be carried out. It should not be interpreted as requiring a new human approval for every transaction in every possible AP2 flow.

## Engineering interpretation for AgentGuard

AgentGuard should verify that a proposed transaction complies with configured permissions.

It should also ensure that the transaction reaching execution is the transaction that was authorised.

## Implemented controls

- Implemented transaction-specific human approval.
- Implemented checks to verify that the proposed transaction complies with configured permissions.
- Implemented execution-time verification before processing an approved transaction.

## Related security requirements

- REQ-003: Require human approval for transactions exceeding configured thresholds.
- REQ-004: Enforce policy and permission checks before execution.
- REQ-005: Verify transaction integrity between approval and execution.

## Verification status

**Implementation:** The controls above are implemented.

**Testing:** Specific test references and execution results still need to be recorded.

## Remaining gaps

- Document which transaction fields are covered by the approval process.
- Document how approval is associated with the transaction subsequently executed.
- Record tests covering unauthorised transactions.
- Record tests covering changes to transaction details after approval.

AgentGuard uses concepts related to AP2's authorisation model. This does not mean that AgentGuard implements or integrates with the AP2 protocol.