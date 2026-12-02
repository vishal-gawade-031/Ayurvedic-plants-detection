# PROJECT_REPORT_INFO.md — AYURLEAF Project Facts for MCA Final-Year Report

> **Note on Verification:** Every fact below was directly inspected from the source code, configuration files, SQLite database (`database/ayurleaf.db`), model checkpoints (`models/`), metrics files (`reports/`), and live/unit test runs in this repository. Items not present in the codebase are explicitly marked `NOT FOUND`.

---

## 1. PROJECT OVERVIEW

- **Project Title (from `README.md`):** AYURLEAF – AI-Based Medicinal Ayurvedic Plant Identification and Information System
- **One-Paragraph Description:**
  AYURLEAF is a full-stack web and CLI application built with Python, Flask, PyTorch, and SQLite that identifies medicinal plant species from leaf images and displays verified Ayurvedic botanical monographs from a local relational database. A pretrained deep learning backbone (`EfficientNetB0` in the active `models/best_model.pt` checkpoint, benchmarked alongside `MobileNetV3`, `MobileNetV2`, and `ResNet50`) classifies 49 plant classes, combined with a perceptual dataset-reference image matcher (`DatasetImageMatcher`) and a 4-tier confidence gating module (`src/confidence.py`). Once an identification meets the minimum 40% confidence threshold, the backend queries `database/ayurleaf.db` (rather than using an LLM/generative text) to return botanical names, local/Sanskrit names, traditional uses, preparation methods, precautions, and classical pharmacopoeia references, while also providing plant catalog browsing, side-by-side plant comparison, educational guides, user favorites/history, and an admin management console.
- **Problem It Solves:**
  Traditional visual identification of Ayurvedic medicinal plants requires specialized botanical expertise, and misidentification can cause ineffective remedies or safety/toxicity risks. At the same time, generative AI responses can hallucinate medical claims. AYURLEAF separates visual plant classification (PyTorch CNN + confidence gating) from medicinal facts (curated SQLite database records cross-referenced with classical texts) and suppresses plant details when confidence is below 40%.
- **Target Users:**
  1. Students, researchers, and botany enthusiasts learning to identify medicinal flora.
  2. Herbal practitioners and Ayurveda learners checking traditional uses, preparations, and precautions.
  3. System administrators / domain curators managing plant monographs, dataset specimen views, user accounts, identification logs, feedback, and platform settings.
- **Real-World Use Case:**
  A user uploads or drags-and-drops a leaf photograph (PNG, JPG, JPEG, or WEBP) in `/identify` (or runs `predict.py` on the command line), receives the predicted species, confidence tier, top-3 class probabilities, and verified Ayurvedic monograph card, can bookmark plants to Favorites, review past scans in History, compare two species side by side in `/compare`, and submit accuracy feedback for admin review.

---

## 2. USERS AND ROLES

Roles defined in the `users` table (`database/seed_plants.py`) and enforced in `api/app.py`:

1. **Guest / Unauthenticated Visitor**
   - Browse the home page (`/`), plant catalog (`/plants`), plant detail monographs (`/plant/<id_or_slug>`), plant comparison matrix (`/compare`), and educational guide (`/learn`, `/education`).
   - Run plant identification on `/identify` and `POST /api/predict` (logged in `identification_history` with `user_id = NULL`, governed by `allow_guest_scans` setting in `system_settings`, though note `/api/predict` does not currently block guest requests when `allow_guest_scans` is toggled).
   - Submit prediction feedback via `POST /api/feedback`.
   - Register a new account (`/register` / `POST /api/auth/register`) or sign in (`/login` / `POST /api/auth/login`).

2. **Registered User (`role = 'user'`)**
   - Pre-seeded demo account: `username = 'botanist'`, `email = 'user@ayurleaf.com'`, `full_name = 'Dr. Shruthi Sharma'`, password `user123`. (Note: `README.md` mentions `username = 'user'`, while `database/seed_plants.py` actually seeds `username = 'botanist'` with email `user@ayurleaf.com`.)
   - All Guest capabilities, plus:
   - Personal Dashboard (`/dashboard`) showing database count, user's recent scans, and saved favorites.
   - Save/remove favorite plants (`/favorites`, `POST/DELETE /api/favorites/<plant_id>`).
   - View personal scan history (`/history`, `GET /api/history`).
   - Edit profile (`full_name`, `email`) and change password (`/profile`, `POST /api/auth/profile`, `POST /api/auth/change-password`).
   - Blocked from `/admin/*` pages and `/api/admin/*` routes (`@admin_required` returns HTTP 403 for API calls or redirects HTML requests to `/login`).

3. **Administrator (`role = 'admin'`)**
   - Pre-seeded demo account: `username = 'admin'`, `email = 'admin@ayurleaf.com'`, `full_name = 'System Administrator'`, password `admin123`.
   - All Registered User capabilities, plus full access to the Admin Center (`/admin` / `/admin/dashboard`):
   - **Plant CRUD (`/admin/plants`, `/api/admin/plants`):** Create new plant species (enforcing at least 4 specimen photos), edit existing plant records and photos, or delete plants.
   - **Dataset & Specimen Image Viewer (`/admin/images`, `/admin/dataset`):** Inspect specimen photos across all documented plant records and AI classes.
   - **User Account Management (`/admin/users`, `/api/admin/users`):** View all users, toggle account status between `active` and `blocked`, and delete non-self user accounts.
   - **Identification Log Monitoring (`/admin/identifications`, `/api/admin/identifications`):** Filter and audit all identification scans (both logged-in users and anonymous visitors) with confidence and latency.
   - **Feedback Review (`/admin/feedback`, `/api/admin/feedback`):** View user feedback and update status (`pending`, `reviewed`, `resolved`).
   - **Deep Analytics (`/admin/analytics`, `/api/admin/analytics`):** View aggregate counts, top identified species, confidence distribution, and helpful/unhelpful feedback ratio.
   - **System Settings (`/admin/settings`, `/api/admin/settings`):** Update `app_name`, `confidence_threshold`, `max_upload_size_mb`, `maintenance_mode`, and `allow_guest_scans` stored in `system_settings`.

---

## 3. FEATURES AND MODULES

1. **AI Plant Identification Studio (`/identify`, `api/templates/identify.html`, `api/static/app.js`):**
   Allows users to upload leaf images via drag-and-drop, file browser, clipboard paste (`Ctrl+V`), or one-click quick test specimen chips. Sends images to `POST /api/predict` with an adjustable confidence threshold slider (default 40%, range 30%–95%) and displays predicted species, confidence gauge, top-3 candidate probabilities, dataset match badge, inference latency, and the curated Ayurvedic monograph.
2. **Image Quality & Preprocessing Module (`src/preprocessing.py`):**
   Validates file existence/bytes/image decoding, applies EXIF orientation correction (`ImageOps.exif_transpose`), rejects images smaller than `50x50` pixels (`MIN_IMAGE_DIM = 50`), composites RGBA transparent PNGs onto a white RGB background, and prepares `224x224` ImageNet-normalized tensors in `src/predictor.py`.
3. **Deep Learning Inference & Dataset Matching Engine (`src/predictor.py`, `src/dataset_matcher.py`):**
   Loads the PyTorch model checkpoint once as a singleton (`get_predictor()`) on CPU and performs warm-up inference at startup. Computes softmax probabilities across 49 classes and runs `DatasetImageMatcher` (32x32 RGB MAE similarity across 196 PNG reference images in `Plant_leafs_Dataset`, threshold `>= 0.85`).
4. **4-Tier Confidence Gating Module (`src/confidence.py`):**
   Evaluates confidence percentages into 4 strict ranges: `80%–100%` (*Identified plant*), `50%–<80%` (*Predicted plant (lower confidence)*), `40%–<50%` (*Looks like `<Plant>`, but confidence is low.*), and `<40%` (*Please provide a clear image as input.* — suppresses plant name and Ayurvedic details to avoid misleading predictions).
5. **Curated Botanical Catalog, Details & Comparison (`/plants`, `/plant/<id_or_slug>`, `/compare`):**
   Displays documented plant species with live search (common, scientific, local/Sanskrit name), category filter, A–Z/Z–A sorting, 4-image interactive gallery per plant (`/plant-image/<id_or_slug>/<img_idx>`), and side-by-side trait comparison of any two species.
6. **Ayurvedic Educational Guide (`/learn`, `/education`):**
   Static curated reference module explaining plant secondary metabolites, Ayurvedic energetics (*Rasa, Virya, Vipaka, Prabhava*), medicinal plant parts, preparation forms, and safety precautions.
7. **User Authentication, Dashboard, Favorites & History (`/login`, `/register`, `/dashboard`, `/favorites`, `/history`, `/profile`):**
   Provides registration, session login/logout, password hashing via Werkzeug, personal scan history tracking, favorite plant bookmarking, profile updates, and password changes.
8. **Admin Management Console (`/admin/*`):**
   Provides an administrative sidebar layout (`admin_base.html`) for executive telemetry, plant CRUD with mandatory 4-photo validation, dataset specimen inspection, user blocking/deletion, scan log filtering, feedback resolution, and system settings.
9. **CLI Identification & Training Pipeline (`predict.py`, `training/*.py`):**
   Provides `predict.py` for terminal image classification and `training/` scripts for two-phase transfer learning across 4 CNN backbones (`MobileNetV2`, `MobileNetV3`, `EfficientNetB0`, `ResNet50`), evaluation (`evaluate_models.py`), and benchmarking (`compare_models.py`).
10. **Chatbot Module:** `NOT FOUND` (no chatbot exists in this codebase).

---

## 4. TECH STACK

### Exact Versions Installed in Project Virtual Environment (`.venv`, Python `3.12.10`)
- **Programming Language:** Python `3.12.10`
- **Web Framework (Backend):** `Flask 3.1.3`, `Werkzeug 3.1.9`, `Jinja2 3.1.6`, `flask-cors 6.0.5`, `itsdangerous 2.2.0`, `click 8.5.0`, `blinker 1.9.0`
- **Frontend:** HTML5, CSS3 (`api/static/style.css`), Vanilla JavaScript (`api/static/app.js` and inline template scripts), Google Fonts (`Outfit`, `Plus Jakarta Sans` via CDN in `base.html`/`admin_base.html`)
- **Database:** SQLite 3 (`sqlite3` built into Python 3.12.10, database file `database/ayurleaf.db`). Optional MySQL config stub exists in `src/config.py` (`USE_MYSQL = False`), though `mysql-connector-python` is NOT installed in `.venv` or listed in `requirements.txt`.
- **ML / Deep Learning Framework (Actually Used in Code):** PyTorch `torch 2.14.1+cpu`, `torchvision 0.29.1+cpu`
- **Image Processing & Scientific Libraries:** `pillow 12.3.0`, `numpy 2.5.4`, `scikit-learn 1.9.1`, `scipy 1.18.1`, `pandas 3.0.6`, `matplotlib 3.11.2`, `seaborn 0.13.2`, `joblib 1.6.0`, `requests 2.34.2`
- **APIs / Third-Party Services:** None used at runtime (`NOT FOUND` for external cloud APIs, OAuth, SMS/OTP, or LLM APIs; Google Fonts stylesheet is linked in HTML `<head>`).

### Declared in `requirements.txt` (Note Discrepancy)
`requirements.txt` specifies minimum versions:
- `tensorflow>=2.16.0`
- `keras>=3.0.0` (installed: `keras 3.15.1`, `tensorflow` itself is NOT installed in `.venv`)
- `numpy>=1.26.0`
- `pillow>=10.0.0`
- `flask>=3.0.0`
- `flask-cors>=4.0.0`
- `scikit-learn>=1.4.0`
- `matplotlib>=3.8.0`
- `seaborn>=0.13.0`
> **Important Codebase Fact:** Although `requirements.txt` lists `tensorflow>=2.16.0` and `keras>=3.0.0`, the actual training (`training/common_train.py`) and inference (`src/predictor.py`) code is written entirely in **PyTorch** (`torch` and `torchvision`), which are installed in `.venv` (`torch 2.14.1+cpu`, `torchvision 0.29.1+cpu`) but omitted from `requirements.txt`.

---

## 5. PROJECT STRUCTURE

```text
med2Shru/
├── api/
│   ├── app.py                        # Main Flask server, web routes, REST APIs, auth decorators, image serving
│   ├── static/
│   │   ├── app.js                    # Frontend JS for /identify upload, drag/drop/paste, prediction UI, feedback
│   │   ├── style.css                 # Application & admin stylesheet (96 KB)
│   │   └── images/
│   │       ├── plants/               # Uploaded & static plant specimen images
│   │       └── test/                 # Test image assets
│   └── templates/
│       ├── base.html                 # Shared user-facing layout, navbar, footer, toast container
│       ├── admin_base.html           # Admin sidebar layout & topbar
│       ├── index.html                # Landing page (/)
│       ├── identify.html             # AI Plant Identification Studio (/identify)
│       ├── plants.html               # Plant catalog with search/filter/sort (/plants)
│       ├── plant_details.html        # Plant monograph & 4-image gallery (/plant/<id_or_slug>)
│       ├── compare.html              # Side-by-side plant comparison (/compare)
│       ├── learn.html                # Ayurvedic educational guide (/learn, /education)
│       ├── login.html                # Login page (/login)
│       ├── register.html             # Registration page (/register)
│       ├── dashboard.html            # Authenticated user dashboard (/dashboard)
│       ├── favorites.html            # User saved favorites (/favorites)
│       ├── history.html              # User scan history (/history)
│       ├── profile.html              # User profile & password management (/profile)
│       ├── admin_dashboard.html      # Admin executive dashboard (/admin, /admin/dashboard)
│       ├── admin_plants.html         # Admin plant CRUD & 4-photo modal (/admin/plants)
│       ├── admin_images.html         # Admin dataset/specimen image viewer (/admin/images, /admin/dataset)
│       ├── admin_users.html          # Admin user management (/admin/users)
│       ├── admin_identifications.html# Admin scan audit logs (/admin/identifications)
│       ├── admin_feedback.html       # Admin feedback moderation (/admin/feedback)
│       ├── admin_analytics.html      # Admin deep analytics (/admin/analytics)
│       └── admin_settings.html       # Admin platform settings (/admin/settings)
├── database/
│   ├── ayurleaf.db                   # Active SQLite 3 database (167,936 bytes)
│   ├── db.py                         # DB connection helper, init_db(), CRUD & analytics queries
│   ├── schema.sql                    # DDL for legacy ayurvedic_plants table
│   ├── seed_data.sql                 # Seed SQL for 49 ayurvedic_plants rows
│   └── seed_plants.py                # Creates modern tables (users, plants, favorites, etc.) & seeds initial data
├── models/
│   ├── best_model.pt                 # Active deployed checkpoint (EfficientNetB0, 49 classes, 16.22 MB)
│   ├── efficientnetb0.pt             # EfficientNetB0 checkpoint (49 classes)
│   ├── mobilenetv3.pt                # MobileNetV3-Small checkpoint (49 classes)
│   ├── mobilenetv2.pt                # MobileNetV2 checkpoint (24 classes)
│   ├── resnet50.pt                   # ResNet50 checkpoint (24 classes)
│   ├── class_names.json              # Index-to-class mapping for 49 classes (0..48)
│   └── model_metadata.json           # Active model metadata (EfficientNetB0, 49 classes)
├── Plant_leafs_Dataset/
│   └── Plant_leafs_Dataset/          # 49 plant class directories × 4 images each = 196 images
│       └── NewPlantsDataset/         # (Nested/sibling folder in Plant_leafs_Dataset)
├── reports/
│   ├── model_comparison.csv          # Benchmark CSV (24-class run)
│   ├── evaluation_report.txt         # Text evaluation summary (24-class run)
│   ├── metrics_efficientnetb0.json   # 49-class EfficientNetB0 metrics & confusion matrix
│   ├── metrics_mobilenetv3.json      # 49-class MobileNetV3 metrics & confusion matrix
│   ├── metrics_mobilenetv2.json      # 24-class MobileNetV2 metrics & confusion matrix
│   ├── metrics_resnet50.json         # 24-class ResNet50 metrics & confusion matrix
│   ├── training_curves_*.png         # Loss & accuracy plots for all 4 architectures
│   ├── confusion_matrix.png          # Confusion matrix plot
│   ├── screenshot_*.png / browser_*.png # Saved browser UI screenshots
│   └── report_images/                # Numbered report figures mapped to reference PDF structure
├── src/
│   ├── config.py                     # Paths, IMG_SIZE (224x224), NUM_CLASSES (49), thresholds, CLASSES list
│   ├── preprocessing.py              # Image validation, EXIF transpose, RGBA-to-RGB white compositing
│   ├── dataset_loader.py             # Deterministic 2/1/1 train/val/test file splitter
│   ├── dataset_matcher.py            # 32x32 RGB MAE reference image matcher across 196 PNGs
│   ├── confidence.py                 # 4-tier confidence gating and message formatter
│   └── predictor.py                  # AyurLeafPredictor singleton inference & DB enrichment
├── training/
│   ├── common_train.py               # Augmentation, DataLoaders, model factory, two-phase training loop
│   ├── train_efficientnet.py         # Trains EfficientNetB0 (60 + 40 epochs)
│   ├── train_mobilenetv3.py          # Trains MobileNetV3 (25 + 15 epochs)
│   ├── train_mobilenetv2.py          # Trains MobileNetV2 (25 + 15 epochs)
│   ├── train_resnet.py               # Trains ResNet50 (25 + 15 epochs)
│   ├── evaluate_models.py            # Runs sklearn classification_report on a saved checkpoint
│   └── compare_models.py             # Scores all 4 models, generates CSV, report, and confusion matrix
├── tests/
│   ├── test_prediction.py            # Unit tests for DB lookup, RGBA conversion, image quality
│   ├── test_confidence.py            # Unit + Flask integration tests for 4-tier confidence gating
│   └── test_admin_plant_photos.py    # Unit/API tests for admin-only plant creation & 4-photo rule
├── predict.py                        # Standalone CLI identification script
├── check_dataset.py                  # Dataset verification utility
├── inspect_dataset.py                # Dataset inspection utility
├── test_complete_system.py           # End-to-end Flask test_client system verification
├── test_live_system.py               # Live HTTP verification script against http://127.0.0.1:5000
├── plants.db                         # Empty 0-byte placeholder file in root (not used; active DB is database/ayurleaf.db)
├── requirements.txt                  # Python dependencies list
├── PROJECT_REPORT_INFO.md            # This compiled report reference document
└── README.md                         # Project documentation
```

---

## 6. DATABASE

Active database file: `database/ayurleaf.db` (SQLite 3). *(Note: `plants.db` in root is 0 bytes and unused.)*

### Tables Inspected Directly in `database/ayurleaf.db`

1. **`ayurvedic_plants` (49 rows)** — Legacy curated monograph table queried first by `get_plant_info()`
   - `id`: `INTEGER` (Primary Key, `AUTOINCREMENT`)
   - `plant_name`: `VARCHAR(100)` (`NOT NULL`, `UNIQUE`)
   - `botanical_name`: `VARCHAR(150)` (`NOT NULL`)
   - `common_names`: `TEXT` (`NOT NULL`)
   - `family`: `VARCHAR(100)` (`NOT NULL`)
   - `description`: `TEXT` (`NOT NULL`)
   - `traditionally_documented_uses`: `TEXT` (`NOT NULL`)
   - `plant_parts`: `VARCHAR(150)` (`NOT NULL`)
   - `traditional_preparation`: `TEXT` (`NOT NULL`)
   - `precautions`: `TEXT` (`NOT NULL`)
   - `reference_sources`: `TEXT` (`NOT NULL`)
   - `created_at`: `TIMESTAMP` (`DEFAULT CURRENT_TIMESTAMP`)

2. **`users` (4 rows)** — Application accounts
   - `id`: `INTEGER` (Primary Key, `AUTOINCREMENT`)
   - `username`: `VARCHAR(80)` (`NOT NULL`, `UNIQUE`)
   - `email`: `VARCHAR(120)` (`NOT NULL`, `UNIQUE`)
   - `full_name`: `VARCHAR(150)` (`NOT NULL`)
   - `password_hash`: `VARCHAR(255)` (`NOT NULL`)
   - `role`: `VARCHAR(20)` (`DEFAULT 'user'`) — values `'user'` or `'admin'`
   - `status`: `VARCHAR(20)` (`DEFAULT 'active'`) — values `'active'` or `'blocked'`
   - `created_at`: `TIMESTAMP` (`DEFAULT CURRENT_TIMESTAMP`)
   - `updated_at`: `TIMESTAMP` (`DEFAULT CURRENT_TIMESTAMP`)

3. **`plants` (31 rows)** — Modern catalog table for web pages, gallery, comparison, and CRUD
   - `id`: `INTEGER` (Primary Key, `AUTOINCREMENT`)
   - `slug`: `VARCHAR(100)` (`NOT NULL`, `UNIQUE`)
   - `common_name`: `VARCHAR(120)` (`NOT NULL`)
   - `scientific_name`: `VARCHAR(150)` (`NOT NULL`)
   - `local_name`: `VARCHAR(150)` (`NOT NULL`)
   - `category`: `VARCHAR(50)` (`NOT NULL`) — e.g., `Herbs`, `Trees`, `Shrubs`, `Climbers`, `Spices`
   - `description`: `TEXT` (`NOT NULL`)
   - `traditional_uses`: `TEXT` (`NOT NULL`)
   - `medicinal_parts`: `VARCHAR(200)` (`NOT NULL`)
   - `traditional_preparation`: `TEXT`
   - `precautions`: `TEXT`
   - `reference_sources`: `TEXT`
   - `image_url`, `image_url_2`, `image_url_3`, `image_url_4`: `TEXT`
   - `ai_class_name`: `VARCHAR(100)` (Maps catalog record to AI vision class name)
   - `created_at`, `updated_at`: `TIMESTAMP` (`DEFAULT CURRENT_TIMESTAMP`)

4. **`favorites` (3 rows)** — User-to-Plant many-to-many bookmarks
   - `id`: `INTEGER` (Primary Key, `AUTOINCREMENT`)
   - `user_id`: `INTEGER` (`NOT NULL`, Foreign Key -> `users(id)` `ON DELETE CASCADE`)
   - `plant_id`: `INTEGER` (`NOT NULL`, Foreign Key -> `plants(id)` `ON DELETE CASCADE`)
   - `created_at`: `TIMESTAMP` (`DEFAULT CURRENT_TIMESTAMP`)
   - Constraint: `UNIQUE(user_id, plant_id)`

5. **`identification_history` (151 rows)** — Log of all AI scans
   - `id`: `INTEGER` (Primary Key, `AUTOINCREMENT`)
   - `user_id`: `INTEGER` (Foreign Key -> `users(id)` `ON DELETE SET NULL`, nullable for guests)
   - `plant_id`: `INTEGER` (Foreign Key -> `plants(id)` `ON DELETE SET NULL`, nullable)
   - `predicted_class`: `VARCHAR(100)` (`NOT NULL`)
   - `image_path`: `TEXT`
   - `confidence`: `REAL` (`NOT NULL`)
   - `confidence_percent`: `REAL` (`NOT NULL`)
   - `is_accepted`: `BOOLEAN` (`DEFAULT 1`)
   - `inference_time_ms`: `REAL`
   - `created_at`: `TIMESTAMP` (`DEFAULT CURRENT_TIMESTAMP`)

6. **`feedback` (14 rows)** — User prediction ratings & comments
   - `id`: `INTEGER` (Primary Key, `AUTOINCREMENT`)
   - `user_id`: `INTEGER` (Foreign Key -> `users(id)` `ON DELETE SET NULL`)
   - `history_id`: `INTEGER` (References scan record; no formal FK constraint in DDL)
   - `plant_id`: `INTEGER` (Foreign Key -> `plants(id)` `ON DELETE SET NULL`)
   - `is_helpful`: `BOOLEAN` (`NOT NULL`)
   - `reason`: `TEXT`
   - `comment`: `TEXT`
   - `status`: `VARCHAR(20)` (`DEFAULT 'pending'`) — `pending`, `reviewed`, `resolved`
   - `created_at`: `TIMESTAMP` (`DEFAULT CURRENT_TIMESTAMP`)

7. **`system_settings` (5 rows)** — Key-value application settings
   - `key`: `VARCHAR(80)` (Primary Key)
   - `value`: `TEXT` (`NOT NULL`)
   - `description`: `TEXT`
   - `updated_at`: `TIMESTAMP` (`DEFAULT CURRENT_TIMESTAMP`)

### Relationships Summary
- `users (1) ──< (M) favorites >── (1) plants` (M:N join table)
- `users (1) ──< (M) identification_history` (1:M, optional for guest scans)
- `plants (1) ──< (M) identification_history` (1:M)
- `users (1) ──< (M) feedback` (1:M)
- `plants (1) ──< (M) feedback` (1:M)

---

## 7. ROUTES / API ENDPOINTS / PAGES

### HTML Web Pages (`api/app.py`)
| Route | Method | Access | Purpose / Input / Output |
| :--- | :--- | :--- | :--- |
| `/` | `GET` | Public | Home page (`index.html`): renders 6 featured plants, categories, and system stats. |
| `/identify` | `GET` | Public | Interactive Identification Studio (`identify.html`): upload dropzone, threshold slider, quick test chips, plant library. |
| `/plants` | `GET` | Public | Catalog (`plants.html`): query params `category`, `search`, `sort` (`asc`/`desc`); shows matching plant cards + favorite state. |
| `/plant/<id_or_slug>` | `GET` | Public | Plant Monograph (`plant_details.html`): 4-image gallery, botanical info, related plants; redirects to `/plants` if not found. |
| `/compare` | `GET` | Public | Side-by-side comparison (`compare.html`): query params `p1`, `p2` (plant IDs). |
| `/learn`, `/education` | `GET` | Public | Educational Guide (`learn.html`): static Ayurvedic botany guide. |
| `/login` | `GET` | Public | Login form (`login.html`); redirects authenticated users to `/dashboard` or `/admin/dashboard`. |
| `/register` | `GET` | Public | Registration form (`register.html`). |
| `/logout` | `GET` | Public | Clears Flask `session`, flashes info message, redirects to `/login`. |
| `/dashboard` | `GET` | `@login_required` | User dashboard (`dashboard.html`): favorites, last 6 scans, catalog count. |
| `/favorites`, `/my-favorites` | `GET` | `@login_required` | Saved favorite plants (`favorites.html`). |
| `/history` | `GET` | `@login_required` | User scan history up to 100 rows (`history.html`). |
| `/profile` | `GET` | `@login_required` | User account info, profile edit, and password change (`profile.html`). |
| `/admin`, `/admin/dashboard` | `GET` | `@admin_required` | Admin executive dashboard (`admin_dashboard.html`). |
| `/admin/plants` | `GET` | `@admin_required` | Admin plant CRUD table and modal (`admin_plants.html`). |
| `/admin/images`, `/admin/dataset` | `GET` | Admin check | Dataset & specimen image verification view (`admin_images.html`). |
| `/admin/users` | `GET` | `@admin_required` | User account management (`admin_users.html`). |
| `/admin/identifications` | `GET` | `@admin_required` | Scan audit logs (`admin_identifications.html`); query params `plant`, `user`. |
| `/admin/feedback` | `GET` | `@admin_required` | Feedback review table (`admin_feedback.html`). |
| `/admin/analytics` | `GET` | `@admin_required` | Deep analytics page (`admin_analytics.html`). |
| `/admin/settings` | `GET` | `@admin_required` | Platform settings form (`admin_settings.html`). |

### REST API & Image Endpoints (`api/app.py`)
| Endpoint | Method | Access | Input -> Output |
| :--- | :--- | :--- | :--- |
| `/api/auth/register` | `POST` | Public | JSON/form (`full_name`, `email`, `username`, `password`, `confirm_password`) -> `201` user + sets session (`400`/`409` on error). |
| `/api/auth/login` | `POST` | Public | JSON/form (`identifier`, `password`) -> `200` user + `redirect_url` (`400`/`401`/`403` on error). |
| `/api/auth/logout` | `POST` | Public | Clears session -> `200` JSON. |
| `/api/auth/me` | `GET` | Public | Returns `{authenticated: bool, user: ...}` -> `200` JSON. |
| `/api/auth/profile` | `POST` | `@login_required` | JSON/form (`full_name`, `email`) -> updates user profile -> `200` JSON. |
| `/api/auth/change-password` | `POST` | `@login_required` | JSON/form (`old_password`, `new_password`, `confirm_password`) -> updates password hash -> `200` JSON. |
| `/api/plants` | `GET` | Public | Query `category`, `search`, `sort` -> `200` `{success, count, plants}`. |
| `/api/plants/<id_or_slug>` | `GET` | Public | Path param -> `200` single plant JSON (`404` if missing). |
| `/api/categories` | `GET` | Public | Returns distinct plant categories -> `200` JSON. |
| `/api/favorites` | `GET` | `@login_required` | Returns user's saved favorites -> `200` JSON. |
| `/api/favorites/<int:plant_id>` | `POST` | `@login_required` | Toggles favorite state -> `200` `{action: "added"|"removed", is_favorite}`. |
| `/api/favorites/<int:plant_id>` | `DELETE` | `@login_required` | Removes favorite -> `200` JSON. |
| `/api/history` | `GET` | `@login_required` | Query `limit` (default 50) -> `200` user scan history JSON. |
| `/api/feedback` | `POST` | Public | JSON/form (`history_id`, `plant_id`, `is_helpful`, `reason`, `comment`) -> `200` `{feedback_id}`. |
| `/api/admin/users` | `GET` | `@admin_required` | Returns all user accounts -> `200` JSON. |
| `/api/admin/users/<int:user_id>/status` | `PUT` | `@admin_required` | JSON/form (`status`) -> activates/blocks user (blocks self-change) -> `200` JSON. |
| `/api/admin/users/<int:user_id>` | `DELETE` | `@admin_required` | Deletes user (blocks self-delete) -> `200` JSON. |
| `/api/admin/plants` | `POST` | `@admin_required` | Multipart/JSON plant fields + >=4 photos (`photo_1..4`/`photos`) -> `201` JSON (`400` if <4 photos). |
| `/api/admin/plants/<int:plant_id>` | `PUT`, `POST` | `@admin_required` | Updates plant metadata and optional photos -> `200` JSON. |
| `/api/admin/plants/<int:plant_id>` | `DELETE` | `@admin_required` | Deletes plant -> `200` JSON. |
| `/api/admin/identifications` | `GET` | `@admin_required` | Query `plant`, `user`, `limit` -> `200` identification logs JSON. |
| `/api/admin/feedback` | `GET` | `@admin_required` | Returns all feedback rows -> `200` JSON. |
| `/api/admin/feedback/<int:feedback_id>` | `PUT` | `@admin_required` | JSON/form (`status`) -> updates feedback status -> `200` JSON. |
| `/api/admin/analytics` | `GET` | `@admin_required` | Returns aggregate stats, top plants, confidence tiers, feedback counts -> `200` JSON. |
| `/api/admin/settings` | `GET`, `POST` | `@admin_required` | Reads or updates `system_settings` keys -> `200` JSON. |
| `/api/classes` | `GET` | Public | Returns all 49 AI class names -> `200` JSON. |
| `/api/plant/<plant_name>` | `GET` | Public | Queries `get_plant_info(plant_name)` -> `200` JSON. |
| `/api/predict` | `POST` | Public | Multipart `image` + optional `threshold` -> runs quality check, model inference, dataset match, confidence gating, DB lookup, history insert -> `200` JSON (`400`/`500` on error). |
| `/api/dataset-images` | `GET` | Public | Returns dict mapping each of 49 classes to its PNG filenames -> `200` JSON. |
| `/plant-image/<id_or_slug>/<int:img_idx>` | `GET` | Public | Serves plant image from DB URL, static `/static/images/plants/`, dataset folder, or Neem fallback. |
| `/sample-image/<class_name>/<int:img_num>` | `GET` | Public | Serves image by index from `Plant_leafs_Dataset/Plant_leafs_Dataset/<class_name>/`. |
| `/sample-image-file/<class_name>/<filename>` | `GET` | Public | Serves exact image file from dataset class folder. |

---

## 8. WORKFLOW / DATA FLOW

### User Flow (Plant Identification & Research)
1. **Authentication (Optional for Scan, Required for Dashboard/Favorites/History):**
   User registers at `/register` (`POST /api/auth/register`) or logs in at `/login` (`POST /api/auth/login`). Credentials are verified against `users.password_hash` via Werkzeug; a signed Flask cookie session stores `user_id`, `username`, and `role`.
2. **Image Submission (`/identify`):**
   User selects/drops/pastes a leaf photo or clicks a quick specimen chip. `api/static/app.js` displays a preview and sends `FormData` (`image`, `threshold`) via `fetch('/api/predict', {method: 'POST'})`.
3. **Validation & Preprocessing (`src/preprocessing.py`):**
   `check_image_quality()` decodes bytes with PIL, applies EXIF transpose, verifies dimensions `>= 50x50`, and `convert_to_rgb()` composites RGBA transparency onto white `(255, 255, 255)`.
4. **Inference & Dataset Matching (`src/predictor.py`, `src/dataset_matcher.py`):**
   Image is resized to `224x224`, converted to tensor, and normalized with ImageNet mean/std. `EfficientNetB0` runs in `torch.no_grad()` on CPU and produces 49 softmax probabilities. `DatasetImageMatcher` compares a `32x32` RGB signature against 196 reference PNGs; if similarity `>= 85%`, it records the dataset match and takes `max(model_conf, dataset_conf)`.
5. **Confidence Gating (`src/confidence.py`):**
   `evaluate_confidence()` assigns Range 1 (`>=80%`), Range 2 (`50%–<80%`), Range 3 (`40%–<50%`), or Range 4 (`<40%`). Below 40%, `plant` and `ayurvedic_info` are set to `None` in `predict()`.
6. **Database Enrichment & Logging (`database/db.py`):**
   `get_plant_info()` queries `ayurvedic_plants` and `plants` in `ayurleaf.db`. `log_identification()` inserts a record into `identification_history` (with `user_id` if signed in, or `NULL` if guest).
7. **Frontend Rendering & Follow-up:**
   `app.js` renders the confidence bar, top-3 predictions, and curated monograph card, plus Helpful/Unhelpful feedback buttons (`POST /api/feedback`) and links to `/plant/<slug>`, `/compare`, or Favorites (`POST /api/favorites/<id>`).

### Admin Flow
1. Admin logs in via `/login` (`admin@ayurleaf.com` / `admin123`) and is redirected to `/admin/dashboard`.
2. `@admin_required` verifies `session["user_id"]` and `session["role"] == "admin"` on every admin page and `/api/admin/*` call.
3. Admin reviews KPIs on `/admin/dashboard`, adds/edits/deletes plants on `/admin/plants` (upload modal validates >=4 photos before saving files to `api/static/images/plants/` and inserting into `plants`), inspects specimen images on `/admin/images`, blocks/activates/deletes users on `/admin/users`, filters scan logs on `/admin/identifications`, resolves feedback on `/admin/feedback`, and updates thresholds/settings on `/admin/settings`.

### Authentication & Security Methods Used
- **Password Hashing:** `werkzeug.security.generate_password_hash` and `check_password_hash` (PBKDF2/scrypt via Werkzeug).
- **Session Management:** Server-signed Flask `session` cookies (`app.secret_key`).
- **Role-Based Access Control (RBAC):** `@login_required` and `@admin_required` decorators, plus account `status == 'blocked'` check during login.
- **SQL Injection Protection:** Parameterized SQLite `?` placeholders in `database/db.py`.
- **OTP / JWT / OAuth / Email Verification:** `NOT FOUND` (none implemented).

---

## 9. ML / DATA DETAILS

### Dataset
- **Dataset Name & Location:** `Plant_leafs_Dataset` (`Plant_leafs_Dataset/Plant_leafs_Dataset/`)
- **Classes & Size:** `49` medicinal plant classes, `4` original images per class = `196` total images (`README.md` also documents that 25 classes came from `NewPlantsDataset`, expanded from an earlier 24-class / 96-image setup).
- **Train / Validation / Test Split (`src/dataset_loader.py`):**
  Deterministic split **strictly before augmentation**:
  - Training: `2` images/class = `98` images (50%)
  - Validation: `1` image/class = `49` images (25%)
  - Test: `1` image/class = `49` images (25%)

### Preprocessing & Augmentation (`training/common_train.py`, `src/predictor.py`)
- **Input Size:** `224 × 224` RGB (`RGBA` composited onto white `(255,255,255)`).
- **Normalization:** ImageNet `mean=[0.485, 0.456, 0.406]`, `std=[0.229, 0.224, 0.225]`.
- **Training Augmentation (On-the-fly with `epoch_multiplier=20` -> 1,960 augmented samples/epoch):**
  `RandomResizedCrop(224, scale=(0.5, 1.0), ratio=(0.8, 1.2))`, `RandomHorizontalFlip(p=0.5)`, `RandomVerticalFlip(p=0.3)`, `RandomRotation(30°)`, `RandomPerspective(distortion_scale=0.2, p=0.3)`, `ColorJitter(0.3, 0.3, 0.3, hue=0.08)`, `RandomGrayscale(p=0.05)`, `GaussianBlur(kernel_size=3, sigma=(0.1, 1.5))`, `RandomErasing(p=0.2, scale=(0.02, 0.15))`.
- **Validation/Test Transform:** `Resize(255)` -> `CenterCrop(224)` -> `ToTensor` -> `Normalize` (zero augmentation).

### Model Architecture & Hyperparameters (`training/common_train.py` & saved `.pt` checkpoints)
- **Backbones Benchmarked (PyTorch `torchvision.models`, ImageNet pretrained):** `MobileNetV2`, `MobileNetV3` (`mobilenet_v3_small`), `EfficientNetB0`, `ResNet50`.
- **Active Deployed Model (`models/best_model.pt` & `models/model_metadata.json`):** `EfficientNetB0` (49 classes, `16.22 MB`).
  - *Note:* The saved `.pt` checkpoints on disk use a 2-layer 128-unit classification head (`Dropout(0.2) -> Linear(in, 128) -> Activation -> Dropout(0.2) -> Linear(128, num_classes)`), while `training/common_train.py` currently defines an updated 3-layer `512 -> 256 -> num_classes` head with `BatchNorm1d`. `src/predictor.py` was updated to automatically match the saved checkpoint head shape when loading.
- **Training Hyperparameters (`training/common_train.py`):**
  - Batch Size: `8` | Random Seed: `42` | Loss: `CrossEntropyLoss(label_smoothing=0.1)`
  - Optimizer: `AdamW` (`weight_decay=1e-4`), Gradient clipping `max_norm=1.0`
  - Scheduler: `CosineAnnealingLR` (Phase 1 `lr=1e-3 -> 1e-5` with frozen backbone; Phase 2 `lr=5e-5 -> 1e-6` unfreezing last 5 feature blocks or ResNet `layer3+layer4`)
  - Early Stopping Patience: `15` epochs
  - Epochs Configured: `EfficientNetB0`: `60 + 40` (`100` max); `MobileNetV2`, `MobileNetV3`, `ResNet50`: `25 + 15` (`40` max). *(Exact early-stop epoch count per run is `NOT FOUND` in JSON logs; `training_curves_efficientnetb0.png` shows 40 epochs plotted.)*

### Real Recorded Metrics (`reports/metrics_*.json` and `reports/model_comparison.csv`)

#### A. Latest 49-Class / 196-Image Retrained Metrics (`metrics_efficientnetb0.json`, `metrics_mobilenetv3.json`)
| Model | Classes | Train Acc | Val Acc | Test Acc | Macro Precision | Macro Recall | Macro F1 | Params | Size (MB) | CPU Latency | Train Time | Overfitting Detected |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **EfficientNetB0** *(Active `best_model.pt`)* | 49 | 100.00% | 28.57% | 28.57% | 0.1997 | 0.2857 | 0.2224 | 4,177,837 | 16.22 | 43.11 ms | 255.6 s | Yes |
| **MobileNetV3** | 49 | 92.86% | 20.41% | 26.53% | 0.1752 | 0.2653 | 0.2020 | 1,007,185 | 3.97 | 16.31 ms | 67.7 s | Yes |

#### B. Earlier 24-Class / 96-Image Benchmark (`reports/model_comparison.csv`, `reports/evaluation_report.txt`)
| Model | Classes | Train Acc | Val Acc | Test Acc | Macro Precision | Macro Recall | Macro F1 | Params | Size (MB) | CPU Latency | Train Time | Overfitting Detected |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **MobileNetV2** | 24 | 100.00% | 37.50% | 45.83% | 0.3333 | 0.4583 | 0.3750 | 2,390,936 | 9.35 | 32.96 ms | 110.2 s | Yes |
| **MobileNetV3** | 24 | 97.92% | 37.50% | 41.67% | 0.3646 | 0.4167 | 0.3778 | 1,003,960 | 3.96 | 23.48 ms | 35.8 s | Yes |
| **EfficientNetB0** | 24 | 100.00% | 33.33% | 33.33% | 0.2396 | 0.3333 | 0.2667 | 4,174,612 | 16.21 | 34.51 ms | 100.8 s | Yes |
| **ResNet50** | 24 | 100.00% | 20.83% | 45.83% | 0.3333 | 0.4583 | 0.3750 | 23,773,400 | 90.99 | 105.66 ms | 332.2 s | Yes |

- **Numeric Loss Values:** Per-epoch numeric loss numbers are `NOT FOUND` in JSON/CSV logs (training/validation loss curves are saved visually in `reports/training_curves_*.png`, showing `EfficientNetB0` training CrossEntropy loss dropping from ~3.9 to ~0.3 and validation loss ~3.85 to ~3.1 over 40 epochs).

---

## 10. HOW TO RUN

### Exact Setup & Run Commands (Windows PowerShell)
1. **Using included `.venv` (Recommended):**
   ```powershell
   .\.venv\Scripts\python.exe api/app.py
   ```
2. **Fresh environment setup (if `.venv` does not exist):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip.exe install torch torchvision --index-url https://download.pytorch.org/whl/cpu
   .\.venv\Scripts\pip.exe install -r requirements.txt
   .\.venv\Scripts\python.exe api/app.py
   ```
3. **Optional custom port:**
   ```powershell
   $env:PORT="5050"; .\.venv\Scripts\python.exe api/app.py
   ```
4. **Access URL & Port:** `http://127.0.0.1:5000` (Default host `127.0.0.1`, port `5000`).
5. **CLI Prediction Command:**
   ```powershell
   .\.venv\Scripts\python.exe predict.py "Plant_leafs_Dataset\Plant_leafs_Dataset\Neem\Kadunimb_1.png"
   ```

### Minimum Hardware and Software Requirements
- **Hardware:** Dual-core / Intel Core i5 (or equivalent x64 CPU), 4–8 GB RAM (8 GB recommended for PyTorch + Flask + browser), ~2 GB free disk space for `.venv`, dataset, and `.pt` model checkpoints. GPU is optional (CPU execution is default).
- **Software:** Windows 10/11 (or Linux/macOS), Python 3.10–3.12 (`3.12.10` used in `.venv`), modern web browser (Chrome, Edge, Firefox), SQLite 3 (bundled with Python).

### Pages / Screens to Screenshot (with Steps & Inputs) & Report Mapping
Existing/updated report images are organized in `reports/report_images/` aligned with the reference PDF's Chapter 5 figure numbering:

1. **Homepage (`Fig_5_1_1_Homepage.png`):** Open `http://127.0.0.1:5000/`.
2. **Registration Page (`NOT YET CAPTURED` — capture manually):** Open `http://127.0.0.1:5000/register`, optionally enter Full Name, Email, Username, Password, Confirm Password (min 6 chars).
3. **Login Page (`NOT YET CAPTURED` — capture manually):** Open `http://127.0.0.1:5000/login` (demo chips fill `user@ayurleaf.com`/`user123` or `admin@ayurleaf.com`/`admin123`).
4. **AI Identify Studio — Initial UI (`Fig_5_1_4_Identify_UI_Empty.png`):** Open `http://127.0.0.1:5000/identify`. *(Note: saved image is from earlier UI; recapture at `/identify` for current navbar.)*
5. **Upload Image / Preview (`Fig_5_1_5_Upload_Image_Preview.png`):** On `/identify`, upload or click a specimen image so the preview and prediction panel appear.
6. **Result Page 1 — Neem (`Fig_5_1_6_Result_Page_1_Neem.png`):** On `/identify`, click the **Neem** quick chip (or upload `Plant_leafs_Dataset/Plant_leafs_Dataset/Neem/Kadunimb_1.png`).
7. **Result Page 2 — Tulsi (`Fig_5_1_7_Result_Page_2_Tulsi.png`):** On `/identify`, click the **Tulsi** quick chip (or upload `Plant_leafs_Dataset/Plant_leafs_Dataset/Tulshi/tulashi_1.png`).
8. **Model Loss & Accuracy Charts (`Fig_5_1_8_Model_Loss_Accuracy_EfficientNetB0.png`, `Fig_5_1_8b_Model_Loss_Accuracy_MobileNetV3.png`, `Fig_5_1_8c_Confusion_Matrix.png`):** Generated in `reports/` from training/evaluation.
9. **Plants Catalog (`Fig_5_1_9_Plants_Catalog.png`):** Open `http://127.0.0.1:5000/plants`.
10. **Plant Monograph Details (`Fig_5_1_10_Plant_Details_Neem.png`):** Open `http://127.0.0.1:5000/plant/neem`.
11. **Compare Plants (`Fig_5_1_11_Compare_Plants.png`):** Open `http://127.0.0.1:5000/compare`.
12. **Educational Guide (`Fig_5_1_12_Education_Guide.png`):** Open `http://127.0.0.1:5000/learn`.
13. **User Dashboard (`Fig_5_1_13_User_Dashboard.png`):** Sign in with `user@ayurleaf.com` / `user123` -> redirects to `/dashboard`.
14. **User Scan History (`Fig_5_1_14_Scan_History.png`):** Navigate to `http://127.0.0.1:5000/history` while logged in.
15. **Admin Dashboard (`Fig_5_2_1_Admin_Dashboard.png`):** Sign in with `admin@ayurleaf.com` / `admin123` -> redirects to `/admin/dashboard`.
16. **Admin Plant Management (`Fig_5_2_2_Admin_Plant_Management.png`):** Navigate to `http://127.0.0.1:5000/admin/plants`.
17. **Admin Dataset & Images (`Fig_5_2_3_Admin_Dataset_Images.png`):** Navigate to `http://127.0.0.1:5000/admin/images`.
18. **Admin Identification Logs (`Fig_5_2_4_Admin_Identification_Logs.png`):** Navigate to `http://127.0.0.1:5000/admin/identifications`.
19. *(Optional extra admin/user pages not yet in `report_images/`: `/favorites`, `/profile`, `/admin/users`, `/admin/feedback`, `/admin/analytics`, `/admin/settings`.)*

---

## 11. TESTING

### Existing Test Files & Observed Results (Run in This Session)
1. **`tests/test_prediction.py` (5 tests):** Covers `get_plant_info` (valid & unknown), RGBA-to-RGB conversion, rejecting `<50x50` images, and validating `Kadunimb_1.png`.
2. **`tests/test_confidence.py` (11 tests):** Covers all 4 confidence tiers and exact boundaries (100, 80, 79.99, 50, 49.99, 40, 39.99, 25), probability-to-percentage conversion, dynamic plant names, suppression of details `<40%`, NaN/Inf/None handling, live `AyurLeafPredictor` checks, and `POST /api/predict` Flask tests.
3. **`tests/test_admin_plant_photos.py` (4 tests):** Verifies unauthenticated and standard-user requests to `POST /api/admin/plants` return `403`, `<4` photos returns `400`, and `4` photos creates a plant with 4 servable images (`201`).
   - *Observed run (`python -m unittest discover -s tests -v`):* **19/20 passed**, 1 failed (`test_live_genuine_plant_moderate_confidence`: rotated/blurred `Kadunimb_1.png` matched via `DatasetImageMatcher` at `84.91%`, which exceeded the test's `<80.0%` assertion).
4. **`test_complete_system.py` (8 tests):** Verifies seeded DB plants, `/plant-image/*`, `/api/classes`, `/api/dataset-images`, `/api/plant/Neem`, `/sample-image/Neem/0`, `/api/predict`, auth register/login/logout, and role-based access control.
   - *Observed run (`python test_complete_system.py`):* **7/8 passed**, 1 failed (`test_02_image_serving_endpoints`: `GET /plant-image/moringa/2` returned `404` because `moringa` is not among the 31 plants seeded in `ayurleaf.db`).
5. **`test_live_system.py`:** Tests live server `GET /api/classes`, `GET /api/dataset-images`, and `POST /api/predict` across 6 PNG leaf samples (`Neem`, `Tulshi`, `AloeVera`, `Amla`, `Ashwagandh`, `Turmeric`).
   - *Observed run (`python test_live_system.py` against `http://127.0.0.1:5000`):* **All 6/6 samples identified** with `100.00%` confidence (`100.0%` dataset match) and `48.93–118.03 ms` inference latency.

### Suggested Test Cases (12 Cases — Pass/Fail Left Blank for User Verification)
| ID | Scenario | Input | Expected Result |
| :--- | :--- | :--- | :--- |
| TC01 | User registration with valid unique details | `POST /api/auth/register` with valid full name, unique email/username, password >= 6 chars & matching confirm | Account created (`201`), password hashed in `users`, redirected to `/dashboard`. |
| TC02 | Duplicate email or username registration | `POST /api/auth/register` with existing `user@ayurleaf.com` | Rejected with HTTP `409` and duplicate error message. |
| TC03 | User login with valid credentials | `POST /api/auth/login` with `user@ayurleaf.com` / `user123` | HTTP `200`, session created, redirected to `/dashboard`. |
| TC04 | Login with invalid password or blocked account | `POST /api/auth/login` with wrong password or `status='blocked'` | HTTP `401` (invalid credentials) or `403` (account deactivated). |
| TC05 | Valid dataset leaf identification (High confidence) | Upload `Kadunimb_1.png` on `/identify` (`POST /api/predict`) | HTTP `200`, `plant="Neem"`, `range_id=1`, `is_accepted=true`, Ayurvedic monograph displayed, saved in `identification_history`. |
| TC06 | Missing or corrupted image upload | `POST /api/predict` with no `image` field or text bytes | HTTP `400` with clean error message; server does not crash. |
| TC07 | Undersized image rejection | Upload `30x30` RGB image to `POST /api/predict` | HTTP `400` rejecting image smaller than `50x50` pixels. |
| TC08 | Low-confidence gating (<40%) | Upload non-plant/uniform image yielding `<40%` confidence | `is_accepted=false`, `plant=null`, `ayurvedic_info=null`, message `"Please provide a clear image as input."`. |
| TC09 | Catalog search, category filter & comparison | Visit `/plants?category=Trees&search=Neem` and `/compare?p1=1&p2=2` | Filtered Neem card shown; side-by-side comparison matrix renders traits for both selected plants. |
| TC10 | Toggle favorite plant (Authenticated User) | Logged-in user clicks favorite (`POST /api/favorites/<id>`) | Plant added/removed in `favorites` table and reflected on `/favorites`. |
| TC11 | Role-based access control on Admin routes | Logged-in standard user visits `/admin/dashboard` or calls `POST /api/admin/plants` | Access denied (redirect to `/login` for HTML, HTTP `403` for API). |
| TC12 | Admin plant creation with <4 vs >=4 photos | Admin submits `/api/admin/plants` with 3 photos, then with 4 photos | 3 photos rejected with HTTP `400`; 4 photos accepted with HTTP `201` and saved to `plants`. |

---

## 12. LIMITATIONS AND FUTURE ENHANCEMENTS

### Limitations Visible in Code & Data
1. **Tiny Training Dataset Size:** Only 4 original images per class (196 total across 49 classes -> 2 train, 1 val, 1 test per class). All 4 models show overfitting (`train_accuracy` 92.86%–100% vs `test_accuracy` 26.53%–45.83% on held-out single images).
2. **Dataset Size vs. Unseen Field Photos:** `DatasetImageMatcher` boosts confidence to 100% on exact/near-exact dataset samples (`>=85%` 32x32 MAE similarity), which does not represent generalization to cluttered wild/field backgrounds.
3. **Catalog Count Mismatch:** Code comments, `README.md`, and `api/app.py` (`total_species_count: 50`) mention 50 plants, while `database/seed_plants.py` seeds 31 plants in `plants` (and `test_complete_system.py` fails on `/plant-image/moringa/2` because `moringa` is not seeded).
4. **Dependency File vs. Runtime Mismatch:** `requirements.txt` lists `tensorflow` and `keras`, whereas the codebase actually runs on `torch` and `torchvision` (which are installed in `.venv` but missing from `requirements.txt`).
5. **Architecture Mismatch Between `common_train.py` and Saved `.pt` Checkpoints:** `common_train.py` was updated to a `512 -> 256` head while saved `.pt` weights use the 128-unit head (handled via `_adapt_head_to_checkpoint` in `src/predictor.py`).
6. **Hardcoded / Unused Settings & Weak Protections:** `system_settings` values (e.g., `confidence_threshold`, `max_upload_size_mb`, `maintenance_mode`, `allow_guest_scans`) are editable in `/admin/settings`, but `api/app.py` does not enforce `maintenance_mode` or `allow_guest_scans` in request handlers, nor does it use Flask-WTF CSRF tokens on forms.
7. **No Automated Model Retraining from Admin UI:** Adding a new plant via `/admin/plants` updates the SQLite catalog, not the 49-class PyTorch classifier weights.

### Realistic Future Enhancements
1. Expand the dataset to 50–100+ field-captured images per species across varied lighting, angles, and backgrounds, and retrain the `512 -> 256` head models.
2. Seed the remaining plants (e.g., Moringa and the full 50-plant catalog) so `plants` matches the 49 AI classes and 50 documented species.
3. Update `requirements.txt` to list exact `torch` and `torchvision` versions actually used by the app.
4. Enforce `maintenance_mode`, `allow_guest_scans`, `max_upload_size_mb`, and dynamic `confidence_threshold` from `system_settings` inside `api/app.py` middleware, and add CSRF protection.
5. Add leaf segmentation / background removal before inference and Grad-CAM visual heatmaps on `/identify` results.
6. Implement password reset / email verification (not currently present) and optional SQLite-to-PostgreSQL/MySQL migration scripts.

---

## 13. DIAGRAM FACTS

- **Context Diagram (Level 0 DFD):**
  - *External Entities:* `Visitor / Registered User`, `Administrator`
  - *Main Process:* `AYURLEAF Medicinal Plant Identification & Information System`
  - *Data Stores:* `SQLite Database (database/ayurleaf.db)`, `PyTorch Model Weights (models/best_model.pt)`, `Reference Leaf Dataset (Plant_leafs_Dataset)`
  - *Data Flows:* User sends leaf image, search/filter queries, login/register credentials, favorite/feedback actions -> System returns predicted plant, confidence score, Ayurvedic monograph, catalog/comparison views -> Admin sends plant CRUD + 4 photos, user status updates, feedback status, system settings -> System returns analytics, identification logs, user/plant reports.
- **System Architecture Diagram:**
  - *Presentation Layer:* Jinja2 HTML5 Templates (`api/templates/*.html`), `style.css`, Vanilla JS (`app.js`)
  - *Application / API Layer:* Flask Server (`api/app.py`) with session RBAC (`@login_required`, `@admin_required`), web routes, REST APIs (`/api/predict`, `/api/plants`, `/api/auth/*`, `/api/admin/*`), and image server (`/plant-image/*`)
  - *AI & Vision Pipeline Layer (`src/`):* `preprocessing.py` (quality & RGBA->RGB) -> `predictor.py` (`EfficientNetB0` 49-class classifier) + `dataset_matcher.py` (196-image signature matcher) -> `confidence.py` (4-tier gating)
  - *Data & Storage Layer:* `database/db.py` -> SQLite `ayurleaf.db` (7 tables) + file storage (`models/*.pt`, `Plant_leafs_Dataset/`, `api/static/images/plants/`)
- **Use Case Diagram:**
  - *Guest Actor:* Browse Home/Catalog/Details/Compare/Learn, Identify Leaf Image, Submit Feedback, Register, Login.
  - *User Actor (inherits Guest):* View Personal Dashboard, Manage Favorites, View Scan History, Edit Profile & Change Password, Logout.
  - *Admin Actor (inherits User):* View Admin Dashboard & Analytics, Create/Edit/Delete Plants (with >=4 photos), Inspect Dataset Images, Block/Activate/Delete Users, Monitor Identification Logs, Review/Resolve Feedback, Update System Settings.
- **Activity Diagram (Main Leaf Identification Flow):**
  1. Start -> Open `/identify` -> Select/Drop/Paste leaf image (or click quick specimen) -> Send `POST /api/predict`.
  2. Decode & validate image quality (`>=50x50` px). If invalid -> return HTTP 400 error message -> End.
  3. Convert RGBA to white-background RGB -> Resize `224x224` -> Normalize -> Run `EfficientNetB0` inference -> Compute softmax probabilities.
  4. Run `DatasetImageMatcher` against 196 PNG signatures -> Update candidate & confidence if similarity `>=85%`.
  5. Evaluate confidence tier:
     - If `<40%` -> Suppress plant name & monograph -> Return `"Please provide a clear image as input."`
     - If `>=40%` -> Query `ayurvedic_plants` and `plants` in `ayurleaf.db` -> Format tier message (`40-49%` low, `50-79%` moderate, `>=80%` high).
  6. Insert record into `identification_history` -> Return JSON -> Render result card, top-3 predictions, and monograph -> End.
- **ER Diagram Entities & Relationships:**
  - `users` (`id` PK) `1 ──< M` `favorites` (`id` PK, `user_id` FK, `plant_id` FK) `M >── 1` `plants` (`id` PK)
  - `users` `1 ──< M` `identification_history` (`id` PK, `user_id` FK, `plant_id` FK) `M >── 1` `plants`
  - `users` `1 ──< M` `feedback` (`id` PK, `user_id` FK, `plant_id` FK, `history_id`) `M >── 1` `plants`
  - Standalone tables: `ayurvedic_plants` (`id` PK), `system_settings` (`key` PK).

---

## ITEMS NOT FOUND / COULD NOT BE DETERMINED
1. **Student / College Metadata (Section A):** Student name, USN, semester, academic year, course code, guide, HOD, principal, college name/address, university, team info, declaration date/place — `NOT FOUND` in repository (must be provided by student).
2. **Per-Epoch Numeric Loss Tables:** Exact epoch-by-epoch numeric training/validation loss values and exact early-stopping epoch numbers are `NOT FOUND` in saved JSON/CSV files (only the plotted curves in `reports/training_curves_*.png` exist).
3. **Missing Live Screenshots for `/register` and `/login`:** Automated Chrome DevTools capture could not attach because Chrome remote debugging (`chrome://inspect/#remote-debugging`) is not enabled on the host machine; `/register` and `/login` screenshots are not in `reports/` yet.
4. **Chatbot / OTP / OAuth (Google, Facebook):** Mentioned in the reference sample PDF (`anikit given pdf`), but `NOT FOUND` in this codebase (AYURLEAF uses email/username + password authentication and curated database monographs instead of a chatbot).
