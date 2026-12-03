"""Pydantic schemas for prediction endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class PredictionOut(BaseModel):
    """Object-detection inference response (v1 bare payload)."""

    boxes: list[list[float]]
    labels: list[int]
    scores: list[float]
    label_names: list[str]
    heatmap: str | None = None
    model_type: str | None = None
    model_version: str | None = None
    image_id: int | None = None

    model_config = {"from_attributes": True}


class PredictionErrorOut(BaseModel):
    """Error payload for a single inference item."""

    code: str
    message: str


class PredictionItemOut(BaseModel):
    """Successful v2 inference item."""

    status: Literal["ok"] = "ok"
    result: PredictionOut


class PredictionItemErrorOut(BaseModel):
    """Failed v2 inference item."""

    status: Literal["error"] = "error"
    error: PredictionErrorOut


class ModelSummaryOut(BaseModel):
    """One served detection model."""

    model_type: str
    model_version: str
    display_name: str
    explainable: bool

    model_config = {"from_attributes": True}


class ModelCatalogOut(BaseModel):
    """Served detection models, default first."""

    models: list[ModelSummaryOut]
