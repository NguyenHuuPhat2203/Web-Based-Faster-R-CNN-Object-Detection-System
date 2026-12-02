"""Prediction routes for Faster R-CNN and YOLOv8.

v1 (``/predict``, ``/predict-yolo``) returns the bare ``PredictionResult`` and
filters at the requested threshold. v2 (``/v2/predict``, ``/v2/predict/yolo``)
returns an item-schema envelope and keeps every detection at or above
``min(threshold, V2_SCORE_FLOOR)`` so the client slider can filter locally.
"""

from __future__ import annotations

from collections.abc import Awaitable
from typing import Annotated

import structlog
from fastapi import APIRouter, File, Query, UploadFile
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
from ...services.file_validation import read_image_upload
from ...services.prediction_service import PredictionService
from ..dependencies import AppSettings, CurrentUser, PredictionServiceDep

router = APIRouter(tags=["detection"])
logger = structlog.get_logger(__name__)

V2_SCORE_FLOOR = 0.1

UploadArg = Annotated[UploadFile, File(...)]
ThresholdArg = Annotated[
    float, Query(ge=0.0, le=1.0, description="Client confidence threshold")
]
ExplainArg = Annotated[bool, Query(description="When true, compute Grad-CAM heatmap")]


async def _predict(
    predictions: PredictionService,
    file: UploadFile,
    user: User,
    *,
    max_upload_size_mb: int,
    model_type: str,
    score_floor: float,
    threshold: float,
    explain: bool = False,
) -> PredictionResult:
    """Validate the upload, then run blocking inference off the event loop."""
    contents = await read_image_upload(file, max_size_mb=max_upload_size_mb)
    return await run_in_threadpool(
        predictions.run,
        model_type=model_type,
        user=user,
        contents=contents,
        original_name=file.filename,
        score_floor=score_floor,
        threshold=threshold,
        explain=explain,
    )


async def _as_item(
    prediction: Awaitable[PredictionResult], model_type: str
) -> InferenceItemOk | InferenceItemError:
    """Wrap a prediction in the v2 item envelope; domain errors stay HTTP errors."""
    try:
        return InferenceItemOk(result=await prediction)
    except DomainError:
        raise
    except Exception:
        logger.exception("inference_failed", model_type=model_type)
        return InferenceItemError(
            error=ItemError(code="INFERENCE_FAILED", message="Inference failed")
        )


@router.post("/predict", response_model=PredictionResult)
async def predict(
    file: UploadArg,
    current_user: CurrentUser,
    predictions: PredictionServiceDep,
    settings: AppSettings,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
) -> PredictionResult:
    """Run Faster R-CNN (with Grad-CAM) on an uploaded MRI image."""
    return await _predict(
        predictions,
        file,
        current_user,
        max_upload_size_mb=settings.max_upload_size_mb,
        model_type=ModelType.FASTER_RCNN,
        score_floor=threshold,
        threshold=threshold,
        explain=True,
    )


@router.post("/predict-yolo", response_model=PredictionResult)
async def predict_yolo(
    file: UploadArg,
    current_user: CurrentUser,
    predictions: PredictionServiceDep,
    settings: AppSettings,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
) -> PredictionResult:
    """Run YOLOv8 on an uploaded MRI image."""
    return await _predict(
        predictions,
        file,
        current_user,
        max_upload_size_mb=settings.max_upload_size_mb,
        model_type=ModelType.YOLO,
        score_floor=threshold,
        threshold=threshold,
    )


@router.post("/v2/predict", tags=["detection-v2"])
async def predict_v2(
    file: UploadArg,
    current_user: CurrentUser,
    predictions: PredictionServiceDep,
    settings: AppSettings,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
    explain: ExplainArg = False,
) -> InferenceItemOk | InferenceItemError:
    """Run Faster R-CNN; returns a single item-schema object."""
    prediction = _predict(
        predictions,
        file,
        current_user,
        max_upload_size_mb=settings.max_upload_size_mb,
        model_type=ModelType.FASTER_RCNN,
        score_floor=min(threshold, V2_SCORE_FLOOR),
        threshold=threshold,
        explain=explain,
    )
    return await _as_item(prediction, ModelType.FASTER_RCNN)


@router.post("/v2/predict/yolo", tags=["detection-v2"])
async def predict_yolo_v2(
    file: UploadArg,
    current_user: CurrentUser,
    predictions: PredictionServiceDep,
    settings: AppSettings,
    threshold: ThresholdArg = DEFAULT_SCORE_THRESHOLD,
) -> InferenceItemOk | InferenceItemError:
    """Run YOLOv8; returns a single item-schema object."""
    prediction = _predict(
        predictions,
        file,
        current_user,
        max_upload_size_mb=settings.max_upload_size_mb,
        model_type=ModelType.YOLO,
        score_floor=min(threshold, V2_SCORE_FLOOR),
        threshold=threshold,
    )
    return await _as_item(prediction, ModelType.YOLO)
