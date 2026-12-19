# kraegar's BoardGameGeek Collection

Local-admin-to-static-site web application for managing a personal BoardGameGeek collection (`kraegar`) and publishing a stripped, static bundle to Google Cloud Storage (`https://landing.kraegar.com/boardgames`).

## Quick Start (Easy Launch)

1. Copy `config.example.json` to `config.json` and fill in your `bgg_username`, `site_title`, `gcs_bucket`, `gcs_prefix`, and (optionally) `bgg_api_token`.
2. Launch the local admin:
   - **Windows:** Double-click **`run_admin.bat`** or run **`.\run_admin.ps1`** in PowerShell.
   - **Linux / macOS:** Run **`./run_admin.sh`** (`chmod +x run_admin.sh` if needed).

The launcher automatically:
1. Creates an isolated Python virtual environment in `.venv/` and installs `requirements.txt`.
2. Seeds `data/games.json` from `bgg_import.csv` (if `data/games.json` does not exist yet) and builds `site/games.json`.
3. Starts the local FastAPI admin server on `http://127.0.0.1:8000` and opens it in your browser.

## Project Structure

- `app.py` — Localhost-only FastAPI admin server (`/`, `/api/*`, `/preview/`, `/images/`).
- `templates/admin.html` — Local admin UI (Grid drag-and-drop ranking, Table audit mode, Edit drawer, Mechanics manager).
- `import_csv.py` — One-time/idempotent importer for `bgg_import.csv`.
- `sync_bgg.py` — BGG XML API2 sync + Pillow WebP cover fetcher (`400px` base games, `220px` expansions).
- `publish.py` — Generates stripped `site/games.json` and runs `gcloud storage rsync` to GCS.
- `storage.py` — Shared paths, atomic JSON helpers, and strict public allowlist serializer.
- `config.json` — BGG username, optional BGG API Bearer token, and GCS bucket/prefix settings.
- `site/` — Static public site (`index.html`, `styles.css`, `app.js`, generated `games.json`).
- `data/` — Local master database (`games.json`, `mechanics.json`, `raw_bgg_cache/`).
- `images/` — Local resized WebP box art (`{bgg_id}.webp`).

## CLI Commands (inside `.venv`)

```powershell
# 1. Seed from CSV (preserves existing manual edits unless --force)
.\.venv\Scripts\python.exe import_csv.py

# 2. Sync from BoardGameGeek XML API2 & download WebP covers
.\.venv\Scripts\python.exe sync_bgg.py
# Optional flags: --refresh-cache, --refresh-images, --no-images

# 3. Build stripped public site/games.json only
.\.venv\Scripts\python.exe publish.py --build-only

# 4. Dry-run GCS rsync
.\.venv\Scripts\python.exe publish.py --dry-run

# 5. Publish live to GCS
.\.venv\Scripts\python.exe publish.py
```

## Optional BGG API Token

If BGG XML API2 requires authentication (`401 Unauthorized`), set `BGG_API_TOKEN` in your environment or add `"bgg_api_token"` in `config.json`.
