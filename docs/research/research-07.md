# Source 7: SoK: Security of Autonomous LLM Agents in Agentic Commerce

**Source type:** Research preprint  
**Reference:** https://arxiv.org/abs/2604.15367  
**Status:** Partial

## Research finding

Security risks in agentic commerce extend across the complete transaction lifecycle.

Relevant areas include:

- Agent integrity.
- Transaction authorisation.
- Trust between agents.
- Market manipulation.
- Regulatory and compliance concerns.

A transaction can be exposed to risks at multiple stages. Securing only the final payment operation may not protect the earlier decisions and interactions that determine what gets paid.

## Engineering interpretation for AgentGuard

AgentGuard should apply security checks at the transaction level.

The key objective is to ensure that a transaction is permitted, its recipient is valid, its details remain unchanged, and sensitive transactions receive appropriate human approval.

## Implemented controls

- Implemented transaction-level security checks.
- Implemented recipient validation and allowlisting.
- Implemented transaction integrity verification.
- Implemented human approval for sensitive transactions.

## Related security requirements

- REQ-002: Validate recipients against permitted recipients.
- REQ-003: Require human approval for transactions exceeding configured thresholds.
- REQ-004: Enforce policy and permission checks before execution.
- REQ-005: Verify transaction integrity between approval and execution.

## Verification status

**Implementation:** The controls above are implemented.

**Testing:** Specific test references and execution results still need to be recorded.

## Remaining gaps

- Assess risks involving manipulated transaction instructions.
- Assess trust and identity when transactions involve multiple agents.
- Consider risks arising from sequences of financial actions.
- Record tests covering invalid recipients, unauthorised transactions, and transaction tampering.
- Assess which additional commerce risks are outside AgentGuard's current scope.

AgentGuard currently focuses on transaction authorisation and integrity. It does not claim to address every security risk associated with agentic commerce.