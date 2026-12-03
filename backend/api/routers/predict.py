"""Prediction routes for Faster R-CNN and YOLOv8.

v1 (``/predict``, ``/predict-yolo``) returns the bare ``PredictionResult`` and
filters at the requested threshold. v2 (``/v2/predict``, ``/v2/predict/yolo``)
returns an item-schema envelope and keeps every detection at or above
``min(threshold, V2_SCORE_FLOOR)`` so the client slider can filter locally.
"""

from __future__ import annotations

from typing import Annotated

import structlog
from fastapi import APIRouter, Query
from fastapi.concurrency import run_in_threadpool

from ml.core.constants import DEFAULT_SCORE_THRESHOLD, ModelType

from ...core.exceptions import DomainError
from ...models import User
from ...schemas.prediction import (
    InferenceItemError,
    InferenceItemOk,
    ItemError,
    PredictionResult,
)
from ...services.prediction_service import (
    ImageUpload,
    PredictionRequest,
    PredictionService,
)
from ..dependencies import CurrentUser, PredictionServiceDep
from ..uploads import ImageUploadDep

router = APIRouter(tags=["detection"])
logger = structlog.get_logger(__name__)

V2_SCORE_FLOOR = 0.1

ThresholdArg = Annotated[
    float, Query(ge=0.0, le=1.0, description="Client confidence threshold")
]
ExplainArg = Annotated[bool, Query(description="When true, compute Grad-CAM heatmap")]


def _v1_request(
    model_type: ModelType, upload: ImageUpload, threshold: float, *, explain: bool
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
    model_type: ModelType, upload: ImageUpload, threshold: float, *, explain: bool
) -> PredictionRequest:
    """v2 keeps detections down to the floor; the client applies the threshold."""
    return PredictionRequest(
        model_type=model_type,
        upload=upload,
        threshold=threshold,
        score_floor=min(threshold, V2_SCORE_FLOOR),
        explain=explain,
    )


async def _predict(
    predictions: PredictionService, user: User, request: PredictionRequest
) -> PredictionResult:
    """Run blocking inference and persistence off the event loop."""
    return await run_in_threadpool(predictions.run, user, request)


async def _predict_item(
    predictions: PredictionService, user: User, request: PredictionRequest
) -> InferenceItemOk | InferenceItemError:
    """Wrap a prediction in the v2 item envelope; domain errors stay HTTP errors."""
    try:
        return InferenceItemOk(result=await _predict(predictions, user, request))
    except DomainError:
        raise
    except Exception:
        logger.exception("inference_failed", model_type=request.model_type)
        return InferenceItemError(
            error=ItemError(code="INFERENCE_FAILED", message="Inference failed")
        )


@router.post("/predict", response_model=PredictionResult)
async def predict(
    current_user: CurrentUser,
    upload: ImageUploadDep,
    predictions: PredictionServiceDep,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
) -> PredictionResult:
    """Run Faster R-CNN (with Grad-CAM) on an uploaded MRI image."""
    request = _v1_request(ModelType.FASTER_RCNN, upload, threshold, explain=True)
    return await _predict(predictions, current_user, request)


@router.post("/predict-yolo", response_model=PredictionResult)
async def predict_yolo(
    current_user: CurrentUser,
    upload: ImageUploadDep,
    predictions: PredictionServiceDep,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
) -> PredictionResult:
    """Run YOLOv8 on an uploaded MRI image."""
    request = _v1_request(ModelType.YOLO, upload, threshold, explain=False)
    return await _predict(predictions, current_user, request)


@router.post("/v2/predict", tags=["detection-v2"])
async def predict_v2(
    current_user: CurrentUser,
    upload: ImageUploadDep,
    predictions: PredictionServiceDep,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
    explain: ExplainArg = False,
) -> InferenceItemOk | InferenceItemError:
    """Run Faster R-CNN; returns a single item-schema object."""
    request = _v2_request(ModelType.FASTER_RCNN, upload, threshold, explain=explain)
    return await _predict_item(predictions, current_user, request)


@router.post("/v2/predict/yolo", tags=["detection-v2"])
async def predict_yolo_v2(
    current_user: CurrentUser,
    upload: ImageUploadDep,
    predictions: PredictionServiceDep,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
) -> InferenceItemOk | InferenceItemError:
    """Run YOLOv8; returns a single item-schema object."""
    request = _v2_request(ModelType.YOLO, upload, threshold, explain=False)
    return await _predict_item(predictions, current_user, request)
