# AgentGuard Research Cards

These cards document how eight research and security guidance sources inform AgentGuard's design and implementation.

The objective is to maintain traceability between:

Research findings → Security requirements → Design decisions → Implementation → Adversarial testing.

Each card records the relevant research findings, their engineering implications, the controls implemented in AgentGuard, and remaining gaps.

## Research source index

| File | Source | Status |
|---|---|---|
| research-01.md | OWASP LLM03:2026 Excessive Agency | Partial |
| research-02.md | OWASP Top 10 for Agentic Applications 2026, ASI02 | Partial |
| research-03.md | AP2 Agent Authorization Framework | Partial |
| research-04.md | Beyond the Mandate | Partial |
| research-05.md | AgentGuard: An Attribute-Based Access Control Framework | Partial |
| research-06.md | Authorization Architectures for Tool-Using AI Agents | Partial |
| research-07.md | SoK: Security of Autonomous LLM Agents in Agentic Commerce | Partial |
| research-08.md | Compositional Security for Blockchain-Based Agentic Commerce | Partial |

## Status definitions

- **Partial:** AgentGuard implements some controls relevant to the source, but does not implement the complete security model or address every risk discussed by the source.
- **Implemented:** The corresponding functionality exists in the AgentGuard codebase.
- **Tested:** A relevant test has been executed successfully, with the test location and result recorded.
- **Not recorded:** The implementation or test evidence still needs to be documented.

## Important implementation boundary

AgentGuard currently uses a simulated payment ledger.

It is a research-informed security prototype, not a live banking or payment integration.

The project does not claim integration with a bank, payment provider, Open Bank Project sandbox, or blockchain network.

Source 8 informs the design of transaction integrity controls. The current HMAC-SHA256 implementation should not be confused with blockchain-based transaction signing or settlement.

## Evidence discipline

A control being implemented does not automatically mean that it has been tested.

Where implementation has been confirmed but test evidence has not yet been recorded, the research card identifies that distinction.

Exact source-code paths and test references should be added as the codebase is reviewed.