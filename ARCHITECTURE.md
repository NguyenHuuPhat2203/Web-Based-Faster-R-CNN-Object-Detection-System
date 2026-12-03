# Architecture

Diagrams below are Mermaid and render on GitHub. Larger, print-quality versions
of every view live in `docs/architecture/` (see [Diagram gallery](#diagram-gallery)).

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

Allowed imports between packages; arrows point at the imported package:

```mermaid
flowchart TB
    subgraph backend
        main["backend.main<br/>app factory"]
        api["backend.api + schemas<br/>routers, composition root"]
        services["backend.services<br/>use cases + ports"]
        domain["backend.domain<br/>entities, value objects, errors"]
        subgraph adapters
            core["backend.core"]
            repositories["backend.repositories"]
            pipeline["backend.pipeline"]
        end
    end
    ml["ml kernel"]
    training["training"]

    main --> api
    main --> adapters
    api --> services
    api --> adapters
    services --> domain
    adapters --> domain
    adapters -. "satisfy ports structurally, no import" .-> services
    api --> ml
    services --> ml
    adapters --> ml
    training --> ml
```

## Components

UML component view of the backend. Circles are interfaces: a plain line means
the component provides it, a dashed arrow means it requires it. The three
groups of ports are the 15 protocols in `services/ports.py`; the composition
root (`api/dependencies.py`) plugs one adapter into each.

```mermaid
flowchart LR
    spa["«component»<br/>React SPA"]
    rest(("REST API"))
    subgraph backend["«subsystem» FastAPI backend"]
        api["«component»<br/>API layer<br/>routers, composition root"]
        auth["«component»<br/>Auth and sessions"]
        scans["«component»<br/>Detection and scans"]
        cases["«component»<br/>Case viewer"]
        authports(("auth ports (6)"))
        scanports(("scan ports (6)"))
        caseports(("case ports (3)"))
        adapters["«component»<br/>Adapters<br/>repositories, codecs, InferenceEngine,<br/>CaseStore, ScanFileStorage, PdfReportRenderer"]
    end
    sql(("SQL"))
    files(("File system"))
    oauth(("OAuth 2.0"))
    db[("SQLite")]
    disk[("uploads, BraTS cases,<br/>model weights")]
    google["«external»<br/>Google Identity"]

    spa -. requires .-> rest
    rest --- api
    api -. «use» .-> auth
    api -. «use» .-> scans
    api -. «use» .-> cases
    auth -. requires .-> authports
    scans -. requires .-> scanports
    cases -. requires .-> caseports
    authports --- adapters
    scanports --- adapters
    caseports --- adapters
    adapters -. requires .-> sql
    adapters -. requires .-> files
    adapters -. requires .-> oauth
    sql --- db
    files --- disk
    oauth --- google
```

| Ports group | Protocols | Adapters |
|---|---|---|
| auth (6) | `UserStore`, `RevokedTokenStore`, `TokenCodec`, `PasswordHasher`, `IdentityProvider`, `TransactionCodec` | `UserRepository`, `TokenRepository`, `JwtCodec`, `BcryptPasswordHasher`, `GoogleOAuthClient`, `OAuthTransactionCodec` |
| scan (6) | `Detector`, `ScanWriter`, `ScanHistory`, `ScanCounter`, `FileStore`, `ReportRenderer` | `InferenceEngine` (one per model adapter), `ScanRepository` (the three scan stores), `ScanFileStorage`, `PdfReportRenderer` |
| case (3) | `CaseSource`, `MaskStore`, `Segmentor` | `CaseStore` (both stores), `SwinUNETRSegmentor` |

## Design

| Principle or pattern | Where |
|---|---|
| Dependency injection, composition root | `api/dependencies.py` builds services per request from repositories, settings, and infrastructure objects; tests pass fakes to constructors or `app.dependency_overrides` |
| Ports and adapters (DIP, ISP) | `services/ports.py`: one narrow protocol per role: stores (`UserStore`, `RevokedTokenStore`, `ScanHistory`, `ScanCounter`, `ScanWriter`, `FileStore`, `MaskStore`, `CaseSource`), codecs (`PasswordHasher`, `TokenCodec`, `TransactionCodec`), models (`Detector`, `Segmentor`), `IdentityProvider`, `ReportRenderer`; `ScanRepository` serves three of them, each service sees only its own |
| App factory | `backend/main.py` `create_app()` |
| Data mapper, generic repository | `repositories/orm.py` maps the persistence-ignorant entities of `domain/entities.py` onto tables imperatively; `Repository[EntityT]` owns the session, `get` / `add` / `save`, and commit-or-rollback |
| Rich entities | `User` revokes its sessions, replaces its password, links a Google identity; `Scan` knows its confirmed detections and its owner, and soft-deletes itself |
| Strategy + template method | `pipeline/inference.py`: `InferenceEngine.run` is the fixed algorithm; each `ModelAdapter` supplies `forward` / `explain` and declares `display_name` and `explainable`. `get_detectors()` is the registry behind `GET /v2/models` and `POST /v2/predict/{model_type}`, so serving a new model takes one adapter and one registry line |
| Parameter object | `PredictionRequest` (model, upload, threshold, floor, explain) for `PredictionService.run`; `PromotionRequest` for `ModelPromotion.promote` |
| Error mapping at the edge | domain errors carry no HTTP knowledge; `api/errors.py` resolves the status along the error's class hierarchy (plus `Retry-After` for rate limits), so a new subclass needs no handler change |
| Presenter | routers turn domain results (`SignedIn`, `TokenPair`, `Prediction`, `ScanStats`, `ModelInfo`) into schemas |
| Builder | `core/pdf_report.py` `PdfReportBuilder` assembles the PDF section by section for `PdfReportRenderer` |
| Value objects | `domain/auth.py` (`TokenClaims`, `TokenPair`, `SignedIn`, `GoogleProfile`, `AuthorizationRequest`), `ModelInfo`, `ScanReport`, `ImageUpload`; `RawDetections` filters itself (`above`) and maps to a result (`to_result`); `ScanResult` (an unsaved upload with its detections) in `domain/inference.py`, `Detection` in `ml.core.entities` |
| Encapsulated process state | `SlidingWindowRateLimiter`, `CaseStore` caches, `SegmentationService` lock, each adapter's primary-device model: no module-level mutable globals |
| Single responsibility | auth is split into `AuthService` (local login), `SessionService` (JWT lifecycle), `GoogleAuthService` (OAuth), `UserService` (profile, password); `ReportService` decides what a report says, `PdfReportRenderer` lays it out |
| Strategy (training) | `training/scripts/registry.py` `ModelPromotion` per registry key; `promote_checkpoint` promotes every registry key through one parser and runner, selected by `--model`; `FasterRCNNTrainer` takes an injectable model factory and any sized batch source |

The detection slice shows the pattern: the use case knows only ports, the
adapters implement them, and a new model is one more `ModelAdapter`.

```mermaid
classDiagram
    direction LR
    class PredictionService {
        +models() list~ModelInfo~
        +run(user, request) Prediction
    }
    class Detector {
        <<protocol>>
        +ModelInfo info
        +run(contents, score_floor, explain) InferenceResult
    }
    class InferenceEngine {
        +ModelAdapter adapter
        +ModelInfo info
        +run(contents, score_floor, explain) InferenceResult
    }
    class ModelAdapter {
        <<abstract>>
        +str model_type$
        +str display_name$
        +bool explainable$
        +forward(image, device)* RawDetections
        +explain(image, label) str
    }
    class FasterRCNNAdapter
    class YoloAdapter
    class ScanPersistenceService {
        +save_scan_result(user, result) Scan
    }
    class ScanWriter {
        <<protocol>>
        +add(scan) Scan
    }
    class Repository~EntityT~ {
        +get(id) EntityT
        +add(entity) EntityT
        +save(entity) EntityT
    }
    class ScanRepository

    PredictionService --> "1..*" Detector : detectors
    PredictionService --> ScanPersistenceService : persistence
    ScanPersistenceService --> ScanWriter
    Detector <|.. InferenceEngine
    InferenceEngine *-- ModelAdapter
    ModelAdapter <|-- FasterRCNNAdapter
    ModelAdapter <|-- YoloAdapter
    ScanWriter <|.. ScanRepository
    Repository <|-- ScanRepository
```

Services raise `DomainError` subclasses from `domain/errors.py`, never
`HTTPException`; routers contain no error mapping. `api/errors.py` walks each
error's class hierarchy to the nearest mapped kind:

```mermaid
flowchart LR
    root["DomainError<br/>400 if unmapped"]
    root --> unauthorized["UnauthorizedError<br/>401"]
    unauthorized --> token["TokenError"]
    unauthorized --> oauth["OAuthError"]
    root --> forbidden["ForbiddenError<br/>403"]
    root --> notfound["NotFoundError<br/>404"]
    notfound --> unreadable["UnreadableCaseError"]
    root --> conflict["ConflictError<br/>409"]
    root --> validation["ValidationError<br/>400"]
    validation --> toolarge["PayloadTooLargeError<br/>413"]
    root --> ratelimited["RateLimitedError<br/>429 + Retry-After"]
    root --> unavailable["ServiceUnavailableError<br/>503"]
```

## Data model

```mermaid
erDiagram
    users ||--o{ images : "owns, ON DELETE CASCADE"
    images ||--o{ detections : "has, ON DELETE CASCADE"
    users {
        int id PK
        string email UK "lowercased, max 255"
        string username "max 100"
        string hashed_password "null for Google-only accounts"
        string google_id UK "nullable"
        int token_version "bump revokes every session"
        datetime created_at
    }
    token_blacklist {
        int id PK
        string jti UK "revoked JWT id"
        datetime expires_at "row purged at startup once past"
        datetime created_at
    }
    images {
        int id PK
        int user_id FK
        string original_name
        string stored_name
        string filepath
        string mime_type "from the decoded format"
        datetime uploaded_at
        bool deleted "soft delete"
        int width
        int height
        int file_size
        string content_hash "sha256"
        string model_type
        string model_version
        float threshold "requested threshold"
    }
    detections {
        int id PK
        int image_id FK
        int label
        string label_name
        float score
        float x1
        float y1
        float x2
        float y2
    }
```

- `repositories/orm.py` maps the domain dataclasses onto these tables
  imperatively; the domain never imports SQLAlchemy.
- Times are stored as naive UTC and read back timezone-aware (`UTCDateTime`).
- Composite indexes serve the history query (`user_id, deleted, uploaded_at`)
  and the confirmed-detection filter (`image_id, score`). Migrations live in
  `backend/alembic/versions/`; `alembic check` reports no drift.

An object snapshot of one stored scan: the rows above as domain objects, right
after a detection at threshold 0.5.

```mermaid
classDiagram
    direction LR
    class u1["u1 : User"] {
        id = 1
        email = "smoke@example.com"
        google_id = None
        token_version = 0
    }
    class img1["img1 : Scan"] {
        id = 1
        user_id = 1
        original_name = "00054_145.jpg"
        mime_type = "image/jpeg"
        model_type = "faster-rcnn"
        threshold = 0.5
        deleted = False
    }
    class d1["d1 : Detection"] {
        label_name = "positive"
        score = 0.989
        x1, y1, x2, y2 = 121, 130, 229, 219
    }
    class d2["d2 : Detection"] {
        label_name = "positive"
        score = 0.14
    }
    u1 -- img1 : user_id
    img1 -- d1 : detections[0]
    img1 -- d2 : detections[1]
    note for img1 "confirmed_detections = [d1]<br>d2 is stored only because v2 keeps<br>scores at or above min(threshold, 0.1)"
```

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
  `PredictionOut`.
- v2 (`/v2/predict/{model_type}`) keeps detections down to
  `min(threshold, 0.1)` so the client slider can filter; the requested
  threshold is stored with the scan. History, PDF reports, and statistics show
  only detections at or above that stored threshold. `/v2/predict` and
  `/v2/predict/yolo` remain as deprecated aliases.
- Each adapter loads its model on first use and keeps the primary-device copy
  for the process; an OOM fallback loads a fresh CPU copy that is not kept.

## Sessions and sign-in

Every JWT carries a `jti` and the user's `token_version`. A refresh token moves
through these states (access tokens follow the same `jti` and version checks):

```mermaid
stateDiagram-v2
    [*] --> Active : sign-in or refresh issues a pair
    Active --> Consumed : POST /auth/refresh revokes the jti, issues a new pair
    Active --> Revoked : POST /auth/logout revokes the jti
    Active --> Stale : token_version bumped
    Consumed --> Consumed : reuse is rejected and revoke_all bumps token_version
    Revoked --> Revoked : reuse is rejected and revoke_all bumps token_version
    Active --> Expired : exp passes
    Consumed --> Expired : exp passes
    Revoked --> Expired : exp passes
    Stale --> Expired : exp passes
    Expired --> [*] : revoked-token row purged at startup
```

`token_version` is bumped by a password change, sign out everywhere (`/auth/logout-all`), a verified Google
identity claiming a local account, and any reuse of a consumed or logged-out
refresh token.

Google sign-in uses PKCE and keeps the `state` and verifier in a signed,
HTTP-only cookie, so the backend stays stateless:

```mermaid
sequenceDiagram
    autonumber
    participant SPA as React SPA
    participant API as /auth router
    participant Svc as GoogleAuthService
    participant Google
    SPA->>API: GET /auth/google
    API->>Svc: start()
    Svc->>Svc: random state, PKCE pair, consent URL (S256)
    API-->>SPA: {redirect_url, state} + transaction cookie (state, verifier)
    SPA->>Google: open consent page
    Google-->>API: GET /auth/google/callback?code&state with the cookie
    API->>Svc: finish(code, state, cookie)
    Svc->>Svc: constant-time state check, else 401
    Svc->>Google: exchange code + verifier, read userinfo
    Google-->>Svc: profile with email_verified
    Svc->>Svc: match google_id, else claim the email's account or create one
    Svc->>Svc: SessionService.sign_in
    API-->>SPA: redirect to /oauth-callback#access_token&refresh_token&state
    SPA->>SPA: OAuthCallback stores the tokens
```

An email already linked to another Google identity is a 409.

## Segmentation flow

`POST /v2/case-viewer/cases/{id}/segment` asks `SegmentationService` to run
SwinUNETR once per case (one job at a time), stores the mask in the
`CaseStore`, and returns the predicted region volumes. `GET .../volume?type=pred`
then streams the mask as NIfTI. Both are process-wide singletons provided by the
composition root. Model output channels are nested regions (TC, WT, ET) and are
decoded to BraTS labels by painting WT as ED (2), then TC as NCR (1), then ET
(4).

Region volumes have one JSON shape in v2: `volumes_cm3` keyed by region code
(`NCR`, `ED`, `ET`) plus `total_cm3`, rounded to one voxel (0.001 cm3). The case
list (`GET /v2/case-viewer/cases`) uses it for the expert masks and the
segment response uses it for the model mask, so both sides compare field by
field. `GET /case-viewer/cases` (lowercase keys, total inside) and
`POST /case-viewer/cases/{id}/segment` remain as deprecated routes; the NIfTI
volume and PNG slice routes carry no volumes and have one version under
`/case-viewer`.

```mermaid
sequenceDiagram
    participant UI as CaseViewer (niivue)
    participant Router as case-viewer routers
    participant Seg as SegmentationService
    participant Store as CaseStore
    participant Model as SwinUNETRSegmentor
    UI->>Router: POST /v2/case-viewer/cases/{id}/segment
    Router->>Seg: segment_case(id)
    Seg->>Seg: take the lock: one job at a time
    Seg->>Store: get_mask(id)
    alt first segmentation of this case
        Seg->>Model: segment_volume(case_dir), model loaded on first use
        Model-->>Seg: mask, affine, seconds
        Seg->>Store: put_mask(id, mask, affine, seconds)
    end
    Seg-->>Router: SegmentationResult (volumes_cm3, total_cm3)
    Router-->>UI: 200 volumes_cm3 + total_cm3
    UI->>Router: GET /case-viewer/cases/{id}/volume?type=pred
    Router-->>UI: mask as NIfTI bytes
```

A missing case is a 404; a model that cannot load is a 503.

## Training pipeline

```mermaid
flowchart LR
    download["download_dataset<br/>Ultralytics set into data/raw/v1"]
    verify["verify_dataset<br/>directory hash vs checksum"]
    subsample["subsample_dataset<br/>data/raw/v1-smoke"]
    train["train_faster_rcnn / train_yolo<br/>FasterRCNNTrainer, Ultralytics"]
    evaluate["evaluate<br/>validation loss"]
    promote["promote_checkpoint --model<br/>registry + metadata.json"]
    push["scripts.sync_models push<br/>HF model repo + models.lock.json"]
    download --> verify --> train
    download --> subsample --> train
    train --> evaluate
    train --> promote --> push
```

`run_e2e_smoke` chains download, subsample, and a one-epoch run of both models.

## Artifacts

- Faster R-CNN: `registry/faster_rcnn/<version>/faster_rcnn.safetensors`,
  loaded with strict key matching. `Settings.faster_rcnn_weights` falls back to
  `checkpoints/faster_rcnn.safetensors`, then `checkpoints/faster_rcnn.pth`.
- YOLOv8: `registry/yolo/<version>/yolo.pt`, verified against
  `weights_sha256` in `metadata.json` when present. `Settings.yolo_weights`
  falls back to `checkpoints/yolo.pt`.
- SwinUNETR: `.weights/swin_unetr/swin_unetr.pt` (`Settings.swin_unetr_weights`),
  the MONAI BraTS 2021 fold-0 release renamed after its registry key.
- `metadata.json` uses snake_case keys: `model_key`, `map50`, `map50_95`,
  `weights`, `weights_sha256`, `source_checkpoint`.
- Compose images never contain weights; Compose mounts `./registry`,
  `./checkpoints`, and `./.weights` read-only. The Hugging Face Space image
  (root `Dockerfile`) has no mounts, so its build pulls the weights pinned in
  `models.lock.json`.
- One Hugging Face model repo mirrors every weight file under `registry/`,
  `checkpoints/`, and `.weights/` at the same paths. `models.lock.json` pins
  the Hub commit that matches the code: `python -m scripts.sync_models pull`
  restores it, `push` uploads changes and moves the pin.

## Deployment

```mermaid
flowchart LR
    browser["Browser"]
    subgraph compose["Docker Compose"]
        web["frontend<br/>nginx, host 8001 to :80"]
        api["backend<br/>uvicorn :8000<br/>alembic upgrade head on start"]
        db[("db volume<br/>SQLite")]
        uploads[("uploads volume")]
        weights[("./registry, ./checkpoints, ./.weights<br/>read-only bind mounts")]
    end
    subgraph space["Hugging Face Space"]
        spaceapp["root Dockerfile<br/>nginx + uvicorn on :7860"]
    end
    hub[("HF model repo<br/>pinned by models.lock.json")]

    browser --> web
    browser --> api
    web -. "starts after /healthz passes" .-> api
    api --> db
    api --> uploads
    api --> weights
    browser --> spaceapp
    hub -- "pulled at image build" --> spaceapp
    hub -. "sync_models pull" .-> weights
```

The Space keeps SQLite and uploads on the container disk, so both reset when
it restarts.

## Diagram gallery

Open these in a browser; each is one self-contained HTML file in
`docs/architecture/`.

| File | Type | Shows |
|---|---|---|
| `system-architecture.html` | Architecture | Every runtime part and where weights and data come from |
| `components-overview.html` | UML component | Backend subsystem: API layer, use-case components, adapters, and the interfaces between them |
| `components-auth.html` | UML component | Auth use cases and the six adapters behind their ports |
| `components-scans.html` | UML component | Detection and scan use cases and the adapters behind their ports |
| `components-case-viewer.html` | UML component | Case viewer use cases, `CaseStore`, and SwinUNETR |
| `clean-architecture.html` | Dependency graph | Allowed imports between packages and the `lint-imports` contracts |
| `ports-and-adapters.html` | UML class | The detection use case, its ports, and the adapters behind them |
| `domain-errors.html` | Tree | The `DomainError` hierarchy and the HTTP status of each kind |
| `frontend-layers.html` | Layer stack | Components, hooks, API modules, and the HTTP/session layer |
| `api-routes.html` | Tree | Every HTTP route, grouped by router |
| `data-model.html` | Database schema | Tables, columns, keys, and indexes |
| `objects-scan-session.html` | UML object | One user, a stored scan with a confirmed and an unconfirmed detection, and the session tokens |
| `objects-prediction-wiring.html` | UML object | The objects the composition root builds for one predict request, by lifetime |
| `objects-case-viewer.html` | UML object | Case-viewer singletons and caches after one SwinUNETR segmentation |
| `predict-sequence.html` | Sequence | One detection request from upload to stored scan |
| `inference-flow.html` | Flowchart | `InferenceEngine.run`: OOM fallback, score floor, Grad-CAM |
| `session-lifecycle.html` | State machine | Server-side token states and what revokes them |
| `google-sign-in-sequence.html` | Sequence | Google sign-in with PKCE and the transaction cookie |
| `auth-lifecycle.html` | State machine | Sign-in state in the React app |
| `case-viewer-sequence.html` | Sequence | Case list, volume streaming, and SwinUNETR segmentation |
| `case-viewer-data-flow.html` | Data flow | BraTS files to the 3D viewer |
| `case-viewer-data-layout.html` | Tree | BraTS case folders and the SwinUNETR checkpoint on disk |
| `deploy-topology.html` | Deployment | Docker Compose and the Hugging Face Space |
| `training-pipeline.html` | Process | Dataset to registry to the Hugging Face model repo |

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
| Notebooks | `<model>_<purpose>.ipynb` | `mednext_xs_training.ipynb` |
| Weight files | `<registry key>.<format>`; trainer output `<model>_best.pth` | `faster_rcnn.safetensors`, `yolo.pt`, `faster_rcnn_best.pth` |
| Registry metadata keys | `snake_case`, metrics without symbols | `model_key`, `map50`, `map50_95` |
| Pydantic models | `*Out` for responses, `*Request` for bodies | `ScanOut`, `LoginRequest` |
| FastAPI dependency aliases | `Annotated[..., Depends(...)]` ends in `Dep` | `CurrentUserDep`, `ScanServiceDep` |
| CLI flags | `kebab-case` | `--map50-95`, `--registry-dir` |
| API client modules | named after the route; UI code uses glossary names | `lib/api/images.ts` serves `/images`, the UI says scan |
| Plans and specs | `docs/plans/<date>-<topic>.md`, `docs/specs/<date>-<topic>.md` | `2026-06-01-user-dashboard.md` |
| Domain names | the glossary in `CONTEXT.md` decides | Scan, Finding, Threshold |
| Docs in `docs/` | `kebab-case` | `inference-flow.html` |
| API model type values | `faster-rcnn`, `yolov8` | |
| Registry model keys | `faster_rcnn`, `yolo` | |

Documentation uses plain text: no emoji or icon characters.
