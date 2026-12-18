# Source 8: Compositional Security for Blockchain-Based Agentic Commerce

**Source type:** Research article  
**Reference:** https://doi.org/10.1002/eng2.71062  
**Status:** Partial

## Research finding

The paper explores how security properties can be composed across agent identity, authorisation, and settlement in blockchain-based agentic commerce.

An important principle is to maintain a verifiable relationship between:

- The identity or authority of the agent.
- The mandate authorising the transaction.
- The transaction or settlement details.

Cryptographic commitments and freshness mechanisms can help prevent transaction details from being changed or reused in an unauthorised way.

Some mechanisms discussed in this context are specific to blockchain systems and should not automatically be assumed necessary for non-blockchain implementations.

## Engineering interpretation for AgentGuard

The transferable principle is that the transaction approved by the authorisation process should be cryptographically linked to the transaction subsequently executed.

AgentGuard applies this principle through transaction fingerprinting and verification.

## Implemented controls

- Implemented cryptographic binding of approved transaction details using HMAC-SHA256 fingerprints.
- Implemented verification of the fingerprint before execution.
- Implemented a simulated payment ledger.
- Implemented checks to prevent transaction details from changing between approval and execution.

## Related security requirements

- REQ-005: Verify transaction integrity between approval and execution.

## Verification status

**Implementation:** The controls above are implemented.

**Testing:** The post-approval transaction tampering scenario has been tested successfully, and the modified transaction was rejected.

**Evidence still required:** Record the test location and execution output.

## Remaining gaps

- Document exactly which transaction attributes are included in the HMAC fingerprint.
- Document how the HMAC secret is managed.
- Assess nonce-based freshness and replay prevention separately.
- Record test evidence for transaction integrity verification.
- Consider whether stronger identity-to-authorisation binding is needed in future versions.

## Implementation boundary

The current AgentGuard implementation uses HMAC-SHA256 and a simulated payment ledger.

It does not implement blockchain-based signing, smart contracts, or blockchain settlement.

The research is used to inform the transaction integrity design, not to claim blockchain compatibility.