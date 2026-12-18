# Source 2: OWASP Top 10 for Agentic Applications 2026

**Relevant category:** ASI02 Tool Misuse and Exploitation  
**Source type:** OWASP agentic application security guidance  
**Reference:** https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/  
**Status:** Partial

## Research finding

An AI agent can misuse a legitimate tool even when the tool itself is functioning as intended.

Potential causes include:

- Manipulated instructions.
- Unsafe or unexpected tool arguments.
- Excessive permissions.
- Tool calls that produce an unauthorised outcome.
- Actions that are individually valid but violate the intended security policy.

Security controls should validate the action and its parameters, rather than relying only on whether the agent is permitted to access a tool.

## Engineering interpretation for AgentGuard

A financial action should be evaluated against an independent security policy before payment execution.

The policy should validate important transaction attributes, particularly the amount and recipient.

## Implemented controls

- Implemented policy checks before payment execution.
- Implemented validation of transaction details, including recipient and amount.
- Implemented restrictions on permitted recipients and transaction limits.

## Related security requirements

- REQ-001: Enforce transaction and spending limits.
- REQ-002: Validate recipients against permitted recipients.
- REQ-004: Enforce policy and permission checks before execution.

## Verification status

**Implementation:** The controls above are implemented.

**Testing:** Specific test references and execution results still need to be recorded.

## Remaining gaps

- Record the code locations for policy evaluation and payment execution.
- Record tests for invalid recipients and excessive transaction amounts.
- Assess whether the policy layer consistently protects every payment execution path.
- Consider risks involving sequences of tool calls, rather than evaluating each action in isolation.

AgentGuard currently addresses selected payment-related tool misuse scenarios. This does not establish protection against every category of agent tool misuse.