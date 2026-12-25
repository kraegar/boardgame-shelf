"""Localhost-only FastAPI admin server for managing and publishing the BGG collection."""

from __future__ import annotations

import base64
import os
import re
from typing import Any

import requests
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import import_csv
import publish
import sync_bgg
from storage import (
    CONFIG_PATH,
    IMAGES_DIR,
    MEEPLE_COLORS,
    SITE_DIR,
    SLEEVE_STATUSES,
    TEMPLATES_DIR,
    TIERS,
    default_challenge_record,
    default_collection_record,
    default_expansion_record,
    default_game_record,
    ensure_directories,
    has_unpublished_changes,
    load_config,
    load_designers_db,
    load_games_db,
    load_mechanics_db,
    load_publishers_db,
    save_designers_db,
    save_games_db,
    save_json,
    save_mechanics_db,
    save_publishers_db,
)

ensure_directories()

app = FastAPI(title="kraegar BoardGame Admin", docs_url=None, redoc_url=None)


class GameUpdatePayload(BaseModel):
    public_notes: str | None = None
    private_notes: str | None = None
    sleeved: str | None = None
    sleeve_notes: str | None = None
    played: bool | None = None
    tier: str | None = None
    hidden: bool | None = None
    inv_location: str | None = None
    parent_override_bgg_id: int | None = None
    clear_parent_override: bool = False
    force_standalone: bool | None = None
    rank_order: int | None = None
    want_to_table_rank: int | None = None
    mechanics: list[str] | None = None
    publishers: list[str] | None = None
    designers: list[str] | None = None
    expansion_hidden: dict[str, bool] | None = None


class CollectionPayload(BaseModel):
    title: str
    public_notes: str = ""
    private_notes: str = ""
    cover_bgg_id: int | None = None
    rank_order: int = 9999
    tier: str = "Unplayed / Unranked"
    hidden: bool = False
    game_ids: list[int] = []


class ChallengeEntryPayload(BaseModel):
    bgg_id: int | None = None
    title: str = ""
    plays: int = 0
    color: str = ""


class ChallengePayload(BaseModel):
    title: str
    rows: int = 10
    cols: int = 10
    hidden: bool = False
    entries: list[ChallengeEntryPayload] = []


class PreorderedUpdatePayload(BaseModel):
    source: str | None = None
    expected_delivery: str | None = None
    public_notes: str | None = None
    private_notes: str | None = None
    hidden: bool | None = None


class ReorderPayload(BaseModel):
    order: list[int | str]


class TierReorderPayload(BaseModel):
    tier: str
    order: list[int | str]


class MechanicsUpdatePayload(BaseModel):
    flags: dict[str, bool]


class PublishersUpdatePayload(BaseModel):
    flags: dict[str, bool]


class DesignersUpdatePayload(BaseModel):
    flags: dict[str, bool]


class SyncPayload(BaseModel):
    refresh_cache: bool = False
    refresh_images: bool = False
    skip_images: bool = False


class PublishPayload(BaseModel):
    dry_run: bool = False


class ImageUploadPayload(BaseModel):
    image_data_url: str | None = None
    image_url: str | None = None


class ConfigUpdatePayload(BaseModel):
    bgg_username: str | None = None
    bgg_api_token: str | None = None
    gcs_bucket: str | None = None
    gcs_prefix: str | None = None
    site_url: str | None = None
    site_title: str | None = None


@app.get("/", response_class=HTMLResponse)
def admin_home() -> HTMLResponse:
    admin_html = TEMPLATES_DIR / "admin.html"
    if not admin_html.exists():
        raise HTTPException(status_code=404, detail="templates/admin.html not found")
    return HTMLResponse(admin_html.read_text(encoding="utf-8"))


@app.get("/api/data")
def get_all_data() -> dict[str, Any]:
    db = load_games_db()
    mechanics = load_mechanics_db()
    cfg = load_config()
    return {
        "meta": db.get("meta", {}),
        "has_unpublished_changes": has_unpublished_changes(db),
        "last_publish": db.get("meta", {}).get("last_publish"),
        "games": db.get("games", []),
        "unlinked_expansions": db.get("unlinked_expansions", []),
        "collections": db.get("collections", []),
        "challenges": db.get("challenges", []),
        "preordered": db.get("preordered", []),
        "meeple_colors": MEEPLE_COLORS,
        "mechanics": mechanics,
        "publishers": load_publishers_db(),
        "designers": load_designers_db(),
        "config": {
            "bgg_username": cfg.get("bgg_username"),
            "gcs_bucket": cfg.get("gcs_bucket"),
            "gcs_prefix": cfg.get("gcs_prefix"),
            "site_url": cfg.get("site_url"),
            "site_title": cfg.get("site_title", "Board Game Collection"),
            "has_bgg_token": bool(os.environ.get("BGG_API_TOKEN") or cfg.get("bgg_api_token")),
        },
        "tiers": TIERS,
        "sleeve_statuses": SLEEVE_STATUSES,
    }


def _recalculate_mechanic_counts(games: list[dict[str, Any]]) -> list[dict[str, Any]]:
    existing = {m["name"]: bool(m.get("show_in_filter", False)) for m in load_mechanics_db()}
    counts: dict[str, int] = {}
    for g in games:
        for mech in g.get("mechanics", []):
            counts[mech] = counts.get(mech, 0) + 1
    all_names = set(counts.keys()) | set(existing.keys())
    updated = [
        {
            "name": name,
            "count": counts.get(name, 0),
            "show_in_filter": existing.get(name, counts.get(name, 0) >= 3),
        }
        for name in sorted(all_names, key=lambda n: (-counts.get(n, 0), n.lower()))
    ]
    save_mechanics_db(updated)
    return updated


def _recalculate_publisher_counts(games: list[dict[str, Any]]) -> list[dict[str, Any]]:
    existing = {p["name"]: bool(p.get("show_in_filter", True)) for p in load_publishers_db()}
    counts: dict[str, int] = {}
    for g in games:
        for pub in g.get("publishers", []):
            counts[pub] = counts.get(pub, 0) + 1
    all_names = set(counts.keys()) | set(existing.keys())
    updated = [
        {
            "name": name,
            "count": counts.get(name, 0),
            "show_in_filter": existing.get(name, True),
        }
        for name in sorted(all_names, key=lambda n: (-counts.get(n, 0), n.lower()))
    ]
    save_publishers_db(updated)
    return updated


def _recalculate_designer_counts(games: list[dict[str, Any]]) -> list[dict[str, Any]]:
    existing = {d["name"]: bool(d.get("show_in_filter", True)) for d in load_designers_db()}
    counts: dict[str, int] = {}
    for g in games:
        for des in g.get("designers", []):
            counts[des] = counts.get(des, 0) + 1
    all_names = set(counts.keys()) | set(existing.keys())
    updated = [
        {
            "name": name,
            "count": counts.get(name, 0),
            "show_in_filter": existing.get(name, True),
        }
        for name in sorted(all_names, key=lambda n: (-counts.get(n, 0), n.lower()))
    ]
    save_designers_db(updated)
    return updated


@app.put("/api/games/{bgg_id}")
def update_game(bgg_id: int, payload: GameUpdatePayload) -> dict[str, Any]:
    db = load_games_db()
    games: list[dict[str, Any]] = db.get("games", [])
    unlinked: list[dict[str, Any]] = db.get("unlinked_expansions", [])

    target: dict[str, Any] | None = None
    target_kind = "game"
    current_parent: dict[str, Any] | None = None

    for g in games:
        if int(g["bgg_id"]) == bgg_id:
            target = g
            target_kind = "game"
            break
        for exp in g.get("expansions", []):
            if int(exp["bgg_id"]) == bgg_id:
                target = exp
                target_kind = "expansion"
                current_parent = g
                break
        if target:
            break

    if target is None:
        for exp in unlinked:
            if int(exp["bgg_id"]) == bgg_id:
                target = exp
                target_kind = "unlinked_expansion"
                break

    if target is None:
        raise HTTPException(status_code=404, detail=f"Game or expansion {bgg_id} not found")

    if payload.public_notes is not None and target_kind == "game":
        target["public_notes"] = payload.public_notes
    if payload.private_notes is not None:
        target["private_notes"] = payload.private_notes
    if payload.sleeved is not None:
        if payload.sleeved not in SLEEVE_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid sleeve status: {payload.sleeved}")
        target["sleeved"] = payload.sleeved
    if payload.sleeve_notes is not None:
        target["sleeve_notes"] = payload.sleeve_notes
    if payload.played is not None and target_kind == "game":
        target["played"] = payload.played
    if payload.tier is not None and target_kind == "game":
        if payload.tier not in TIERS:
            raise HTTPException(status_code=400, detail=f"Invalid tier: {payload.tier}")
        target["tier"] = payload.tier
    if payload.hidden is not None:
        target["hidden"] = payload.hidden
    if payload.inv_location is not None:
        target["inv_location"] = payload.inv_location
    if payload.rank_order is not None and target_kind == "game":
        target["rank_order"] = payload.rank_order
    if payload.want_to_table_rank is not None and target_kind == "game":
        target["want_to_table_rank"] = payload.want_to_table_rank
    if payload.mechanics is not None and target_kind == "game":
        target["mechanics"] = payload.mechanics
        _recalculate_mechanic_counts(games)
    if payload.publishers is not None:
        cleaned_pubs: list[str] = []
        for p in payload.publishers:
            ps = str(p).strip()
            if ps and ps not in cleaned_pubs:
                cleaned_pubs.append(ps)
        target["publishers"] = cleaned_pubs
        _recalculate_publisher_counts(games)
    if payload.designers is not None:
        cleaned_des: list[str] = []
        for d in payload.designers:
            ds = str(d).strip()
            if ds and ds not in cleaned_des:
                cleaned_des.append(ds)
        target["designers"] = cleaned_des
        _recalculate_designer_counts(games)

    if payload.expansion_hidden and target_kind == "game":
        for exp in target.get("expansions", []):
            exp_key = str(exp["bgg_id"])
            if exp_key in payload.expansion_hidden:
                exp["hidden"] = bool(payload.expansion_hidden[exp_key])

    # Handle parent_override_bgg_id changes
    if payload.clear_parent_override:
        target["parent_override_bgg_id"] = None
    elif payload.parent_override_bgg_id is not None:
        new_parent_id = int(payload.parent_override_bgg_id)
        if new_parent_id == bgg_id:
            raise HTTPException(status_code=400, detail="A game cannot be its own parent")
        new_parent = next((g for g in games if int(g["bgg_id"]) == new_parent_id), None)
        if new_parent is None:
            raise HTTPException(status_code=404, detail=f"Parent game {new_parent_id} not found")

        target["parent_override_bgg_id"] = new_parent_id

        if target_kind == "expansion" and current_parent is not None:
            if int(current_parent["bgg_id"]) != new_parent_id:
                current_parent["expansions"] = [
                    e for e in current_parent.get("expansions", []) if int(e["bgg_id"]) != bgg_id
                ]
                new_parent.setdefault("expansions", []).append(target)
        elif target_kind == "unlinked_expansion":
            db["unlinked_expansions"] = [
                e for e in unlinked if int(e["bgg_id"]) != bgg_id
            ]
            new_parent.setdefault("expansions", []).append(target)
        elif target_kind == "game":
            # Convert base game into nested expansion under new_parent
            db["games"] = [g for g in games if int(g["bgg_id"]) != bgg_id]
            exp_record = default_expansion_record(int(target["bgg_id"]), target.get("title", ""))
            exp_record.update(target)
            exp_record.pop("expansions", None)
            exp_record["parent_override_bgg_id"] = new_parent_id
            exp_record["force_standalone"] = False
            new_parent.setdefault("expansions", []).append(exp_record)
            target = exp_record

    # Handle promoting an expansion to a standalone game (or clearing force_standalone)
    if payload.force_standalone is True:
        if target_kind in ("expansion", "unlinked_expansion"):
            if target_kind == "expansion" and current_parent is not None:
                current_parent["expansions"] = [
                    e for e in current_parent.get("expansions", []) if int(e["bgg_id"]) != bgg_id
                ]
            elif target_kind == "unlinked_expansion":
                db["unlinked_expansions"] = [
                    e for e in unlinked if int(e["bgg_id"]) != bgg_id
                ]
            promoted = default_game_record(bgg_id, target.get("title", ""))
            promoted.update(target)
            promoted["parent_override_bgg_id"] = None
            promoted["force_standalone"] = True
            promoted["expansions"] = []
            db["games"].append(promoted)
            db["games"].sort(key=lambda g: (g.get("rank_order", 9999), g.get("title", "").lower()))
            target = promoted
        elif target_kind == "game":
            target["force_standalone"] = True
    elif payload.force_standalone is False and target_kind == "game":
        target["force_standalone"] = False

    save_games_db(db)
    return {"status": "ok", "item": target}


@app.delete("/api/games/{bgg_id}")
def delete_game(bgg_id: int) -> dict[str, Any]:
    db = load_games_db()
    games: list[dict[str, Any]] = db.get("games", [])
    unlinked: list[dict[str, Any]] = db.get("unlinked_expansions", [])
    collections: list[dict[str, Any]] = db.get("collections", [])

    deleted_title: str | None = None
    moved_expansions = 0

    for idx, g in enumerate(games):
        if int(g["bgg_id"]) == bgg_id:
            deleted_title = str(g.get("title") or bgg_id)
            nested = g.get("expansions", [])
            for exp in nested:
                exp["parent_override_bgg_id"] = None
                unlinked.append(exp)
                moved_expansions += 1
            games.pop(idx)
            for col in collections:
                col["game_ids"] = [int(gid) for gid in col.get("game_ids", []) if int(gid) != bgg_id]
                if col.get("cover_bgg_id") is not None and int(col["cover_bgg_id"]) == bgg_id:
                    col["cover_bgg_id"] = None
            break
        for e_idx, exp in enumerate(g.get("expansions", [])):
            if int(exp["bgg_id"]) == bgg_id:
                deleted_title = str(exp.get("title") or bgg_id)
                g["expansions"].pop(e_idx)
                break
        if deleted_title is not None:
            break

    if deleted_title is None:
        for idx, exp in enumerate(unlinked):
            if int(exp["bgg_id"]) == bgg_id:
                deleted_title = str(exp.get("title") or bgg_id)
                unlinked.pop(idx)
                break

    if deleted_title is None:
        raise HTTPException(status_code=404, detail=f"Game or expansion {bgg_id} not found")

    img_path = IMAGES_DIR / f"{bgg_id}.webp"
    img_path.unlink(missing_ok=True)

    save_games_db(db)
    _recalculate_mechanic_counts(games)
    _recalculate_publisher_counts(games)
    _recalculate_designer_counts(games)

    return {
        "status": "ok",
        "deleted_bgg_id": bgg_id,
        "title": deleted_title,
        "moved_expansions": moved_expansions,
    }


def _find_record_by_bgg_id(db: dict[str, Any], bgg_id: int) -> tuple[dict[str, Any] | None, str]:
    for g in db.get("games", []):
        if int(g["bgg_id"]) == bgg_id:
            return g, "game"
        for exp in g.get("expansions", []):
            if int(exp["bgg_id"]) == bgg_id:
                return exp, "expansion"
    for exp in db.get("unlinked_expansions", []):
        if int(exp["bgg_id"]) == bgg_id:
            return exp, "unlinked_expansion"
    return None, ""


@app.post("/api/games/{bgg_id}/image")
def upload_game_image(bgg_id: int, payload: ImageUploadPayload) -> dict[str, Any]:
    db = load_games_db()
    target, target_kind = _find_record_by_bgg_id(db, bgg_id)
    if target is None:
        raise HTTPException(status_code=404, detail=f"Game or expansion {bgg_id} not found")

    raw_bytes: bytes | None = None
    if payload.image_data_url:
        data_url = payload.image_data_url.strip()
        if "," not in data_url:
            raise HTTPException(status_code=400, detail="Invalid image data URL")
        _, b64_part = data_url.split(",", 1)
        try:
            raw_bytes = base64.b64decode(b64_part, validate=True)
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Invalid base64 image data") from exc
    elif payload.image_url:
        url = payload.image_url.strip()
        if not (url.startswith("http://") or url.startswith("https://")):
            raise HTTPException(status_code=400, detail="Image URL must start with http:// or https://")
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": "BoardGameCollection/1.0"},
                timeout=20,
            )
            resp.raise_for_status()
            raw_bytes = resp.content
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Failed to fetch image URL: {exc}") from exc
    else:
        raise HTTPException(status_code=400, detail="Provide an image file or image_url")

    try:
        width, height = sync_bgg.save_resized_webp(
            raw_bytes,
            bgg_id,
            is_expansion=(target_kind != "game"),
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not process image: {exc}") from exc

    target["image"] = f"images/{bgg_id}.webp"
    target["custom_image"] = True
    save_games_db(db)
    return {
        "status": "ok",
        "image": target["image"],
        "width": width,
        "height": height,
        "custom_image": True,
    }


@app.delete("/api/games/{bgg_id}/image")
def clear_custom_image_flag(bgg_id: int) -> dict[str, Any]:
    db = load_games_db()
    target, _ = _find_record_by_bgg_id(db, bgg_id)
    if target is None:
        raise HTTPException(status_code=404, detail=f"Game or expansion {bgg_id} not found")
    target["custom_image"] = False
    save_games_db(db)
    return {"status": "ok", "custom_image": False}


def _slugify_collection_id(title: str, existing_ids: set[str]) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "collection"
    base = f"col-{slug[:40]}"
    candidate = base
    idx = 2
    while candidate in existing_ids:
        candidate = f"{base}-{idx}"
        idx += 1
    return candidate


def _normalize_collection_membership(
    collections: list[dict[str, Any]],
    active_id: str,
    game_ids: list[int],
) -> list[int]:
    deduped: list[int] = []
    for gid in game_ids:
        ig = int(gid)
        if ig not in deduped:
            deduped.append(ig)
    assigned = set(deduped)
    for col in collections:
        if col.get("id") != active_id:
            col["game_ids"] = [int(x) for x in col.get("game_ids", []) if int(x) not in assigned]
    return deduped


@app.post("/api/collections")
def create_collection(payload: CollectionPayload) -> dict[str, Any]:
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Collection title is required")
    if payload.tier not in TIERS:
        raise HTTPException(status_code=400, detail=f"Invalid tier: {payload.tier}")

    db = load_games_db()
    collections = db.setdefault("collections", [])
    existing_ids = {str(c.get("id")) for c in collections}
    col_id = _slugify_collection_id(title, existing_ids)

    col = default_collection_record(col_id, title)
    clean_ids = _normalize_collection_membership(collections, col_id, payload.game_ids)
    col.update(
        {
            "title": title,
            "public_notes": payload.public_notes,
            "private_notes": payload.private_notes,
            "cover_bgg_id": payload.cover_bgg_id if payload.cover_bgg_id in clean_ids else None,
            "rank_order": payload.rank_order,
            "tier": payload.tier,
            "hidden": payload.hidden,
            "game_ids": clean_ids,
        }
    )
    collections.append(col)
    save_games_db(db)
    return {"status": "ok", "collection": col}


@app.put("/api/collections/{collection_id}")
def update_collection(collection_id: str, payload: CollectionPayload) -> dict[str, Any]:
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Collection title is required")
    if payload.tier not in TIERS:
        raise HTTPException(status_code=400, detail=f"Invalid tier: {payload.tier}")

    db = load_games_db()
    collections = db.setdefault("collections", [])
    col = next((c for c in collections if str(c.get("id")) == collection_id), None)
    if col is None:
        raise HTTPException(status_code=404, detail=f"Collection {collection_id} not found")

    clean_ids = _normalize_collection_membership(collections, collection_id, payload.game_ids)
    col.update(
        {
            "title": title,
            "public_notes": payload.public_notes,
            "private_notes": payload.private_notes,
            "cover_bgg_id": payload.cover_bgg_id if payload.cover_bgg_id in clean_ids else None,
            "rank_order": payload.rank_order,
            "tier": payload.tier,
            "hidden": payload.hidden,
            "game_ids": clean_ids,
        }
    )
    save_games_db(db)
    return {"status": "ok", "collection": col}


@app.delete("/api/collections/{collection_id}")
def delete_collection(collection_id: str) -> dict[str, Any]:
    db = load_games_db()
    collections = db.setdefault("collections", [])
    before = len(collections)
    db["collections"] = [c for c in collections if str(c.get("id")) != collection_id]
    if len(db["collections"]) == before:
        raise HTTPException(status_code=404, detail=f"Collection {collection_id} not found")
    save_games_db(db)
    return {"status": "ok", "deleted": collection_id}


def _slugify_challenge_id(title: str, existing_ids: set[str]) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "challenge"
    base = f"ch-{slug[:40]}"
    candidate = base
    idx = 2
    while candidate in existing_ids:
        candidate = f"{base}-{idx}"
        idx += 1
    return candidate


def _normalize_challenge_entries(
    entries: list[ChallengeEntryPayload],
    rows: int,
    cols: int,
    games_by_id: dict[int, dict[str, Any]],
) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for idx in range(rows):
        raw = entries[idx] if idx < len(entries) else None
        bid = int(raw.bgg_id) if (raw and raw.bgg_id is not None) else None
        title = raw.title.strip() if raw else ""
        if not title and bid is not None and bid in games_by_id:
            title = str(games_by_id[bid].get("title") or "")
        plays = max(0, min(cols, int(raw.plays))) if raw else 0
        color = (raw.color.strip() if raw else "") or MEEPLE_COLORS[idx % len(MEEPLE_COLORS)]
        normalized.append(
            {
                "bgg_id": bid,
                "title": title,
                "plays": plays,
                "color": color,
            }
        )
    return normalized


@app.post("/api/challenges")
def create_challenge(payload: ChallengePayload) -> dict[str, Any]:
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Challenge title is required")
    rows = max(1, min(25, int(payload.rows or 10)))
    cols = max(1, min(25, int(payload.cols or 10)))

    db = load_games_db()
    challenges = db.setdefault("challenges", [])
    existing_ids = {str(c.get("id")) for c in challenges}
    ch_id = _slugify_challenge_id(title, existing_ids)
    games_by_id = {int(g["bgg_id"]): g for g in db.get("games", [])}

    ch = default_challenge_record(ch_id, title, rows=rows, cols=cols)
    ch["hidden"] = bool(payload.hidden)
    if payload.entries:
        ch["entries"] = _normalize_challenge_entries(payload.entries, rows, cols, games_by_id)
    challenges.append(ch)
    save_games_db(db)
    return {"status": "ok", "challenge": ch}


@app.put("/api/challenges/{challenge_id}")
def update_challenge(challenge_id: str, payload: ChallengePayload) -> dict[str, Any]:
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Challenge title is required")
    rows = max(1, min(25, int(payload.rows or 10)))
    cols = max(1, min(25, int(payload.cols or 10)))

    db = load_games_db()
    challenges = db.setdefault("challenges", [])
    ch = next((c for c in challenges if str(c.get("id")) == challenge_id), None)
    if ch is None:
        raise HTTPException(status_code=404, detail=f"Challenge {challenge_id} not found")

    games_by_id = {int(g["bgg_id"]): g for g in db.get("games", [])}
    ch.update(
        {
            "title": title,
            "rows": rows,
            "cols": cols,
            "hidden": bool(payload.hidden),
            "entries": _normalize_challenge_entries(payload.entries, rows, cols, games_by_id),
        }
    )
    save_games_db(db)
    return {"status": "ok", "challenge": ch}


@app.delete("/api/challenges/{challenge_id}")
def delete_challenge(challenge_id: str) -> dict[str, Any]:
    db = load_games_db()
    challenges = db.setdefault("challenges", [])
    before = len(challenges)
    db["challenges"] = [c for c in challenges if str(c.get("id")) != challenge_id]
    if len(db["challenges"]) == before:
        raise HTTPException(status_code=404, detail=f"Challenge {challenge_id} not found")
    save_games_db(db)
    return {"status": "ok", "deleted": challenge_id}


@app.put("/api/preordered/{bgg_id}")
def update_preordered(bgg_id: int, payload: PreorderedUpdatePayload) -> dict[str, Any]:
    db = load_games_db()
    preordered = db.setdefault("preordered", [])
    item = next((p for p in preordered if int(p["bgg_id"]) == bgg_id), None)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Preordered item {bgg_id} not found")
    if payload.source is not None:
        item["source"] = payload.source.strip() or "Pre-order"
    if payload.expected_delivery is not None:
        item["expected_delivery"] = payload.expected_delivery.strip()
    if payload.public_notes is not None:
        item["public_notes"] = payload.public_notes
    if payload.private_notes is not None:
        item["private_notes"] = payload.private_notes
    if payload.hidden is not None:
        item["hidden"] = bool(payload.hidden)
    save_games_db(db)
    return {"status": "ok", "item": item}


@app.delete("/api/preordered/{bgg_id}")
def delete_preordered(bgg_id: int) -> dict[str, Any]:
    db = load_games_db()
    preordered = db.setdefault("preordered", [])
    before = len(preordered)
    db["preordered"] = [p for p in preordered if int(p["bgg_id"]) != bgg_id]
    if len(db["preordered"]) == before:
        raise HTTPException(status_code=404, detail=f"Preordered item {bgg_id} not found")
    save_games_db(db)
    return {"status": "ok", "deleted": bgg_id}


def _split_order_maps(order: list[int | str]) -> tuple[dict[int, int], dict[str, int]]:
    game_map: dict[int, int] = {}
    col_map: dict[str, int] = {}
    for idx, raw in enumerate(order):
        pos = idx + 1
        if isinstance(raw, int) or (isinstance(raw, str) and raw.isdigit()):
            game_map[int(raw)] = pos
        else:
            col_map[str(raw)] = pos
    return game_map, col_map


@app.post("/api/reorder")
def reorder_games(payload: ReorderPayload) -> dict[str, Any]:
    db = load_games_db()
    games = db.get("games", [])
    collections = db.get("collections", [])
    game_map, col_map = _split_order_maps(payload.order)
    for g in games:
        bid = int(g["bgg_id"])
        if bid in game_map:
            g["rank_order"] = game_map[bid]
    for col in collections:
        cid = str(col.get("id"))
        if cid in col_map:
            col["rank_order"] = col_map[cid]
    games.sort(key=lambda g: (g.get("rank_order", 9999), g.get("title", "").lower()))
    collections.sort(key=lambda c: (c.get("rank_order", 9999), c.get("title", "").lower()))
    save_games_db(db)
    return {"status": "ok", "reordered": len(game_map) + len(col_map)}


TIER_RANK_BASE = {
    "Favorite": 0,
    "Always Happy to Play": 1000,
    "Situational": 2000,
    "Unplayed / Unranked": 9999,
}


@app.post("/api/reorder-tier")
def reorder_tier_games(payload: TierReorderPayload) -> dict[str, Any]:
    if payload.tier not in TIERS:
        raise HTTPException(status_code=400, detail=f"Invalid tier: {payload.tier}")
    db = load_games_db()
    games = db.get("games", [])
    collections = db.get("collections", [])
    base = TIER_RANK_BASE[payload.tier]
    game_map, col_map = _split_order_maps(payload.order)
    for g in games:
        bid = int(g["bgg_id"])
        if bid in game_map:
            g["tier"] = payload.tier
            g["rank_order"] = 9999 if payload.tier == "Unplayed / Unranked" else base + game_map[bid]
    for col in collections:
        cid = str(col.get("id"))
        if cid in col_map:
            col["tier"] = payload.tier
            col["rank_order"] = 9999 if payload.tier == "Unplayed / Unranked" else base + col_map[cid]
    games.sort(key=lambda g: (g.get("rank_order", 9999), g.get("title", "").lower()))
    collections.sort(key=lambda c: (c.get("rank_order", 9999), c.get("title", "").lower()))
    save_games_db(db)
    return {"status": "ok", "tier": payload.tier, "reordered": len(game_map) + len(col_map)}


@app.post("/api/reorder-unplayed")
def reorder_unplayed_games(payload: ReorderPayload) -> dict[str, Any]:
    db = load_games_db()
    games = db.get("games", [])
    order_map = {int(bid): idx + 1 for idx, bid in enumerate(payload.order)}
    for g in games:
        bid = int(g["bgg_id"])
        if bid in order_map:
            g["want_to_table_rank"] = order_map[bid]
    save_games_db(db)
    return {"status": "ok", "reordered": len(order_map)}


@app.put("/api/mechanics")
def update_mechanics(payload: MechanicsUpdatePayload) -> dict[str, Any]:
    mechanics = load_mechanics_db()
    known = {m["name"]: m for m in mechanics}
    for name, flag in payload.flags.items():
        if name in known:
            known[name]["show_in_filter"] = bool(flag)
        else:
            mechanics.append({"name": name, "count": 0, "show_in_filter": bool(flag)})
    save_mechanics_db(mechanics)
    return {"status": "ok", "mechanics": mechanics}


@app.put("/api/publishers")
def update_publishers(payload: PublishersUpdatePayload) -> dict[str, Any]:
    publishers = load_publishers_db()
    known = {p["name"]: p for p in publishers}
    for name, flag in payload.flags.items():
        if name in known:
            known[name]["show_in_filter"] = bool(flag)
        else:
            publishers.append({"name": name, "count": 0, "show_in_filter": bool(flag)})
    save_publishers_db(publishers)
    return {"status": "ok", "publishers": publishers}


@app.put("/api/designers")
def update_designers(payload: DesignersUpdatePayload) -> dict[str, Any]:
    designers = load_designers_db()
    known = {d["name"]: d for d in designers}
    for name, flag in payload.flags.items():
        if name in known:
            known[name]["show_in_filter"] = bool(flag)
        else:
            designers.append({"name": name, "count": 0, "show_in_filter": bool(flag)})
    save_designers_db(designers)
    return {"status": "ok", "designers": designers}


@app.put("/api/config")
def update_config(payload: ConfigUpdatePayload) -> dict[str, Any]:
    cfg = load_config()
    if payload.bgg_username is not None:
        cfg["bgg_username"] = payload.bgg_username.strip() or cfg.get("bgg_username", "kraegar")
    if payload.bgg_api_token is not None and payload.bgg_api_token.strip():
        cfg["bgg_api_token"] = payload.bgg_api_token.strip()
    if payload.gcs_bucket is not None:
        cfg["gcs_bucket"] = payload.gcs_bucket.strip()
    if payload.gcs_prefix is not None:
        cfg["gcs_prefix"] = payload.gcs_prefix.strip()
    if payload.site_url is not None:
        cfg["site_url"] = payload.site_url.strip()
    if payload.site_title is not None:
        cfg["site_title"] = payload.site_title.strip() or "Board Game Collection"
    save_json(CONFIG_PATH, cfg)
    return {
        "status": "ok",
        "config": {
            "bgg_username": cfg.get("bgg_username"),
            "gcs_bucket": cfg.get("gcs_bucket"),
            "gcs_prefix": cfg.get("gcs_prefix"),
            "site_url": cfg.get("site_url"),
            "site_title": cfg.get("site_title", "Board Game Collection"),
            "has_bgg_token": bool(os.environ.get("BGG_API_TOKEN") or cfg.get("bgg_api_token")),
        },
    }


@app.post("/api/sync")
def trigger_sync(payload: SyncPayload | None = None) -> dict[str, Any]:
    opts = payload or SyncPayload()
    try:
        summary = sync_bgg.sync_collection(
            refresh_cache=opts.refresh_cache,
            refresh_images=opts.refresh_images,
            skip_images=opts.skip_images,
        )
        return {"status": "ok", "summary": summary}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/import-csv")
def trigger_csv_import() -> dict[str, Any]:
    try:
        summary = import_csv.import_bgg_csv()
        return {"status": "ok", "summary": summary}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/build-preview")
def trigger_build_preview() -> dict[str, Any]:
    try:
        summary = publish.build_public_site()
        return {"status": "ok", "summary": summary}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/publish")
def trigger_publish(payload: PublishPayload | None = None) -> dict[str, Any]:
    opts = payload or PublishPayload()
    try:
        result = publish.publish_site(dry_run=opts.dry_run, build_only=False)
        return {"status": "ok", "result": result}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")
app.mount("/preview/images", StaticFiles(directory=str(IMAGES_DIR)), name="preview_images")
app.mount("/preview", StaticFiles(directory=str(SITE_DIR), html=True), name="preview")


if __name__ == "__main__":
    cfg = load_config()
    uvicorn.run(
        "app:app",
        host=cfg.get("admin_host", "127.0.0.1"),
        port=int(cfg.get("admin_port", 8000)),
        reload=False,
    )
