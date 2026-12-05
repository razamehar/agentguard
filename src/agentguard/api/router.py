
from fastapi import APIRouter, Depends

from agentguard.security.auth import require_auth
from agentguard.approvals.router import router as approvals_router
from agentguard.audit.router import router as audit_router
from agentguard.ledger.router import router as ledger_router
from agentguard.merchants.router import router as merchants_router
from agentguard.payments.router import router as payments_router
from agentguard.policies.router import router as policies_router
from agentguard.recipients.router import router as recipients_router
from agentguard.security.router import router as security_router

router = APIRouter(dependencies=[Depends(require_auth)])

router.include_router(recipients_router)
router.include_router(merchants_router)
router.include_router(payments_router)
router.include_router(approvals_router)
router.include_router(security_router)
router.include_router(audit_router)
router.include_router(policies_router)
router.include_router(ledger_router)
