from fastapi import APIRouter

from agentguard.domain.models import PolicySettings
from agentguard.policies.service import (
    get_policy_settings,
    update_policy_settings,
)

router = APIRouter(tags=["Spending Policies"])


@router.get("/policies")
async def read_policy_settings():
    return get_policy_settings()


@router.put("/policies")
async def change_policy_settings(settings: PolicySettings):
    return update_policy_settings(settings)
