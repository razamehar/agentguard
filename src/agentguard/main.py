from fastapi import FastAPI

from agentguard.api.router import router
from agentguard.storage.database import init_db

init_db()

app = FastAPI(
    title="AgentGuard",
    description="A trust and authorisation layer for autonomous AI transactions.",
    version="0.1.0",
)

app.include_router(router)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "agentguard"}
