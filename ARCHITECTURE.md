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
  domain/            innermost: entities (plain dataclasses with behavior), value
                     objects (auth, cases, inference, reports), the DomainError
                     hierarchy, clock; imports no framework
  services/          use cases; ports.py declares, as protocols, every store,
                     codec, model, and renderer they need
  api/dependencies.py  composition root: builds every service for a request
  api/errors.py      maps each DomainError kind to an HTTP status
  api/uploads.py     upload intake: size cap, MIME family, decodable image
  api/routers/       HTTP only: parse, call an injected service, present the result
  schemas/           Pydantic HTTP schemas
  repositories/      persistence adapters; orm.py maps the domain entities onto
                     tables imperatively, one Repository per aggregate
  pipeline/          InferenceEngine (decode, OOM fallback, score floor) + adapters
  core/              other adapters: db session, bcrypt, JWT, Google OAuth, rate
                     limiter, file storage, BraTS case store, PDF renderer,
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

`lint-imports` enforces the first five rules (contracts in `pyproject.toml`).

- `ml` imports neither `backend` nor `training`.
- `backend` and `training` never import each other; both import `ml`.
- Inside `backend`, dependencies point inward: `main` > `api` > `services` >
  `domain`.
- `domain` and `services` import no adapter package (`core`, `repositories`,
  `pipeline`), no `schemas` or `config`, and no framework or driver (FastAPI,
  Pydantic, SQLAlchemy, ReportLab, JWT, bcrypt, httpx, nibabel, torch).
- Adapters (`core`, `repositories`, `pipeline`) never import `api` or `schemas`.
- `scripts` imports no project package; it needs only `huggingface_hub` and
  `python-dotenv`.
- Services depend on the protocols in `services/ports.py`; adapters satisfy
  them structurally. Services receive their collaborators in the constructor
  and never read settings or create repositories themselves.
- Routers get services only through the `*Dep` aliases of
  `api/dependencies.py` and turn the returned domain results into schemas.
- Frontend components call no `lib/api/*` request function; they go through a
  hook or `AuthContext`. `npm run lint` checks the hook rules.

mypy checks every package; `domain`, `services`, `ml.core`, and `schemas` must
be fully annotated.

## Design

| Principle or pattern | Where |
|---|---|
| Dependency injection, composition root | `api/dependencies.py` builds services per request from repositories, settings, and infrastructure objects; tests pass fakes to constructors or `app.dependency_overrides` |
| Ports and adapters (DIP, ISP) | `services/ports.py`: one narrow protocol per role: stores (`UserStore`, `RevokedTokenStore`, `ScanHistory`, `ScanCounter`, `ScanWriter`, `FileStore`, `MaskStore`, `CaseSource`), codecs (`PasswordHasher`, `TokenCodec`, `TransactionCodec`), models (`Detector`, `Segmentor`), `IdentityProvider`, `ReportRenderer`; `ImageRepository` serves three of them, each service sees only its own |
| App factory | `backend/main.py` `create_app()` |
| Data mapper, generic repository | `repositories/orm.py` maps the persistence-ignorant entities of `domain/entities.py` onto tables imperatively; `Repository[EntityT]` owns the session, `get` / `add` / `save`, and commit-or-rollback |
| Rich entities | `User` revokes its sessions, replaces its password, links a Google identity; `Image` knows its confirmed detections and its owner, and soft-deletes itself |
| Strategy + template method | `pipeline/inference.py`: `InferenceEngine.run` is the fixed algorithm; each `ModelAdapter` supplies `forward` / `explain` and declares `display_name` and `explainable`. `get_detectors()` is the registry behind `GET /v2/models` and `POST /v2/predict/{model_type}`, so serving a new model takes one adapter and one registry line |
| Parameter object | `PredictionRequest` (model, upload, threshold, floor, explain) for `PredictionService.run`; `PromotionRequest` for `ModelPromotion.promote` |
| Error mapping at the edge | domain errors carry no HTTP knowledge; `api/errors.py` resolves the status along the error's class hierarchy (plus `Retry-After` for rate limits), so a new subclass needs no handler change |
| Presenter | routers turn domain results (`SignedIn`, `TokenPair`, `Prediction`, `ScanStats`, `ModelInfo`) into schemas |
| Builder | `core/pdf_report.py` `PdfReportBuilder` assembles the PDF section by section for `PdfReportRenderer` |
| Value objects | `domain/auth.py` (`TokenClaims`, `TokenPair`, `SignedIn`, `GoogleProfile`, `AuthorizationRequest`), `ModelInfo`, `ScanReport`, `ImageUpload`; `RawDetections` filters itself (`above`) and maps to a result (`to_result`); `Scan` and `Detection` in `ml.core.entities` |
| Encapsulated process state | `SlidingWindowRateLimiter`, `CaseStore` caches, `SegmentationService` lock, each adapter's primary-device model: no module-level mutable globals |
| Single responsibility | auth is split into `AuthService` (local login), `SessionService` (JWT lifecycle), `GoogleAuthService` (OAuth), `UserService` (profile, password); `ReportService` decides what a report says, `PdfReportRenderer` lays it out |
| Strategy (training) | `training/scripts/registry.py` `ModelPromotion` per registry key; `promote_checkpoint`, `promote_yolo`, and `export_safetensors` share one parser and runner; `FasterRCNNTrainer` takes an injectable model factory and any sized batch source |

Services raise `DomainError` subclasses from `domain/errors.py`, never
`HTTPException`; routers contain no error mapping.

## Inference flow

```mermaid
sequenceDiagram
    participant Client
    participant Router as api/routers/predict.py
    participant Service as PredictionService
    participant Engine as InferenceEngine
    participant Adapter as Faster R-CNN / YOLO adapter
    Client->>Router: POST /v2/predict/{model_type}?threshold=
    Router->>Router: ImageUploadDep checks size cap and decodable image
    Router->>Service: run(user, PredictionRequest) in threadpool
    Service->>Engine: Detector for model_type (404 if unknown), run(bytes, floor)
    Engine->>Adapter: forward (GPU, retry, then CPU on OOM)
    Engine->>Engine: keep scores >= floor, Grad-CAM if explainable
    Service->>Service: persist image + detections
    Service-->>Router: Prediction(result, image_id)
    Router-->>Client: {status, result}
```

- `GET /v2/models` lists the served models, Faster R-CNN first; the frontend
  builds its model picker from it.
- v1 (`/predict`, `/predict-yolo`) filters at `threshold` and returns a bare
  `PredictionResult`.
- v2 (`/v2/predict/{model_type}`) keeps detections down to
  `min(threshold, 0.1)` so the client slider can filter; the requested
  threshold is stored with the scan. History, PDF reports, and statistics show
  only detections at or above that stored threshold. `/v2/predict` and
  `/v2/predict/yolo` remain as deprecated aliases.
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
