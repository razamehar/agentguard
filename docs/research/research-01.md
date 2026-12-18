# Source 1: OWASP LLM03:2026 Excessive Agency

**Source type:** OWASP security guidance  
**Reference:** https://genai.owasp.org/llm2026/llm032026-excessive-agency  
**Status:** Partial

## Research finding

Excessive agency occurs when an AI system has more capabilities, permissions, or autonomy than it needs.

An agent can cause harm by misusing legitimate tools, acting on manipulated instructions, or performing actions outside the authority intended by the user.

Relevant security principles include:

- Applying least privilege.
- Restricting unnecessary capabilities and permissions.
- Enforcing security policies before actions are executed.
- Requiring human approval for consequential actions.

## Engineering interpretation for AgentGuard

Financial actions should not rely solely on the agent's decision.

An independent security layer should verify whether a proposed transaction is permitted before allowing execution.

Transaction amount, spending limits, recipient permissions, and approval requirements should be enforced.

## Implemented controls

- Implemented transaction amount limits and daily spending limits.
- Implemented recipient allowlisting and validation.
- Implemented human approval for transactions exceeding the configured threshold.
- Implemented permission and policy checks before execution.

## Related security requirements

- REQ-001: Enforce transaction and spending limits.
- REQ-002: Validate recipients against permitted recipients.
- REQ-003: Require human approval for transactions exceeding configured thresholds.
- REQ-004: Enforce policy and permission checks before execution.

## Verification status

**Implementation:** The controls above are implemented.

**Testing:** Specific test references and execution results for these controls still need to be recorded.

## Remaining gaps

- Record the relevant code locations.
- Record tests covering transaction limits and daily spending limits.
- Record tests covering recipient allowlisting.
- Record tests covering approval thresholds.
- Assess whether the policy layer covers every route through which a financial action can be executed.

AgentGuard addresses selected excessive-agency risks in financial transactions. It should not be described as fully mitigating all risks covered by OWASP LLM03.