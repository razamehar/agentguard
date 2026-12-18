# Source 5: AgentGuard: An Attribute-Based Access Control Framework for Tool-Use LLM-Based Agent

**Source type:** Research preprint  
**Reference:** https://arxiv.org/abs/2605.28071  
**Status:** Partial

## Research finding

The paper describes an attribute-based access control framework for tool-using AI agents.

The main idea is to introduce a separate security layer that evaluates whether an agent's requested action should be permitted.

Access decisions can be based on attributes such as:

- Subject: Who or what is requesting the action.
- Action: What operation is being requested.
- Resource: What resource the action affects.
- Context: The relevant conditions under which the action is requested.

This approach separates policy enforcement from the agent's own decision-making.

## Engineering interpretation for AgentGuard

Financial transactions should be evaluated by an independent policy layer.

The decision should consider transaction attributes such as amount, recipient, and spending limits.

Approval requirements should also be enforced independently of the agent's reasoning.

## Implemented controls

- Implemented a separate policy evaluation layer.
- Implemented policy checks based on transaction attributes, including amount, recipient, and spending limits.
- Implemented approval requirements based on transaction thresholds.

## Related security requirements

- REQ-001: Enforce transaction and spending limits.
- REQ-002: Validate recipients against permitted recipients.
- REQ-003: Require human approval for transactions exceeding configured thresholds.
- REQ-004: Enforce policy and permission checks before execution.

## Verification status

**Implementation:** The controls above are implemented.

**Testing:** Specific test references and execution results still need to be recorded.

## Remaining gaps

- Document the attributes evaluated by the policy layer.
- Document how policy decisions are represented and enforced.
- Record tests for permitted and rejected transactions.
- Assess whether policies can consider the identity of the requesting agent or user.
- Assess whether restrictions should also apply to sequences of actions.

The current implementation applies attribute-based policy concepts to financial transaction validation. It should not be described as a complete implementation of the research framework.