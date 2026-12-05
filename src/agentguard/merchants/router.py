from fastapi import APIRouter

from agentguard.domain.models import MerchantInput
from agentguard.merchants.service import (
    add_merchant,
    delete_merchant,
    list_merchants,
)

router = APIRouter(tags=["Merchant Management"])


@router.post("/merchants")
async def create_merchant(merchant: MerchantInput):
    return add_merchant(merchant.name, merchant.description)


@router.get("/merchants")
async def get_merchants():
    return {"merchants": list_merchants()}


@router.delete("/merchants/{merchant_id}")
async def remove_merchant(merchant_id: str):
    delete_merchant(merchant_id)

    return {
        "merchant_id": merchant_id,
        "message": "Merchant removed successfully.",
    }