# Context — NeuroScan

## Scan
An uploaded MRI image plus its detections, owned by a user. Stored in the table
`images`; the HTTP API keeps `/images` and `image_id` for compatibility. A scan
is shown as `IMG-000001`, its `number`.

## Detection
One predicted region: a bounding box (xyxy), a class label, and a score.

## Finding
A detection at or above the scan's threshold, as listed under "Findings" in the
detector panel and in the PDF report. History, reports, and statistics show
only findings (`Scan.confirmed_detections` in code), even though v2 stores
every detection above the score floor.

## Inference
Running a detection model (Faster R-CNN or YOLOv8) on a scan to produce
detections.

## Model adapter
The per-model piece behind the inference seam: preprocessing, forward pass,
and an optional heatmap. Two adapters exist: `FasterRCNNAdapter` and
`YoloAdapter`.

## Model catalog
The models the server serves, listed by `GET /v2/models` (Faster R-CNN first).
The client's model picker comes from it, and `POST /v2/predict/{model_type}`
accepts only its ids.

## YOLOv8
One model under four names: display name `YOLOv8`, API id `yolov8`, registry
key `yolo`, adapter `YoloAdapter`. Code spells the model as `yolo`; users see
`YOLOv8`.

## Threshold
The user's cutoff on the detection score, at least the score floor. The slider
in the detector panel sets it, and it is stored with the scan.

## Score floor
The lowest score the server keeps (0.1 in v2). The threshold slider starts at
the floor and filters above it.

## Heatmap
The Grad-CAM overlay on a scan, available only for Faster R-CNN. The request
flag is `explain`, the adapter flag is `explainable`; the UI says "heatmap".

## Case
A BraTS subject: a directory holding four MRI modalities (flair, t1, t1ce, t2)
plus an expert segmentation. Read-only access goes through the **case store**
(`CaseStore`); no other code knows the on-disk layout.

## Case viewer
The page that shows a case in 3D with its regions, the expert mask, and the
predicted mask. The navigation labels it "3D cases"; the route and code say
`case-viewer`.

## Region
A tumor sub-region (NCR, ED, ET) with a fixed label id, name, and display
color. The single vocabulary lives in `ml.core.labels`; model decode, case
metrics, and the viewer legend all derive from it. Region volumes travel as
`volumes_cm3` keyed by that code plus `total_cm3`, in cm3 to one voxel (0.001),
for expert and predicted masks alike.

## Predicted mask
The SwinUNETR segmentation of a case: computed once per case, kept in the case
store, and compared with the expert segmentation by region volume (cm3). Code
and UI say `predicted`; the API query value `pred` is the same mask.

## Session
An access + refresh JWT pair bound to the user's token version. Refresh tokens
work once; bumping the token version (password change, "sign out everywhere",
refresh-token reuse, Google claiming the email) revokes every session at once.

## Weights
A model file loaded for serving, named after its registry key:
`faster_rcnn.safetensors`, `yolo.pt`, `swin_unetr.pt`. A checkpoint is a
training snapshot (`checkpoints/`, trainer output `<model>_best.pth`); promoting
a checkpoint produces weights.
