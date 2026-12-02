from typing import Literal, Annotated
from pydantic import BaseModel, Field, ConfigDict, StringConstraints
from app.schemas.review import ReviewText
from app.schemas.predict import PredictResponse

Route = Literal['analyze', 'concept', 'clarify', 'out_of_scope']
Status = Literal['ok', 'needs_input', 'out_of_scope', 'prediction_error', 'llm_error']


class AgentRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
    review: ReviewText | None = None


class Decision(BaseModel):
    model_config = ConfigDict(extra='forbid')
    route: Route
    review: ReviewText | None = None


class AgentResponse(BaseModel):
    run_id: str
    route: Route | None = None
    status: Status
    message: str
    prediction: PredictResponse | None = None
    trace: list[dict] = Field(default_factory=list)
