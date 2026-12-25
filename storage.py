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
PUBLISHERS_PATH = DATA_DIR / "publishers.json"
DESIGNERS_PATH = DATA_DIR / "designers.json"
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
    "Do Not Plan to Sleeve",
    "Does Not Need Sleeves",
]

MEEPLE_COLORS = [
    "#ef4444",
    "#3b82f6",
    "#22c55e",
    "#f59e0b",
    "#a855f7",
    "#ec4899",
    "#06b6d4",
    "#f97316",
    "#84cc16",
    "#6366f1",
]

PUBLIC_GAME_FIELDS = (
    "bgg_id",
    "title",
    "year_published",
    "image",
    "min_players",
    "max_players",
    "best_players",
    "recommended_players",
    "not_recommended_players",
    "min_playtime",
    "max_playtime",
    "playing_time",
    "bgg_rating",
    "weight",
    "mechanics",
    "publishers",
    "designers",
    "rank_order",
    "want_to_table_rank",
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
    "force_standalone",
    "custom_image",
    "hidden",
    "in_bgg",
)

DEFAULT_CONFIG: dict[str, Any] = {
    "bgg_username": "kraegar",
    "bgg_api_token": "",
    "gcs_bucket": "gs://landing.kraegar.com",
    "gcs_prefix": "boardgames/",
    "site_url": "https://landing.kraegar.com/boardgames",
    "home_url": "https://landing.kraegar.com/",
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
        "recommended_players": [],
        "not_recommended_players": [],
        "min_playtime": 0,
        "max_playtime": 0,
        "playing_time": 0,
        "bgg_rating": 0.0,
        "weight": 0.0,
        "mechanics": [],
        "publishers": [],
        "designers": [],
        "rank_order": 9999,
        "want_to_table_rank": 9999,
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
        "force_standalone": False,
        "custom_image": False,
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
        "min_players": 0,
        "max_players": 0,
        "best_players": [],
        "recommended_players": [],
        "not_recommended_players": [],
        "min_playtime": 0,
        "max_playtime": 0,
        "playing_time": 0,
        "bgg_rating": 0.0,
        "weight": 0.0,
        "mechanics": [],
        "publishers": [],
        "designers": [],
        "hidden": False,
        # Private fields preserved for round-trip editing/syncing
        "sleeved": "Unprotected",
        "sleeve_notes": "",
        "private_notes": "",
        "inv_location": "",
        "parent_override_bgg_id": None,
        "force_standalone": False,
        "custom_image": False,
        "in_bgg": True,
    }


def default_collection_record(collection_id: str, title: str = "") -> dict[str, Any]:
    """Return a custom collection record grouping multiple non-expansion games."""
    return {
        "id": str(collection_id),
        "title": title,
        "public_notes": "",
        "cover_bgg_id": None,
        "rank_order": 9999,
        "want_to_table_rank": 9999,
        "tier": "Unplayed / Unranked",
        "game_ids": [],
        # Private fields (local admin only)
        "hidden": False,
        "private_notes": "",
    }


def default_challenge_record(
    challenge_id: str,
    title: str = "",
    rows: int = 10,
    cols: int = 10,
) -> dict[str, Any]:
    """Return a play-tracking challenge grid record (e.g. 10x10 or 8x8)."""
    r = max(1, min(25, int(rows or 10)))
    c = max(1, min(25, int(cols or 10)))
    return {
        "id": str(challenge_id),
        "title": title,
        "rows": r,
        "cols": c,
        "hidden": False,
        "entries": [
            {
                "bgg_id": None,
                "title": "",
                "plays": 0,
                "color": MEEPLE_COLORS[i % len(MEEPLE_COLORS)],
            }
            for i in range(r)
        ],
    }


def default_preordered_record(bgg_id: int, title: str = "") -> dict[str, Any]:
    """Return a pre-ordered / crowdfunded ('On the Way') game record."""
    return {
        "bgg_id": int(bgg_id),
        "title": title,
        "year_published": 0,
        "image": f"images/{int(bgg_id)}.webp",
        "is_expansion": False,
        "min_players": 0,
        "max_players": 0,
        "min_playtime": 0,
        "max_playtime": 0,
        "playing_time": 0,
        "bgg_rating": 0.0,
        "weight": 0.0,
        "mechanics": [],
        "publishers": [],
        "designers": [],
        "source": "Pre-order",
        "expected_delivery": "",
        "public_notes": "",
        # Private fields (local admin only)
        "private_notes": "",
        "hidden": False,
        "custom_image": False,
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
            "collections": [],
            "challenges": [],
            "preordered": [],
        }
    data.setdefault("meta", {})
    data.setdefault("games", [])
    data.setdefault("unlinked_expansions", [])
    data.setdefault("collections", [])
    data.setdefault("challenges", [])
    data.setdefault("preordered", [])
    return data


def save_games_db(db: dict[str, Any], touch_modified: bool = True) -> None:
    """Save data/games.json atomically."""
    ensure_directories()
    if touch_modified:
        db.setdefault("meta", {})["last_modified"] = utc_now_iso()
    save_json(GAMES_PATH, db)


def has_unpublished_changes(db: dict[str, Any] | None = None) -> bool:
    """Return True if local data/config/images changed since the last publish."""
    if db is None:
        db = load_games_db()
    meta = db.get("meta", {})
    last_publish = meta.get("last_publish")
    if not last_publish:
        return True
    try:
        last_publish_dt = datetime.fromisoformat(str(last_publish))
    except ValueError:
        return True

    last_modified = meta.get("last_modified")
    if last_modified:
        try:
            last_modified_dt = datetime.fromisoformat(str(last_modified))
            if last_modified_dt > last_publish_dt:
                return True
        except ValueError:
            return True

    publish_ts = last_publish_dt.timestamp() + 2.0
    for path in (MECHANICS_PATH, PUBLISHERS_PATH, DESIGNERS_PATH, CONFIG_PATH):
        if path.exists() and path.stat().st_mtime > publish_ts:
            return True
    if IMAGES_DIR.exists():
        for img_path in IMAGES_DIR.glob("*.webp"):
            if img_path.stat().st_mtime > publish_ts:
                return True
    return False


def load_mechanics_db() -> list[dict[str, Any]]:
    """Load data/mechanics.json or return an empty list."""
    ensure_directories()
    data = load_json(MECHANICS_PATH, [])
    return data if isinstance(data, list) else []


def save_mechanics_db(mechanics: list[dict[str, Any]]) -> None:
    """Save data/mechanics.json atomically."""
    ensure_directories()
    save_json(MECHANICS_PATH, mechanics)


def load_publishers_db() -> list[dict[str, Any]]:
    """Load data/publishers.json or return an empty list."""
    ensure_directories()
    data = load_json(PUBLISHERS_PATH, [])
    return data if isinstance(data, list) else []


def save_publishers_db(publishers: list[dict[str, Any]]) -> None:
    """Save data/publishers.json atomically."""
    ensure_directories()
    save_json(PUBLISHERS_PATH, publishers)


def load_designers_db() -> list[dict[str, Any]]:
    """Load data/designers.json or return an empty list."""
    ensure_directories()
    data = load_json(DESIGNERS_PATH, [])
    return data if isinstance(data, list) else []


def save_designers_db(designers: list[dict[str, Any]]) -> None:
    """Save data/designers.json atomically."""
    ensure_directories()
    save_json(DESIGNERS_PATH, designers)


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
        "recommended_players": [int(p) for p in game.get("recommended_players", [])],
        "not_recommended_players": [int(p) for p in game.get("not_recommended_players", [])],
        "min_playtime": int(game.get("min_playtime") or 0),
        "max_playtime": int(game.get("max_playtime") or 0),
        "playing_time": int(game.get("playing_time") or 0),
        "bgg_rating": round(float(game.get("bgg_rating") or 0.0), 1),
        "weight": round(float(game.get("weight") or 0.0), 1),
        "mechanics": list(game.get("mechanics") or []),
        "publishers": list(game.get("publishers") or []),
        "designers": list(game.get("designers") or []),
        "rank_order": int(game.get("rank_order") if game.get("rank_order") is not None else 9999),
        "want_to_table_rank": int(game.get("want_to_table_rank") if game.get("want_to_table_rank") is not None else 9999),
        "tier": str(game.get("tier") or "Unplayed / Unranked"),
        "played": bool(game.get("played", False)),
        "public_notes": str(game.get("public_notes") or ""),
        "expansions": visible_expansions,
    }


def serialize_public_collection(
    col: dict[str, Any],
    members: list[dict[str, Any]],
) -> dict[str, Any]:
    """Serialize a custom collection and its stripped member games for site/games.json."""
    cover_bgg_id = col.get("cover_bgg_id")
    cover_member = (
        next((m for m in members if m["bgg_id"] == int(cover_bgg_id)), None)
        if cover_bgg_id is not None
        else None
    )
    if cover_member is not None:
        primary_image = cover_member["image"]
        cover_images = [primary_image]
    else:
        primary_image = members[0]["image"]
        cover_images = [m["image"] for m in members[:4]]

    min_players_vals = [m["min_players"] for m in members if m["min_players"] > 0]
    max_players_vals = [m["max_players"] for m in members if m["max_players"] > 0]
    min_pt_vals = [m["min_playtime"] for m in members if m["min_playtime"] > 0]
    max_pt_vals = [m["max_playtime"] for m in members if m["max_playtime"] > 0]
    pt_vals = [m["playing_time"] for m in members if m["playing_time"] > 0]
    ratings = [m["bgg_rating"] for m in members if m["bgg_rating"] > 0]
    weights = [m["weight"] for m in members if m["weight"] > 0]
    years = [m["year_published"] for m in members if m["year_published"] > 0]

    best_players = sorted({p for m in members for p in m.get("best_players", [])})
    recommended_players = sorted({p for m in members for p in m.get("recommended_players", [])})
    not_rec_candidates = {p for m in members for p in m.get("not_recommended_players", [])}
    not_recommended_players = sorted(
        p for p in not_rec_candidates if p not in best_players and p not in recommended_players
    )
    mechanics = sorted({mech for m in members for mech in m.get("mechanics", [])})
    publishers = sorted({pub for m in members for pub in m.get("publishers", [])})
    designers = sorted({des for m in members for des in m.get("designers", [])})

    unplayed_ranks = [
        m.get("want_to_table_rank", 9999)
        for m in members
        if not m.get("played", False) and m.get("want_to_table_rank") is not None
    ]
    return {
        "is_collection": True,
        "collection_id": str(col["id"]),
        "bgg_id": 0,
        "title": str(col.get("title") or "Untitled Collection"),
        "year_published": max(years) if years else 0,
        "image": primary_image,
        "cover_images": cover_images,
        "min_players": min(min_players_vals) if min_players_vals else 0,
        "max_players": max(max_players_vals) if max_players_vals else 0,
        "best_players": best_players,
        "recommended_players": recommended_players,
        "not_recommended_players": not_recommended_players,
        "min_playtime": min(min_pt_vals) if min_pt_vals else 0,
        "max_playtime": max(max_pt_vals) if max_pt_vals else 0,
        "playing_time": max(pt_vals) if pt_vals else 0,
        "bgg_rating": round(sum(ratings) / len(ratings), 1) if ratings else 0.0,
        "weight": round(sum(weights) / len(weights), 1) if weights else 0.0,
        "mechanics": mechanics,
        "publishers": publishers,
        "designers": designers,
        "rank_order": int(col.get("rank_order") if col.get("rank_order") is not None else 9999),
        "want_to_table_rank": min(unplayed_ranks) if unplayed_ranks else 9999,
        "tier": str(col.get("tier") or "Unplayed / Unranked"),
        "played": any(m.get("played", False) for m in members),
        "public_notes": str(col.get("public_notes") or ""),
        "expansions": [],
        "collection_games": members,
    }


def serialize_public_challenge(
    challenge: dict[str, Any],
    games_by_id: dict[int, dict[str, Any]],
) -> dict[str, Any]:
    """Serialize a play-tracking challenge grid for site/games.json."""
    rows = max(1, min(25, int(challenge.get("rows") or 10)))
    cols = max(1, min(25, int(challenge.get("cols") or 10)))
    raw_entries = challenge.get("entries") or []
    entries: list[dict[str, Any]] = []
    for idx in range(rows):
        raw = raw_entries[idx] if idx < len(raw_entries) and isinstance(raw_entries[idx], dict) else {}
        raw_bid = raw.get("bgg_id")
        bid = int(raw_bid) if raw_bid is not None else None
        matched = games_by_id.get(bid) if bid is not None else None
        title = str(raw.get("title") or "").strip()
        if not title and matched:
            title = str(matched.get("title") or "")
        image = str(matched.get("image") or "") if matched else ""
        plays = max(0, min(cols, int(raw.get("plays") or 0)))
        color = str(raw.get("color") or "").strip() or MEEPLE_COLORS[idx % len(MEEPLE_COLORS)]
        entries.append(
            {
                "bgg_id": bid,
                "title": title,
                "image": image,
                "plays": plays,
                "color": color,
            }
        )
    return {
        "id": str(challenge.get("id") or ""),
        "title": str(challenge.get("title") or "Challenge Grid"),
        "rows": rows,
        "cols": cols,
        "entries": entries,
    }


def serialize_public_preordered(item: dict[str, Any]) -> dict[str, Any]:
    """Serialize a pre-ordered / crowdfunded game using a strict public allowlist."""
    return {
        "bgg_id": int(item["bgg_id"]),
        "title": str(item.get("title") or ""),
        "year_published": int(item.get("year_published") or 0),
        "image": str(item.get("image") or f"images/{int(item['bgg_id'])}.webp"),
        "is_expansion": bool(item.get("is_expansion", False)),
        "min_players": int(item.get("min_players") or 0),
        "max_players": int(item.get("max_players") or 0),
        "min_playtime": int(item.get("min_playtime") or 0),
        "max_playtime": int(item.get("max_playtime") or 0),
        "playing_time": int(item.get("playing_time") or 0),
        "bgg_rating": round(float(item.get("bgg_rating") or 0.0), 1),
        "weight": round(float(item.get("weight") or 0.0), 1),
        "mechanics": list(item.get("mechanics") or []),
        "publishers": list(item.get("publishers") or []),
        "designers": list(item.get("designers") or []),
        "source": str(item.get("source") or "Pre-order"),
        "expected_delivery": str(item.get("expected_delivery") or ""),
        "public_notes": str(item.get("public_notes") or ""),
    }


def build_public_payload(
    games_db: dict[str, Any] | None = None,
    mechanics_db: list[dict[str, Any]] | None = None,
    publishers_db: list[dict[str, Any]] | None = None,
    designers_db: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Construct the stripped public site/games.json payload."""
    if games_db is None:
        games_db = load_games_db()
    if mechanics_db is None:
        mechanics_db = load_mechanics_db()
    if publishers_db is None:
        publishers_db = load_publishers_db()
    if designers_db is None:
        designers_db = load_designers_db()

    visible_games = [
        serialize_public_game(g)
        for g in games_db.get("games", [])
        if not g.get("hidden", False)
    ]
    visible_by_id = {g["bgg_id"]: g for g in visible_games}

    grouped_ids: set[int] = set()
    public_collections: list[dict[str, Any]] = []
    for col in games_db.get("collections", []):
        if col.get("hidden", False):
            continue
        members: list[dict[str, Any]] = []
        for raw_gid in col.get("game_ids", []):
            gid = int(raw_gid)
            if gid in visible_by_id and gid not in grouped_ids:
                members.append(visible_by_id[gid])
                grouped_ids.add(gid)
        if members:
            public_collections.append(serialize_public_collection(col, members))

    public_items = [g for g in visible_games if g["bgg_id"] not in grouped_ids]
    public_items.extend(public_collections)
    public_items.sort(key=lambda g: (g["rank_order"], g["title"].lower()))

    mechanics_filter = sorted(
        m["name"] for m in mechanics_db if m.get("show_in_filter", False)
    )
    publishers_filter = sorted(
        p["name"] for p in publishers_db if p.get("show_in_filter", False)
    )
    designers_filter = sorted(
        d["name"] for d in designers_db if d.get("show_in_filter", False)
    )

    public_challenges = [
        serialize_public_challenge(ch, visible_by_id)
        for ch in games_db.get("challenges", [])
        if not ch.get("hidden", False)
    ]

    public_preordered = [
        serialize_public_preordered(p)
        for p in games_db.get("preordered", [])
        if not p.get("hidden", False)
    ]
    public_preordered.sort(key=lambda p: p["title"].lower())

    cfg = load_config()
    return {
        "generated_at": utc_now_iso(),
        "site_title": cfg.get("site_title", "Board Game Collection"),
        "bgg_username": cfg.get("bgg_username", ""),
        "home_url": cfg.get("home_url", "https://landing.kraegar.com/"),
        "mechanics_filter": mechanics_filter,
        "publishers_filter": publishers_filter,
        "designers_filter": designers_filter,
        "games": public_items,
        "challenges": public_challenges,
        "preordered": public_preordered,
    }
