from fastapi import APIRouter

from agentguard.domain.models import RecipientInput
from agentguard.recipients.service import (
    add_recipient,
    delete_recipient,
    list_recipients,
    update_recipient,
)

router = APIRouter(tags=["Recipient Management"])


@router.post("/recipients")
async def create_recipient(recipient: RecipientInput):
    return add_recipient(recipient.name, recipient.iban)


@router.get("/recipients")
async def get_recipients():
    return {"recipients": list_recipients()}


@router.put("/recipients/{recipient_id}")
async def edit_recipient(recipient_id: str, recipient: RecipientInput):
    return update_recipient(recipient_id, recipient.name, recipient.iban)


@router.delete("/recipients/{recipient_id}")
async def remove_recipient(recipient_id: str):
    delete_recipient(recipient_id)

    return {
        "recipient_id": recipient_id,
        "message": "Recipient removed successfully.",
    }
