"""Localhost-only FastAPI admin server for managing and publishing the BGG collection."""

from __future__ import annotations

from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import import_csv
import publish
import sync_bgg
from storage import (
    IMAGES_DIR,
    SITE_DIR,
    SLEEVE_STATUSES,
    TEMPLATES_DIR,
    TIERS,
    ensure_directories,
    load_config,
    load_games_db,
    load_mechanics_db,
    save_games_db,
    save_mechanics_db,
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
    rank_order: int | None = None
    mechanics: list[str] | None = None
    expansion_hidden: dict[str, bool] | None = None


class ReorderPayload(BaseModel):
    order: list[int]


class MechanicsUpdatePayload(BaseModel):
    flags: dict[str, bool]


class SyncPayload(BaseModel):
    refresh_cache: bool = False
    refresh_images: bool = False
    skip_images: bool = False


class PublishPayload(BaseModel):
    dry_run: bool = False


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
        "games": db.get("games", []),
        "unlinked_expansions": db.get("unlinked_expansions", []),
        "mechanics": mechanics,
        "config": {
            "bgg_username": cfg.get("bgg_username"),
            "gcs_bucket": cfg.get("gcs_bucket"),
            "gcs_prefix": cfg.get("gcs_prefix"),
            "site_url": cfg.get("site_url"),
            "site_title": cfg.get("site_title", "Board Game Collection"),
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
    if payload.mechanics is not None and target_kind == "game":
        target["mechanics"] = payload.mechanics
        _recalculate_mechanic_counts(games)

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
            exp_record = {
                "bgg_id": int(target["bgg_id"]),
                "title": target.get("title", ""),
                "image": target.get("image", f"images/{bgg_id}.webp"),
                "year_published": int(target.get("year_published") or 0),
                "hidden": bool(target.get("hidden", False)),
                "sleeved": target.get("sleeved", "Unprotected"),
                "sleeve_notes": target.get("sleeve_notes", ""),
                "private_notes": target.get("private_notes", ""),
                "inv_location": target.get("inv_location", ""),
                "parent_override_bgg_id": new_parent_id,
                "in_bgg": bool(target.get("in_bgg", True)),
            }
            new_parent.setdefault("expansions", []).append(exp_record)
            target = exp_record

    save_games_db(db)
    return {"status": "ok", "item": target}


@app.post("/api/reorder")
def reorder_games(payload: ReorderPayload) -> dict[str, Any]:
    db = load_games_db()
    games = db.get("games", [])
    order_map = {int(bid): idx + 1 for idx, bid in enumerate(payload.order)}
    for g in games:
        bid = int(g["bgg_id"])
        if bid in order_map:
            g["rank_order"] = order_map[bid]
    games.sort(key=lambda g: (g.get("rank_order", 9999), g.get("title", "").lower()))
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
