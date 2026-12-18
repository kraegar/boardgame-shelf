"""Shared paths, constants, config, atomic JSON persistence, and public sanitizer."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
DATA_DIR = BASE_DIR / "data"
GAMES_PATH = DATA_DIR / "games.json"
MECHANICS_PATH = DATA_DIR / "mechanics.json"
RAW_CACHE_DIR = DATA_DIR / "raw_bgg_cache"
IMAGES_DIR = BASE_DIR / "images"
SITE_DIR = BASE_DIR / "site"
SITE_GAMES_PATH = SITE_DIR / "games.json"
TEMPLATES_DIR = BASE_DIR / "templates"
DEFAULT_CSV_PATH = BASE_DIR / "bgg_import.csv"

TIERS = [
    "Favorite",
    "Always Happy to Play",
    "Situational",
    "Unplayed / Unranked",
]

SLEEVE_STATUSES = [
    "Unprotected",
    "Partial",
    "Fully Sleeved",
]

PUBLIC_GAME_FIELDS = (
    "bgg_id",
    "title",
    "year_published",
    "image",
    "min_players",
    "max_players",
    "best_players",
    "min_playtime",
    "max_playtime",
    "playing_time",
    "bgg_rating",
    "weight",
    "mechanics",
    "rank_order",
    "tier",
    "played",
    "public_notes",
    "expansions",
)

PUBLIC_EXPANSION_FIELDS = (
    "bgg_id",
    "title",
    "image",
    "year_published",
)

PRIVATE_GAME_FIELDS = (
    "sleeved",
    "sleeve_notes",
    "private_notes",
    "inv_location",
    "parent_override_bgg_id",
    "hidden",
    "in_bgg",
)

DEFAULT_CONFIG: dict[str, Any] = {
    "bgg_username": "kraegar",
    "bgg_api_token": "",
    "gcs_bucket": "gs://landing.kraegar.com",
    "gcs_prefix": "boardgames/",
    "site_url": "https://landing.kraegar.com/boardgames",
    "site_title": "Board Game Collection",
    "admin_host": "127.0.0.1",
    "admin_port": 8000,
}


def ensure_directories() -> None:
    """Create all required project directories if they do not exist."""
    for directory in (DATA_DIR, RAW_CACHE_DIR, IMAGES_DIR, SITE_DIR, TEMPLATES_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_json(path: Path, default: Any = None) -> Any:
    """Load JSON from disk, returning default if file is missing."""
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_json(path: Path, data: Any) -> None:
    """Atomically write JSON to disk with UTF-8 encoding."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=f".{path.stem}_",
        suffix=".tmp",
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def load_config() -> dict[str, Any]:
    """Load config.json merged with defaults."""
    ensure_directories()
    cfg = dict(DEFAULT_CONFIG)
    loaded = load_json(CONFIG_PATH, {})
    if isinstance(loaded, dict):
        cfg.update(loaded)
    return cfg


def default_game_record(bgg_id: int, title: str = "") -> dict[str, Any]:
    """Return a full master-DB game record with safe defaults."""
    return {
        "bgg_id": int(bgg_id),
        "title": title,
        "year_published": 0,
        "image": f"images/{int(bgg_id)}.webp",
        "min_players": 0,
        "max_players": 0,
        "best_players": [],
        "min_playtime": 0,
        "max_playtime": 0,
        "playing_time": 0,
        "bgg_rating": 0.0,
        "weight": 0.0,
        "mechanics": [],
        "rank_order": 9999,
        "tier": "Unplayed / Unranked",
        "played": False,
        "public_notes": "",
        "expansions": [],
        # Private fields (local admin only)
        "sleeved": "Unprotected",
        "sleeve_notes": "",
        "private_notes": "",
        "inv_location": "",
        "parent_override_bgg_id": None,
        "hidden": False,
        "in_bgg": True,
    }


def default_expansion_record(bgg_id: int, title: str = "") -> dict[str, Any]:
    """Return a nested expansion record with safe defaults."""
    return {
        "bgg_id": int(bgg_id),
        "title": title,
        "image": f"images/{int(bgg_id)}.webp",
        "year_published": 0,
        "hidden": False,
        # Private fields preserved for round-trip editing/syncing
        "sleeved": "Unprotected",
        "sleeve_notes": "",
        "private_notes": "",
        "inv_location": "",
        "parent_override_bgg_id": None,
        "in_bgg": True,
    }


def load_games_db() -> dict[str, Any]:
    """Load data/games.json or return an empty structure."""
    ensure_directories()
    data = load_json(GAMES_PATH)
    if not isinstance(data, dict):
        return {
            "meta": {
                "last_csv_import": None,
                "last_bgg_sync": None,
                "last_publish": None,
            },
            "games": [],
            "unlinked_expansions": [],
        }
    data.setdefault("meta", {})
    data.setdefault("games", [])
    data.setdefault("unlinked_expansions", [])
    return data


def save_games_db(db: dict[str, Any]) -> None:
    """Save data/games.json atomically."""
    ensure_directories()
    save_json(GAMES_PATH, db)


def load_mechanics_db() -> list[dict[str, Any]]:
    """Load data/mechanics.json or return an empty list."""
    ensure_directories()
    data = load_json(MECHANICS_PATH, [])
    return data if isinstance(data, list) else []


def save_mechanics_db(mechanics: list[dict[str, Any]]) -> None:
    """Save data/mechanics.json atomically."""
    ensure_directories()
    save_json(MECHANICS_PATH, mechanics)


def serialize_public_expansion(exp: dict[str, Any]) -> dict[str, Any]:
    """Strip private fields from an expansion using the strict public allowlist."""
    return {
        "bgg_id": int(exp["bgg_id"]),
        "title": str(exp.get("title") or ""),
        "image": str(exp.get("image") or f"images/{int(exp['bgg_id'])}.webp"),
        "year_published": int(exp.get("year_published") or 0),
    }


def serialize_public_game(game: dict[str, Any]) -> dict[str, Any]:
    """Strip all private fields from a game using the strict public allowlist."""
    visible_expansions = [
        serialize_public_expansion(exp)
        for exp in game.get("expansions", [])
        if not exp.get("hidden", False)
    ]
    visible_expansions.sort(key=lambda e: (e.get("year_published") or 9999, e.get("title", "").lower()))

    return {
        "bgg_id": int(game["bgg_id"]),
        "title": str(game.get("title") or ""),
        "year_published": int(game.get("year_published") or 0),
        "image": str(game.get("image") or f"images/{int(game['bgg_id'])}.webp"),
        "min_players": int(game.get("min_players") or 0),
        "max_players": int(game.get("max_players") or 0),
        "best_players": [int(p) for p in game.get("best_players", [])],
        "min_playtime": int(game.get("min_playtime") or 0),
        "max_playtime": int(game.get("max_playtime") or 0),
        "playing_time": int(game.get("playing_time") or 0),
        "bgg_rating": round(float(game.get("bgg_rating") or 0.0), 1),
        "weight": round(float(game.get("weight") or 0.0), 1),
        "mechanics": list(game.get("mechanics") or []),
        "rank_order": int(game.get("rank_order") if game.get("rank_order") is not None else 9999),
        "tier": str(game.get("tier") or "Unplayed / Unranked"),
        "played": bool(game.get("played", False)),
        "public_notes": str(game.get("public_notes") or ""),
        "expansions": visible_expansions,
    }


def build_public_payload(
    games_db: dict[str, Any] | None = None,
    mechanics_db: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Construct the stripped public site/games.json payload."""
    if games_db is None:
        games_db = load_games_db()
    if mechanics_db is None:
        mechanics_db = load_mechanics_db()

    public_games = [
        serialize_public_game(g)
        for g in games_db.get("games", [])
        if not g.get("hidden", False)
    ]
    public_games.sort(key=lambda g: (g["rank_order"], g["title"].lower()))

    mechanics_filter = sorted(
        m["name"] for m in mechanics_db if m.get("show_in_filter", False)
    )

    cfg = load_config()
    return {
        "generated_at": utc_now_iso(),
        "site_title": cfg.get("site_title", "Board Game Collection"),
        "mechanics_filter": mechanics_filter,
        "games": public_games,
    }
