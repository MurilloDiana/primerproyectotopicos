"""Adaptador del clasificador original. No entrena ni reemplaza el modelo."""
from app.schemas.predict import ModelSummary, Prediction, PredictResponse
from app.schemas.review import ReviewRequest
from app.services import model_service


def predict_review(text: str) -> PredictResponse:
    request = ReviewRequest(text=text)
    if not model_service.is_model_loaded():
        raise RuntimeError('El modelo de prediccion no esta disponible')
    result = model_service.predict(request.text)
    return PredictResponse(
        prediction=Prediction(stars=result['stars'], confidence=result['confidence'],
                              probabilities=result['probabilities']),
        model=ModelSummary(name=result['model_name'], method=result['method']),
    )
