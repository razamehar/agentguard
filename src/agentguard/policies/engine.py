from agentguard.domain.models import (
    AuthorizationDecision,
    AuthorizationStatus,
    PaymentProposal,
    TransactionType,
    UserPolicy,
)


def evaluate_payment(
    payment: PaymentProposal,
    policy: UserPolicy,
) -> AuthorizationDecision:

    if payment.amount > policy.max_transaction_amount:
        return AuthorizationDecision(
            status=AuthorizationStatus.REJECTED,
            reasons=["Payment exceeds the user's authorised spending limit."],
        )

    if (
        payment.transaction_type == TransactionType.BANK_TRANSFER
        and policy.require_approved_recipient
        and payment.recipient_iban not in policy.approved_recipients
    ):
        return AuthorizationDecision(
            status=AuthorizationStatus.REJECTED,
            reasons=["Recipient is not on the approved recipient list."],
        )

    if payment.amount > policy.approval_threshold:
        return AuthorizationDecision(
            status=AuthorizationStatus.REQUIRES_APPROVAL,
            reasons=["Payment exceeds the threshold for automatic approval."],
            requires_human_approval=True,
        )

    return AuthorizationDecision(
        status=AuthorizationStatus.APPROVED,
        reasons=["Payment satisfies all authorisation policies."],
    )