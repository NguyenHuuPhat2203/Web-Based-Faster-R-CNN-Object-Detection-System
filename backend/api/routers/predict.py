"""Prediction routes.

``POST /v2/predict/{model_type}`` runs any served model and answers with the
item-schema envelope; ``GET /v2/models`` lists the served models, default
first. v2 keeps every detection at or above ``min(threshold, V2_SCORE_FLOOR)``
so the client slider can filter locally.

Fixed-model routes stay for existing clients: v1 (``/predict``,
``/predict-yolo``) returns the bare ``PredictionOut`` filtered at the
requested threshold; ``/v2/predict`` and ``/v2/predict/yolo`` are deprecated
aliases of the generic v2 route.
"""

from __future__ import annotations

from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query
from fastapi.concurrency import run_in_threadpool

from ml.core.constants import DEFAULT_SCORE_THRESHOLD, ModelType

from ...domain.entities import User
from ...domain.errors import DomainError
from ...schemas.prediction import (
    ModelCatalogOut,
    ModelSummaryOut,
    PredictionErrorOut,
    PredictionItemErrorOut,
    PredictionItemOut,
    PredictionOut,
)
from ...services.prediction_service import (
    ImageUpload,
    Prediction,
    PredictionRequest,
    PredictionService,
)
from ..dependencies import CurrentUserDep, PredictionServiceDep, get_current_user
from ..uploads import ImageUploadDep

router = APIRouter(tags=["detection"])
logger = structlog.get_logger(__name__)

V2_SCORE_FLOOR = 0.1

ThresholdArg = Annotated[
    float, Query(ge=0.0, le=1.0, description="Client confidence threshold")
]
ExplainArg = Annotated[
    bool, Query(description="Compute a Grad-CAM heatmap (explainable models only)")
]


def _v1_request(
    model_type: str, upload: ImageUpload, threshold: float, *, explain: bool
) -> PredictionRequest:
    """v1 filters on the server: nothing under the threshold comes back."""
    return PredictionRequest(
        model_type=model_type,
        upload=upload,
        threshold=threshold,
        score_floor=threshold,
        explain=explain,
    )


def _v2_request(
    model_type: str,
    upload: ImageUploadDep,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
    explain: ExplainArg = False,
) -> PredictionRequest:
    """Parse a v2 request: keep detections down to the floor for the slider."""
    return PredictionRequest(
        model_type=model_type,
        upload=upload,
        threshold=threshold,
        score_floor=min(threshold, V2_SCORE_FLOOR),
        explain=explain,
    )


V2RequestDep = Annotated[PredictionRequest, Depends(_v2_request)]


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


async def _predict(
    predictions: PredictionService, user: User, request: PredictionRequest
) -> PredictionOut:
    """Run blocking inference and persistence off the event loop."""
    return _present(await run_in_threadpool(predictions.run, user, request))


async def _predict_item(
    predictions: PredictionService, user: User, request: PredictionRequest
) -> PredictionItemOut | PredictionItemErrorOut:
    """Wrap a prediction in the v2 item envelope; domain errors stay HTTP errors."""
    try:
        return PredictionItemOut(result=await _predict(predictions, user, request))
    except DomainError:
        raise
    except Exception:
        logger.exception("inference_failed", model_type=request.model_type)
        return PredictionItemErrorOut(
            error=PredictionErrorOut(
                code="INFERENCE_FAILED", message="Inference failed"
            )
        )


@router.get(
    "/v2/models",
    tags=["detection-v2"],
    dependencies=[Depends(get_current_user)],
)
def list_models(predictions: PredictionServiceDep) -> ModelCatalogOut:
    """List the served models, default first."""
    return ModelCatalogOut(
        models=[ModelSummaryOut.model_validate(info) for info in predictions.models()]
    )


@router.post("/predict", response_model=PredictionOut)
async def predict(
    current_user: CurrentUserDep,
    upload: ImageUploadDep,
    predictions: PredictionServiceDep,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
) -> PredictionOut:
    """Run Faster R-CNN (with Grad-CAM) on an uploaded MRI image."""
    request = _v1_request(ModelType.FASTER_RCNN, upload, threshold, explain=True)
    return await _predict(predictions, current_user, request)


@router.post("/predict-yolo", response_model=PredictionOut)
async def predict_yolo(
    current_user: CurrentUserDep,
    upload: ImageUploadDep,
    predictions: PredictionServiceDep,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
) -> PredictionOut:
    """Run YOLOv8 on an uploaded MRI image."""
    request = _v1_request(ModelType.YOLO, upload, threshold, explain=False)
    return await _predict(predictions, current_user, request)


@router.post("/v2/predict", tags=["detection-v2"], deprecated=True)
async def predict_v2(
    current_user: CurrentUserDep,
    upload: ImageUploadDep,
    predictions: PredictionServiceDep,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
    explain: ExplainArg = False,
) -> PredictionItemOut | PredictionItemErrorOut:
    """Deprecated alias of ``POST /v2/predict/faster-rcnn``."""
    request = _v2_request(ModelType.FASTER_RCNN, upload, threshold, explain)
    return await _predict_item(predictions, current_user, request)


# Registered before the generic route so "yolo" is not read as a model id.
@router.post("/v2/predict/yolo", tags=["detection-v2"], deprecated=True)
async def predict_yolo_v2(
    current_user: CurrentUserDep,
    upload: ImageUploadDep,
    predictions: PredictionServiceDep,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
) -> PredictionItemOut | PredictionItemErrorOut:
    """Deprecated alias of ``POST /v2/predict/yolov8``."""
    request = _v2_request(ModelType.YOLO, upload, threshold, explain=False)
    return await _predict_item(predictions, current_user, request)


@router.post("/v2/predict/{model_type}", tags=["detection-v2"])
async def predict_with_model(
    current_user: CurrentUserDep,
    request: V2RequestDep,
    predictions: PredictionServiceDep,
) -> PredictionItemOut | PredictionItemErrorOut:
    """Run any served model (see ``GET /v2/models``); one item-schema object."""
    return await _predict_item(predictions, current_user, request)
