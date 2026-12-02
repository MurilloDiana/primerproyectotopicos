from fastapi import APIRouter
from app.schemas.agent import AgentRequest, AgentResponse
from app.services.agent_service import run_agent

router = APIRouter(tags=['Agent'])


@router.post('/agent', response_model=AgentResponse, summary='Asistente de análisis de reseñas')
def analyze_with_agent(request: AgentRequest):
    return run_agent(request)
