# Architecture

## Layers

```
ml/                  shared kernel: no FastAPI, no training loop
  core/              entities, constants (ModelType), BraTS region labels,
                     post-processing, device selection
  models/            model factories and loaders (Faster R-CNN, YOLOv8, SwinUNETR)
  transforms/        inference transforms (no color augmentation on MRI)
  config/            shared Pydantic training configs
backend/             inference and web shell
  main.py            app factory: create_app() wires middleware, errors, routers
  api/dependencies.py  composition root: builds every service for a request
  api/errors.py      one handler maps every DomainError to its status code
  api/uploads.py     upload intake: size cap, MIME family, decodable image
  api/routers/       HTTP layer only: parse request, call an injected service
  pipeline/          InferenceEngine (decode, OOM fallback, score floor) + adapters
  services/          use cases; no FastAPI types, sessions, or queries; ports.py
                     declares what they need from the outside world
  repositories/      SQLAlchemy queries, one Repository subclass per ORM model
  models/            ORM models
  schemas/           Pydantic HTTP schemas
  core/              infrastructure: db session, exceptions, passwords, JWT,
                     Google OAuth, rate limiter, file storage, BraTS case store,
                     logging; only database.py reads settings, the rest is
                     configured by api/dependencies.py
training/            training shell: paths, data, FasterRCNNTrainer, scripts,
                     notebooks, tests
registry/            promoted weights (gitignored) + metadata.json (committed)
scripts/             repo-level tools; sync_models.py syncs weights with Hugging Face
frontend/src/        React app
  components/        presentation only: no network calls
  lib/use*.ts        hooks own state and server calls (detector, history, ...)
  context/           AuthContext: session, sign-in, profile and password changes
  lib/api/           one module per backend domain over http.ts (errors, JSON)
  lib/session.ts     token storage, refresh, authFetch
```

## Import rules

- `backend` imports `ml`; `training` imports `ml`.
- `backend` never imports `training`; `training` never imports `backend`.
- `ml` imports neither.
- `scripts` imports no project package; it needs only `huggingface_hub` and
  `python-dotenv`.
- Routers call services; services call ports and `pipeline`; only
  repositories build queries.
- Services depend on the protocols in `services/ports.py`, never on a
  repository, the disk, Google, or a model class. Repositories and `core`
  classes satisfy those protocols structurally.
- Routers get services only through the `*Dep` aliases of
  `api/dependencies.py`. Services receive their collaborators in the
  constructor and never read settings or create repositories themselves.
- Frontend components call no `lib/api/*` request function; they go through a
  hook or `AuthContext`.

## Design

| Principle or pattern | Where |
|---|---|
| Dependency injection, composition root | `api/dependencies.py` builds services per request from repositories, settings, and infrastructure objects; tests pass fakes to constructors or `app.dependency_overrides` |
| Ports and adapters (DIP, ISP) | `services/ports.py`: one narrow protocol per role (`UserStore`, `RevokedTokenStore`, `ScanHistory`, `ScanCounter`, `ScanWriter`, `FileStore`, `IdentityProvider`, `MaskStore`, `Segmentor`); `ImageRepository` serves three of them, each service sees only its own |
| App factory | `backend/main.py` `create_app()` |
| Repository (generic base) | `repositories/base.py` `Repository[ModelT]` owns the session, `get`, and commit-or-rollback; `UserRepository`, `ImageRepository`, `TokenRepository` |
| Strategy + template method | `pipeline/inference.py`: `InferenceEngine.run` is the fixed algorithm, each `ModelAdapter` (Faster R-CNN, YOLO) supplies `forward` / `explain`; `get_model_adapters` is the process-wide registry |
| Parameter object | `PredictionRequest` (model, upload, threshold, floor, explain) for `PredictionService.run`; `PromotionRequest` for `ModelPromotion.promote` |
| Polymorphic error mapping | each `DomainError` subclass declares `status_code` (and `headers`, e.g. `Retry-After`); adding an error needs no handler change |
| Builder | `services/report_service.py` `PdfReportBuilder` assembles the PDF section by section |
| Value objects | `TokenClaims`, `GoogleProfile`, `ImageUpload`; `RawDetections` filters itself (`above`) and maps to a result (`to_result`); `Scan` and `Detection` in `ml.core.entities` |
| Encapsulated process state | `SlidingWindowRateLimiter`, `CaseStore` caches, `SegmentationService` lock, each adapter's primary-device model: no module-level mutable globals |
| Single responsibility | auth is split into `AuthService` (local login), `SessionService` (JWT lifecycle), `GoogleAuthService` (OAuth), `UserService` (profile, password) |
| Strategy (training) | `training/scripts/registry.py` `ModelPromotion` per registry key; `promote_checkpoint`, `promote_yolo`, and `export_safetensors` share one parser and runner; `FasterRCNNTrainer` takes an injectable model factory |

Services raise `DomainError` subclasses from `core/exceptions.py`, never
`HTTPException`; routers contain no error mapping.

## Inference flow

```mermaid
sequenceDiagram
    participant Client
    participant Router as api/routers/predict.py
    participant Service as PredictionService
    participant Engine as InferenceEngine
    participant Adapter as Faster R-CNN / YOLO adapter
    Client->>Router: POST /v2/predict?threshold=
    Router->>Router: ImageUploadDep checks size cap and decodable image
    Router->>Service: run(user, PredictionRequest) in threadpool
    Service->>Engine: run(bytes, score_floor)
    Engine->>Adapter: forward (GPU, retry, then CPU on OOM)
    Engine->>Engine: keep scores >= floor, optional Grad-CAM
    Service->>Service: persist image + detections
    Service-->>Client: {status, result}
```

- v1 (`/predict`, `/predict-yolo`) filters at `threshold` and returns a bare
  `PredictionResult`.
- v2 (`/v2/predict`, `/v2/predict/yolo`) keeps detections down to
  `min(threshold, 0.1)` so the client slider can filter; the requested
  threshold is stored with the scan. History, PDF reports, and statistics show
  only detections at or above that stored threshold.
- Each adapter loads its model on first use and keeps the primary-device copy
  for the process; an OOM fallback loads a fresh CPU copy that is not kept.

## Segmentation flow

`POST /case-viewer/cases/{id}/segment` asks `SegmentationService` to run
SwinUNETR once per case (one job at a time), stores the mask in the
`CaseStore`, and returns NCR/ED/ET volumes. `GET .../volume?type=pred` then
streams the mask as NIfTI. Both are process-wide singletons provided by the
composition root. Model output channels are nested regions (TC, WT, ET) and are
decoded to BraTS labels by painting WT as ED (2), then TC as NCR (1), then ET
(4).

## Artifacts

- Faster R-CNN: `registry/faster_rcnn/<version>/model.safetensors`, loaded with
  strict key matching.
- YOLOv8: `registry/yolo/<version>/yolov8_tumor.pt`, verified against
  `weights_sha256` in `metadata.json` when present.
- Compose images never contain weights; Compose mounts `./registry`,
  `./checkpoints`, and `./.weights` read-only. The Hugging Face Space image
  (root `Dockerfile`) has no mounts, so its build pulls the weights pinned in
  `models.lock.json`.
- One Hugging Face model repo mirrors every weight file under `registry/`,
  `checkpoints/`, and `.weights/` at the same paths. `models.lock.json` pins
  the Hub commit that matches the code: `python -m scripts.sync_models pull`
  restores it, `push` uploads changes and moves the pin.

## Naming conventions

| Scope | Convention | Example |
|---|---|---|
| Python packages, modules | `snake_case` | `ml/models/swin_unetr.py` |
| Python functions, variables | `snake_case`, verbs for functions | `read_image_upload` |
| Python classes | `PascalCase` | `FasterRCNNAdapter` |
| Python constants | `UPPER_SNAKE_CASE` | `FASTER_RCNN_CLASS_NAMES` |
| Private helpers | leading `_` | `_segmentor` |
| Model names in identifiers | spelled out: `faster_rcnn`, `yolo`, `swin_unetr` | not `frcnn` |
| Settings / env vars | `snake_case` field = `UPPER_SNAKE_CASE` env | `faster_rcnn_registry_version` / `FASTER_RCNN_REGISTRY_VERSION` |
| Python tests | `test_<module>.py`, `test_<behavior>` | `test_swin_unetr.py` |
| React components | `PascalCase.tsx` | `CaseViewer.tsx` |
| TS modules, functions, variables | `camelCase` | `lib/drawScan.ts`, `downloadReport` |
| TS types | `PascalCase` | `PredictionResult` |
| TS tests | `<module>.test.ts` next to the module | `session.test.ts` |
| Notebooks | `<model>_<purpose>.ipynb` | `yolov8_training.ipynb` |
| Docs in `docs/` | `kebab-case` | `inference-flow.html` |
| API model type values | `faster-rcnn`, `yolov8` | |
| Registry model keys | `faster_rcnn`, `yolo` | |

Documentation uses plain text: no emoji or icon characters.
