# Source 4: Beyond the Mandate: A Systematic Security Analysis of the Agent Payments Protocol (AP2)

**Source type:** Research preprint  
**Reference:** https://arxiv.org/abs/2608.23858  
**Status:** Partial

## Research finding

Protecting a payment mandate after it has been created is not sufficient to guarantee the security of the complete authorisation process.

Manipulated information or decisions before authorisation can influence the transaction that is presented for approval.

A separate risk exists when transaction details are changed after approval but before execution.

This creates two important security concerns:

1. **Pre-authorisation manipulation:** Manipulated inputs influence the transaction presented for approval.
2. **Post-approval mutation:** Transaction details change after approval but before execution.

A secure payment process should maintain consistency between the transaction proposed, approved, and executed.

## Engineering interpretation for AgentGuard

AgentGuard should cryptographically bind approval to the transaction details that were reviewed.

Before execution, it should verify that those details have not changed.

## Implemented controls

- Implemented HMAC-SHA256 transaction fingerprinting.
- Implemented fingerprint verification before execution.
- Implemented rejection when transaction details change after approval.
- Tested the transaction tampering scenario and confirmed that the modified transaction was rejected.

## Related security requirements

- REQ-005: Verify transaction integrity between approval and execution.

## Verification status

**Implementation:** The transaction fingerprinting and verification controls are implemented.

**Testing:** A post-approval transaction tampering scenario has been tested successfully. The modified transaction was rejected.

**Evidence still required:** Record the exact test file, test name, and relevant execution output.

## Remaining gaps

- Document which transaction fields are included in the fingerprint.
- Document how transaction data is serialised before fingerprint generation and verification.
- Document how the HMAC secret is stored and protected.
- Record the exact test location and output.
- Assess pre-authorisation manipulation separately.
- Assess replay protection separately. A transaction fingerprint alone should not be described as replay protection unless a nonce or equivalent mechanism is implemented and tested.

The current implementation demonstrates transaction integrity checking between approval and execution. It does not by itself establish protection against every attack identified by the research.