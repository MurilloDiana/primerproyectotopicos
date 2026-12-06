from contextlib import asynccontextmanager
import logging
import os
from app.core.agent_logging import configure_agent_logging
from fastapi import FastAPI
from app.routers.health import router as health_router
from app.routers.preprocess import router as preprocess_router
from app.routers.predict import router as predict_router
from app.routers.models import router as models_router
from app.routers.agent import router as agent_router
from app.services.model_service import load_model

logging.basicConfig(
    level=os.getenv("AGENT_LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
configure_agent_logging()
API_V1_PREFIX = "/api/v1"

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
     Lo que esta antes del yield corre al iniciar la app;
     lo que va despues, al apagarla
    """
    load_model()
    yield


app = FastAPI(title="reseña de productos",
              description= """API que consume el modelo de NLP 
                        para estimar la puntuación de una reseña.""",
              lifespan=lifespan,
             )

app.include_router(health_router, prefix=API_V1_PREFIX)
app.include_router(preprocess_router, prefix=API_V1_PREFIX)
app.include_router(predict_router, prefix=API_V1_PREFIX)
app.include_router(models_router, prefix=API_V1_PREFIX)
app.include_router(agent_router, prefix=API_V1_PREFIX)
