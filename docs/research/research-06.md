# Source 6: Authorization Architectures for Tool-Using AI Agents

**Source type:** Research preprint  
**Reference:** https://arxiv.org/abs/2609.15906  
**Status:** Partial

## Research finding

Authorization for tool-using agents requires more than deciding whether an agent can access a tool.

The authority behind an action should remain constrained and traceable.

Important considerations include:

- Identifying the authority under which an agent operates.
- Enforcing permissions when an action is executed.
- Maintaining appropriate approval boundaries.
- Recording actions and authorisation decisions.
- Preventing delegated agents or components from exceeding their permitted authority.

## Engineering interpretation for AgentGuard

AgentGuard should enforce transaction permissions independently of the agent.

Human approval and execution-time authorisation should be recorded so that financial actions and their approval decisions can be audited.

## Implemented controls

- Implemented human approval and rejection.
- Implemented audit events to record transaction and approval activity.
- Implemented execution-time authorisation checks.
- Implemented validation against configured transaction permissions.

## Related security requirements

- REQ-003: Require human approval for transactions exceeding configured thresholds.
- REQ-004: Enforce policy and permission checks before execution.
- REQ-006: Record transaction and approval activity through audit events.

## Verification status

**Implementation:** The controls above are implemented.

**Testing:** Specific test references and execution results still need to be recorded.

## Remaining gaps

- Document the structure and contents of audit events.
- Verify that rejected transactions and approval decisions are recorded.
- Assess whether audit records can be modified or deleted.
- Record tests for execution-time authorisation.
- Assess delegated authority and permission propagation if AgentGuard is extended to support multiple agents or delegated tools.

The current implementation provides transaction approval, execution-time checks, and audit events. It does not establish a complete multi-agent authority hierarchy.