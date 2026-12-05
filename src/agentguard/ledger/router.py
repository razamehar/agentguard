from fastapi import APIRouter, Query

from agentguard.ledger.service import (
    get_daily_spending_summary,
    get_transaction_history,
)

router = APIRouter(tags=["Ledger"])


@router.get("/ledger")
async def transaction_history(limit: int = Query(default=100, ge=1, le=500)):
    return {"transactions": get_transaction_history(limit)}


@router.get("/ledger/summary")
async def daily_spending_summary():
    return get_daily_spending_summary()