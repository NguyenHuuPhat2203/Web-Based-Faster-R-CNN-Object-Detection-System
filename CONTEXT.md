# Context — Brain Tumor Detector

## Scan
An uploaded MRI image plus its detections, owned by a user.

## Detection
One predicted region: a bounding box (xyxy), a class label, and a confidence score.

## Inference
Running a detection model (Faster R-CNN or YOLO) on a scan to produce detections.

## Model adapter
The per-model piece behind the inference seam: preprocessing, forward pass,
and optional explainability. Two adapters exist: Faster R-CNN and YOLO.

## Model catalog
The models the server serves, listed by `GET /v2/models` (Faster R-CNN first).
The client's model picker comes from it, and `POST /v2/predict/{model_type}`
accepts only its ids.

## Case
A BraTS subject: a directory holding four MRI modalities (flair, t1, t1ce, t2)
plus an expert segmentation. Read-only access goes through the **case store**
(`CaseStore`) — no other code knows the on-disk layout.

## Region
A tumor sub-region (NCR, ED, ET) with a fixed label id, name, and display
color. The single vocabulary lives in ``ml.core.labels``; model decode, case
metrics, and the viewer legend all derive from it.

## Score floor
The minimum confidence score the server returns; the client slider filters above it.

## Confirmed detection
A stored detection at or above the threshold saved with its scan. History,
reports, and statistics show only confirmed detections, even though v2 stores
everything above the score floor.

## Explainability
A Grad-CAM heatmap overlaid on a scan, available only for Faster R-CNN.

## Predicted mask
The SwinUNETR segmentation of a case: computed once per case, kept in the case
store, and compared with the expert segmentation by region volume (cm3).

## Session
An access + refresh JWT pair bound to the user's token version. Refresh tokens
work once; bumping the token version (password change, logout everywhere,
refresh-token reuse, Google claiming the email) revokes every session at once.
