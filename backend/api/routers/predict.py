"""Prediction routes.

``POST /predict/{model_type}`` runs any served model and answers with one
item-schema object; ``GET /models`` lists the served models, default first.
The server keeps every detection at or above ``min(threshold, SCORE_FLOOR)``
so the client slider can filter locally.
"""

from __future__ import annotations

from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query
from fastapi.concurrency import run_in_threadpool

from ml.core.constants import DEFAULT_SCORE_THRESHOLD

from ...domain.errors import DomainError
from ...schemas.prediction import (
    ModelCatalogOut,
    ModelSummaryOut,
    PredictionErrorOut,
    PredictionItemErrorOut,
    PredictionItemOut,
    PredictionOut,
)
from ...services.prediction_service import Prediction, PredictionRequest
from ..dependencies import CurrentUserDep, PredictionServiceDep, get_current_user
from ..uploads import ImageUploadDep

router = APIRouter(tags=["detection"])
logger = structlog.get_logger(__name__)

SCORE_FLOOR = 0.1

ThresholdArg = Annotated[
    float, Query(ge=0.0, le=1.0, description="Client confidence threshold")
]
ExplainArg = Annotated[
    bool, Query(description="Compute a Grad-CAM heatmap (explainable models only)")
]


def _prediction_request(
    model_type: str,
    upload: ImageUploadDep,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
    explain: ExplainArg = False,
) -> PredictionRequest:
    """Parse a request: keep detections down to the floor for the slider."""
    return PredictionRequest(
        model_type=model_type,
        upload=upload,
        threshold=threshold,
        score_floor=min(threshold, SCORE_FLOOR),
        explain=explain,
    )


PredictionRequestDep = Annotated[PredictionRequest, Depends(_prediction_request)]


def _present(prediction: Prediction) -> PredictionOut:
    """Map a prediction onto the HTTP schema."""
    result = prediction.result
    return PredictionOut(
        boxes=result.boxes,
        labels=result.labels,
        scores=result.scores,
        label_names=result.label_names,
        heatmap=result.heatmap,
        model_type=result.model_type,
        model_version=result.model_version,
        image_id=prediction.image_id,
    )


@router.get("/models", dependencies=[Depends(get_current_user)])
def list_models(predictions: PredictionServiceDep) -> ModelCatalogOut:
    """List the served models, default first."""
    return ModelCatalogOut(
        models=[ModelSummaryOut.model_validate(info) for info in predictions.models()]
    )


@router.post("/predict/{model_type}")
async def predict(
    current_user: CurrentUserDep,
    request: PredictionRequestDep,
    predictions: PredictionServiceDep,
) -> PredictionItemOut | PredictionItemErrorOut:
    """Run a served model (see ``GET /models``); domain errors stay HTTP errors.

    Inference and persistence block, so they run off the event loop; any other
    failure answers ``INFERENCE_FAILED`` without internals.
    """
    try:
        prediction = await run_in_threadpool(predictions.run, current_user, request)
        return PredictionItemOut(result=_present(prediction))
    except DomainError:
        raise
    except Exception:
        logger.exception("inference_failed", model_type=request.model_type)
        return PredictionItemErrorOut(
            error=PredictionErrorOut(
                code="INFERENCE_FAILED", message="Inference failed"
            )
        )
