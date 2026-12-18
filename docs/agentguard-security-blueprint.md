
# AgentGuard: Research to Engineering

## Purpose

This document translates findings from AI security research, protocols
and security frameworks into engineering requirements and implementation
decisions for AgentGuard.

It maintains traceability between:

Research findings → Security requirements → Design decisions →
Implementation → Adversarial testing.

Only controls supported by actual implementation and test evidence
should be marked as implemented or tested.

---

## 1. Threat Model

Define the assets, trust boundaries, actors and threats that
AgentGuard is designed to address.

**Status:** To be developed.

## 2. Attack Scenarios

Document relevant attacks against AI-driven financial transactions.

For each scenario, record:
- Attack description
- Attacker capability
- Target asset
- Potential impact
- Expected AgentGuard response

**Status:** To be developed.

## 3. Security Requirements

Maintain a numbered list of security requirements derived
from research and the threat model.

| Requirement ID | Security requirement | Source | Priority | Status |
|---|---|---|---|---|
| REQ-001 | To be defined | To be defined | TBD | Proposed |

## 4. Architecture and Components

Document AgentGuard's architecture, components, responsibilities
and interactions.

**Status:** To be developed.

## 5. Security Controls

Document the security controls proposed or implemented in AgentGuard.

For each control, record:
- Security objective
- Threat addressed
- Design approach
- Implementation status
- Relevant code references

## 6. Research-to-Implementation Traceability

Map findings from research papers and security frameworks
to AgentGuard requirements, design decisions, implementation
and adversarial tests.

| ID | Source and exact section | Research finding | Requirement ID | Design decision | Implementation reference | Test reference | Status |
|---|---|---|---|---|---|---|---|
| TBD | TBD | TBD | TBD | TBD | TBD | TBD | Proposed |

## 7. Adversarial Tests

Document tests designed to verify whether AgentGuard's security
controls withstand malicious or unexpected inputs and actions.

| Test ID | Attack scenario | Expected behaviour | Actual result | Test location | Status |
|---|---|---|---|---|---|
| TBD | TBD | TBD | TBD | TBD | Not implemented |

## 8. Supporting Research and References

Maintain the research sources used to inform AgentGuard.

For each source, record:
- Full title and authors
- Publication or version
- Relevant sections
- Key findings
- Related requirement IDs

## 9. Open Questions

Record unresolved research, architecture and implementation questions.

## 10. Implementation Status and Outstanding Work

Maintain a summary of:
- Implemented controls
- Tested controls
- Controls awaiting implementation
- Known limitations
- Outstanding engineering work

---

## Status Definitions

- Proposed: A control or requirement has been identified but not finalised.
- Designed: The engineering approach has been documented.
- Implemented: Corresponding functionality exists in the code.
- Tested: Relevant tests have been executed successfully.
