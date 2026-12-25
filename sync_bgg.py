"""BGG XML API2 sync and Pillow WebP box art fetcher."""

from __future__ import annotations

import argparse
import io
import os
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageOps

from storage import (
    IMAGES_DIR,
    RAW_CACHE_DIR,
    default_expansion_record,
    default_game_record,
    default_preordered_record,
    load_config,
    load_designers_db,
    load_games_db,
    load_mechanics_db,
    load_publishers_db,
    save_designers_db,
    save_games_db,
    save_mechanics_db,
    save_publishers_db,
    utc_now_iso,
)

BGG_COLLECTION_URL = "https://boardgamegeek.com/xmlapi2/collection"
BGG_THING_URL = "https://boardgamegeek.com/xmlapi2/thing"
BATCH_SIZE = 20
BASE_MAX_WIDTH = 400
EXPANSION_MAX_WIDTH = 220


def _build_session(cfg: dict[str, Any]) -> requests.Session:
    session = requests.Session()
    username = cfg.get("bgg_username", "kraegar")
    session.headers.update({"User-Agent": f"BoardGameCollection/1.0 ({username})"})
    token = os.environ.get("BGG_API_TOKEN") or cfg.get("bgg_api_token") or ""
    if token.strip():
        session.headers.update({"Authorization": f"Bearer {token.strip()}"})
    return session


def _request_with_retry(
    session: requests.Session,
    url: str,
    params: dict[str, Any] | None = None,
    max_attempts: int = 12,
) -> requests.Response:
    for attempt in range(max_attempts):
        resp = session.get(url, params=params, timeout=30)
        if resp.status_code == 200:
            return resp
        if resp.status_code == 401:
            raise RuntimeError(
                "BGG XML API returned 401 Unauthorized. Set BGG_API_TOKEN in your environment "
                "or 'bgg_api_token' in config.json with a valid BGG API Bearer token."
            )
        if resp.status_code in (202, 429, 500, 502, 503, 504):
            delay = min(2.0 + attempt * 1.5, 10.0)
            time.sleep(delay)
            continue
        resp.raise_for_status()
    raise TimeoutError(f"BGG API did not return 200 OK after {max_attempts} attempts for {url}")


def fetch_collection_xml(
    session: requests.Session,
    username: str,
    refresh_cache: bool = False,
) -> bytes:
    cache_path = RAW_CACHE_DIR / f"collection_{username}.xml"
    if cache_path.exists() and not refresh_cache:
        return cache_path.read_bytes()

    resp = _request_with_retry(
        session,
        BGG_COLLECTION_URL,
        params={"username": username, "own": "1", "stats": "1", "version": "1"},
    )
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_bytes(resp.content)
    return resp.content


def fetch_preordered_xml(
    session: requests.Session,
    username: str,
    refresh_cache: bool = False,
) -> bytes:
    cache_path = RAW_CACHE_DIR / f"preordered_{username}.xml"
    if cache_path.exists() and not refresh_cache:
        return cache_path.read_bytes()

    resp = _request_with_retry(
        session,
        BGG_COLLECTION_URL,
        params={"username": username, "preordered": "1", "stats": "1", "version": "1"},
    )
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_bytes(resp.content)
    return resp.content


def parse_collection_xml(xml_bytes: bytes) -> dict[int, dict[str, Any]]:
    """Parse collection XML into a map of bgg_id -> basic collection info."""
    root = ET.fromstring(xml_bytes)
    items: dict[int, dict[str, Any]] = {}
    for item in root.findall("item"):
        object_id_str = item.attrib.get("objectid")
        if not object_id_str:
            continue
        bgg_id = int(object_id_str)
        name_el = item.find("name")
        year_el = item.find("yearpublished")
        image_el = item.find("image")
        thumb_el = item.find("thumbnail")
        version_publishers: list[str] = []
        version_item = item.find("version/item")
        if version_item is not None:
            for link_el in version_item.findall("link"):
                if link_el.attrib.get("type") == "boardgamepublisher":
                    pub_name = (link_el.attrib.get("value") or "").strip()
                    if pub_name and pub_name not in version_publishers:
                        version_publishers.append(pub_name)
        items[bgg_id] = {
            "bgg_id": bgg_id,
            "title": (name_el.text or "").strip() if name_el is not None else f"Game {bgg_id}",
            "year_published": int(year_el.text) if year_el is not None and (year_el.text or "").isdigit() else 0,
            "image_url": (image_el.text or "").strip() if image_el is not None else "",
            "thumbnail_url": (thumb_el.text or "").strip() if thumb_el is not None else "",
            "subtype": item.attrib.get("subtype", "boardgame"),
            "version_publishers": version_publishers,
        }
    return items


def fetch_things_xml(
    session: requests.Session,
    bgg_ids: list[int],
    refresh_cache: bool = False,
) -> dict[int, ET.Element]:
    """Fetch /thing?id=...&stats=1 in batches of 20, caching per-item XML."""
    RAW_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    elements: dict[int, ET.Element] = {}
    to_fetch: list[int] = []

    for bid in bgg_ids:
        cache_path = RAW_CACHE_DIR / f"thing_{bid}.xml"
        if cache_path.exists() and not refresh_cache:
            try:
                elements[bid] = ET.fromstring(cache_path.read_bytes())
                continue
            except ET.ParseError:
                pass
        to_fetch.append(bid)

    for idx in range(0, len(to_fetch), BATCH_SIZE):
        batch = to_fetch[idx : idx + BATCH_SIZE]
        resp = _request_with_retry(
            session,
            BGG_THING_URL,
            params={"id": ",".join(str(x) for x in batch), "stats": "1"},
        )
        root = ET.fromstring(resp.content)
        for item_el in root.findall("item"):
            bid_str = item_el.attrib.get("id")
            if not bid_str:
                continue
            bid = int(bid_str)
            elements[bid] = item_el
            (RAW_CACHE_DIR / f"thing_{bid}.xml").write_bytes(
                ET.tostring(item_el, encoding="utf-8")
            )
        if idx + BATCH_SIZE < len(to_fetch):
            time.sleep(1.5)

    return elements


def _int_attr(el: ET.Element | None, attr: str = "value", default: int = 0) -> int:
    if el is None:
        return default
    raw = el.attrib.get(attr, "")
    try:
        return int(float(raw))
    except (ValueError, TypeError):
        return default


def _float_attr_1dp(el: ET.Element | None, attr: str = "value", default: float = 0.0) -> float:
    if el is None:
        return default
    raw = el.attrib.get(attr, "")
    try:
        return round(float(raw), 1)
    except (ValueError, TypeError):
        return default


def parse_thing_element(item_el: ET.Element) -> dict[str, Any]:
    """Extract normalized BGG metadata from a <item> XML element."""
    bgg_id = int(item_el.attrib["id"])
    item_type = item_el.attrib.get("type", "boardgame")

    # Primary title
    title = ""
    for name_el in item_el.findall("name"):
        if name_el.attrib.get("type") == "primary":
            title = (name_el.attrib.get("value") or "").strip()
            break
    if not title:
        first_name = item_el.find("name")
        if first_name is not None:
            title = (first_name.attrib.get("value") or "").strip()

    year_published = _int_attr(item_el.find("yearpublished"))
    min_players = _int_attr(item_el.find("minplayers"))
    max_players = _int_attr(item_el.find("maxplayers"))
    min_playtime = _int_attr(item_el.find("minplaytime"))
    max_playtime = _int_attr(item_el.find("maxplaytime"))
    playing_time = _int_attr(item_el.find("playingtime"))

    image_el = item_el.find("image")
    thumb_el = item_el.find("thumbnail")
    image_url = (image_el.text or "").strip() if image_el is not None and image_el.text else ""
    if not image_url and thumb_el is not None and thumb_el.text:
        image_url = thumb_el.text.strip()

    # Ratings & weight (prefer Geek Rating / bayesaverage, falling back to raw average when 0)
    ratings_el = item_el.find("statistics/ratings")
    bayes_rating = _float_attr_1dp(ratings_el.find("bayesaverage") if ratings_el is not None else None)
    raw_rating = _float_attr_1dp(ratings_el.find("average") if ratings_el is not None else None)
    bgg_rating = bayes_rating if bayes_rating > 0 else raw_rating
    weight = _float_attr_1dp(ratings_el.find("averageweight") if ratings_el is not None else None)

    # Best, recommended & not-recommended player counts from suggested_numplayers poll
    best_players: list[int] = []
    recommended_players: list[int] = []
    not_recommended_players: list[int] = []
    for poll_el in item_el.findall("poll"):
        if poll_el.attrib.get("name") != "suggested_numplayers":
            continue
        for results_el in poll_el.findall("results"):
            numplayers_raw = (results_el.attrib.get("numplayers") or "").strip()
            if not numplayers_raw.isdigit():
                continue
            num_p = int(numplayers_raw)
            votes = {}
            for res in results_el.findall("result"):
                val_name = res.attrib.get("value", "")
                votes[val_name] = _int_attr(res, "numvotes", 0)
            best_votes = votes.get("Best", 0)
            rec_votes = votes.get("Recommended", 0)
            not_rec_votes = votes.get("Not Recommended", 0)
            if best_votes > 0 and best_votes > rec_votes and best_votes > not_rec_votes:
                best_players.append(num_p)
            if (best_votes + rec_votes) > 0 and (best_votes + rec_votes) >= not_rec_votes:
                recommended_players.append(num_p)
            elif not_rec_votes > 0 and not_rec_votes > (best_votes + rec_votes):
                not_recommended_players.append(num_p)
    best_players.sort()
    recommended_players.sort()
    not_recommended_players.sort()

    # Mechanics, publishers, designers & expansion parent links
    mechanics: list[str] = []
    publishers: list[str] = []
    designers: list[str] = []
    parent_ids: list[int] = []
    for link_el in item_el.findall("link"):
        link_type = link_el.attrib.get("type")
        if link_type == "boardgamemechanic":
            mech_name = (link_el.attrib.get("value") or "").strip()
            if mech_name and mech_name not in mechanics:
                mechanics.append(mech_name)
        elif link_type == "boardgamepublisher":
            pub_name = (link_el.attrib.get("value") or "").strip()
            if pub_name and pub_name not in publishers:
                publishers.append(pub_name)
        elif link_type == "boardgamedesigner":
            des_name = (link_el.attrib.get("value") or "").strip()
            if des_name and des_name not in designers:
                designers.append(des_name)
        elif link_type == "boardgameexpansion" and link_el.attrib.get("inbound") == "true":
            parent_str = link_el.attrib.get("id", "")
            if parent_str.isdigit():
                parent_ids.append(int(parent_str))

    # Keep only the primary publisher from /thing (BGG lists all international localizations)
    publishers = publishers[:1]

    is_expansion = item_type == "boardgameexpansion" or len(parent_ids) > 0

    return {
        "bgg_id": bgg_id,
        "title": title,
        "year_published": year_published,
        "min_players": min_players,
        "max_players": max_players,
        "best_players": best_players,
        "recommended_players": recommended_players,
        "not_recommended_players": not_recommended_players,
        "min_playtime": min_playtime,
        "max_playtime": max_playtime,
        "playing_time": playing_time,
        "bgg_rating": bgg_rating,
        "weight": weight,
        "mechanics": mechanics,
        "publishers": publishers,
        "designers": designers,
        "image_url": image_url,
        "parent_ids": parent_ids,
        "is_expansion": is_expansion,
    }


def save_resized_webp(
    image_bytes: bytes,
    bgg_id: int,
    is_expansion: bool = False,
) -> tuple[int, int]:
    """Decode raw image bytes, auto-orient, resize with Pillow, and save as WebP."""
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = IMAGES_DIR / f"{bgg_id}.webp"
    max_width = EXPANSION_MAX_WIDTH if is_expansion else BASE_MAX_WIDTH
    with Image.open(io.BytesIO(image_bytes)) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
        else:
            img = img.convert("RGB")
        if img.width > max_width:
            ratio = max_width / float(img.width)
            new_height = max(1, int(round(img.height * ratio)))
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
        img.save(dest_path, format="WEBP", quality=84, method=6)
        return img.width, img.height


def download_and_resize_image(
    session: requests.Session,
    bgg_id: int,
    image_url: str,
    is_expansion: bool,
    refresh_images: bool = False,
) -> bool:
    """Download cover image and save resized WebP to images/{bgg_id}.webp."""
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = IMAGES_DIR / f"{bgg_id}.webp"
    if dest_path.exists() and not refresh_images:
        return False
    if not image_url:
        return False

    resp = session.get(image_url, timeout=30)
    resp.raise_for_status()
    save_resized_webp(resp.content, bgg_id, is_expansion=is_expansion)
    return True


def _flatten_existing_records(db: dict[str, Any]) -> dict[int, dict[str, Any]]:
    by_id: dict[int, dict[str, Any]] = {}
    for g in db.get("games", []):
        by_id[int(g["bgg_id"])] = g
        for exp in g.get("expansions", []):
            by_id[int(exp["bgg_id"])] = exp
    for exp in db.get("unlinked_expansions", []):
        by_id[int(exp["bgg_id"])] = exp
    return by_id


def _update_tagged_list(
    games: list[dict[str, Any]],
    field_name: str,
    existing_items: list[dict[str, Any]],
    save_fn: Any,
    min_default_count: int = 3,
) -> list[dict[str, Any]]:
    existing_flags = {m["name"]: bool(m.get("show_in_filter", False)) for m in existing_items}
    counts: dict[str, int] = {}
    for g in games:
        for val in g.get(field_name, []):
            counts[val] = counts.get(val, 0) + 1

    all_names = set(counts.keys())
    result: list[dict[str, Any]] = []
    for name in sorted(all_names, key=lambda n: (-counts.get(n, 0), n.lower())):
        count = counts.get(name, 0)
        if name in existing_flags:
            show = existing_flags[name]
        else:
            show = count >= min_default_count
        result.append({"name": name, "count": count, "show_in_filter": show})
    save_fn(result)
    return result


def _update_mechanics(games: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return _update_tagged_list(games, "mechanics", load_mechanics_db(), save_mechanics_db)


def _update_publishers(games: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return _update_tagged_list(games, "publishers", load_publishers_db(), save_publishers_db, min_default_count=2)


def _update_designers(games: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return _update_tagged_list(games, "designers", load_designers_db(), save_designers_db, min_default_count=2)


def sync_collection(
    refresh_cache: bool = False,
    refresh_images: bool = False,
    skip_images: bool = False,
) -> dict[str, Any]:
    """Sync owned games from BGG XML API2, merge without overwriting manual fields, and fetch WebP art."""
    cfg = load_config()
    username = cfg.get("bgg_username", "kraegar")
    session = _build_session(cfg)

    collection_xml = fetch_collection_xml(session, username, refresh_cache=refresh_cache)
    collection_items = parse_collection_xml(collection_xml)
    owned_ids = sorted(collection_items.keys())
    thing_elements = fetch_things_xml(session, owned_ids, refresh_cache=refresh_cache)

    parsed_things: dict[int, dict[str, Any]] = {}
    for bid in owned_ids:
        if bid in thing_elements:
            parsed = parse_thing_element(thing_elements[bid])
            ver_pubs = collection_items[bid].get("version_publishers") or []
            if ver_pubs:
                parsed["publishers"] = ver_pubs
            if not parsed["image_url"]:
                parsed["image_url"] = (
                    collection_items[bid].get("image_url")
                    or collection_items[bid].get("thumbnail_url")
                    or ""
                )
            parsed_things[bid] = parsed

    existing_db = load_games_db()
    existing_by_id = _flatten_existing_records(existing_db)

    base_games_by_id: dict[int, dict[str, Any]] = {}
    expansions_pool: list[tuple[dict[str, Any], list[int]]] = []
    new_items_count = 0
    images_downloaded = 0

    # First pass: classify owned items into base games vs expansions
    for bid in owned_ids:
        parsed = parsed_things.get(bid)
        if not parsed:
            continue
        existing = existing_by_id.get(bid)
        is_new = existing is None
        if is_new:
            new_items_count += 1

        # Respect manual force_standalone and parent_override_bgg_id
        force_standalone = bool(existing.get("force_standalone")) if existing else False
        override_parent = existing.get("parent_override_bgg_id") if existing else None
        is_exp = False if force_standalone else (parsed["is_expansion"] or bool(override_parent))

        has_custom_image = bool(existing and existing.get("custom_image") and (IMAGES_DIR / f"{bid}.webp").exists())
        if not skip_images and not has_custom_image:
            try:
                if download_and_resize_image(
                    session,
                    bid,
                    parsed["image_url"],
                    is_expansion=is_exp,
                    refresh_images=refresh_images,
                ):
                    images_downloaded += 1
            except Exception:
                # Don't abort entire sync for one bad cover image
                pass

        if is_exp:
            rec = default_expansion_record(bid, parsed["title"])
            if existing:
                rec.update(existing)
            rec.update(
                {
                    "bgg_id": bid,
                    "title": parsed["title"] or rec.get("title", ""),
                    "year_published": parsed["year_published"] or rec.get("year_published", 0),
                    "image": f"images/{bid}.webp",
                    "min_players": parsed["min_players"],
                    "max_players": parsed["max_players"],
                    "best_players": parsed["best_players"],
                    "recommended_players": parsed["recommended_players"],
                    "not_recommended_players": parsed["not_recommended_players"],
                    "min_playtime": parsed["min_playtime"],
                    "max_playtime": parsed["max_playtime"],
                    "playing_time": parsed["playing_time"],
                    "bgg_rating": parsed["bgg_rating"],
                    "weight": parsed["weight"],
                    "mechanics": parsed["mechanics"],
                    "publishers": parsed["publishers"] or rec.get("publishers", []),
                    "designers": parsed["designers"] or rec.get("designers", []),
                    "in_bgg": True,
                }
            )
            expansions_pool.append((rec, parsed["parent_ids"]))
        else:
            rec = default_game_record(bid, parsed["title"])
            if existing:
                rec.update(existing)
            rec.update(
                {
                    "bgg_id": bid,
                    "title": parsed["title"] or rec.get("title", ""),
                    "year_published": parsed["year_published"] or rec.get("year_published", 0),
                    "image": f"images/{bid}.webp",
                    "min_players": parsed["min_players"],
                    "max_players": parsed["max_players"],
                    "best_players": parsed["best_players"],
                    "recommended_players": parsed["recommended_players"],
                    "not_recommended_players": parsed["not_recommended_players"],
                    "min_playtime": parsed["min_playtime"],
                    "max_playtime": parsed["max_playtime"],
                    "playing_time": parsed["playing_time"],
                    "bgg_rating": parsed["bgg_rating"],
                    "weight": parsed["weight"],
                    "mechanics": parsed["mechanics"],
                    "publishers": parsed["publishers"] or rec.get("publishers", []),
                    "designers": parsed["designers"] or rec.get("designers", []),
                    "expansions": [],
                    "in_bgg": True,
                }
            )
            base_games_by_id[bid] = rec

    # Keep local-only records that are no longer in BGG own=1, marking in_bgg = False
    owned_set = set(owned_ids)
    for bid, existing in existing_by_id.items():
        if bid in owned_set:
            continue
        if existing.get("force_standalone") or "tier" in existing:
            rec = dict(existing)
            rec["in_bgg"] = False
            rec["expansions"] = []
            base_games_by_id[bid] = rec
        else:
            rec = dict(existing)
            rec["in_bgg"] = False
            expansions_pool.append((rec, []))

    # Second pass: nest expansions under base games
    unlinked_expansions: list[dict[str, Any]] = []
    for exp_rec, bgg_parent_ids in expansions_pool:
        target_parent_id: int | None = None
        override_id = exp_rec.get("parent_override_bgg_id")
        if override_id and int(override_id) in base_games_by_id:
            target_parent_id = int(override_id)
        else:
            for pid in bgg_parent_ids:
                if pid in base_games_by_id:
                    target_parent_id = pid
                    break

        if target_parent_id is not None:
            base_games_by_id[target_parent_id]["expansions"].append(exp_rec)
        else:
            unlinked_expansions.append(exp_rec)

    games_list = list(base_games_by_id.values())
    games_list.sort(key=lambda g: (g.get("rank_order", 9999), g.get("title", "").lower()))
    for g in games_list:
        g["expansions"].sort(key=lambda e: (e.get("year_published") or 9999, e.get("title", "").lower()))

    # Sync BGG preordered=1 items (excluding any already owned)
    preordered_xml = fetch_preordered_xml(session, username, refresh_cache=refresh_cache)
    preordered_items = parse_collection_xml(preordered_xml)
    preordered_ids = sorted(bid for bid in preordered_items.keys() if bid not in owned_set)
    preordered_things = fetch_things_xml(session, preordered_ids, refresh_cache=refresh_cache) if preordered_ids else {}
    existing_preordered_by_id = {
        int(p["bgg_id"]): p for p in existing_db.get("preordered", []) if "bgg_id" in p
    }
    preordered_list: list[dict[str, Any]] = []
    for bid in preordered_ids:
        el = preordered_things.get(bid)
        parsed = parse_thing_element(el) if el is not None else None
        col_item = preordered_items[bid]
        existing_p = existing_preordered_by_id.get(bid)
        img_url = (
            (parsed["image_url"] if parsed else "")
            or col_item.get("image_url")
            or col_item.get("thumbnail_url")
            or ""
        )
        is_exp = bool(parsed["is_expansion"]) if parsed else (col_item.get("subtype") == "boardgameexpansion")
        has_custom_image = bool(existing_p and existing_p.get("custom_image") and (IMAGES_DIR / f"{bid}.webp").exists())
        if not skip_images and not has_custom_image and img_url:
            try:
                if download_and_resize_image(
                    session,
                    bid,
                    img_url,
                    is_expansion=is_exp,
                    refresh_images=refresh_images,
                ):
                    images_downloaded += 1
            except Exception:
                pass

        rec = default_preordered_record(bid, (parsed["title"] if parsed else col_item.get("title", "")))
        if existing_p:
            rec.update(existing_p)
        ver_pubs = col_item.get("version_publishers") or []
        rec.update(
            {
                "bgg_id": bid,
                "title": (parsed["title"] if parsed else "") or col_item.get("title") or rec.get("title", ""),
                "year_published": (parsed["year_published"] if parsed else 0) or col_item.get("year_published") or rec.get("year_published", 0),
                "image": f"images/{bid}.webp",
                "is_expansion": is_exp,
                "min_players": parsed["min_players"] if parsed else rec.get("min_players", 0),
                "max_players": parsed["max_players"] if parsed else rec.get("max_players", 0),
                "min_playtime": parsed["min_playtime"] if parsed else rec.get("min_playtime", 0),
                "max_playtime": parsed["max_playtime"] if parsed else rec.get("max_playtime", 0),
                "playing_time": parsed["playing_time"] if parsed else rec.get("playing_time", 0),
                "bgg_rating": parsed["bgg_rating"] if parsed else rec.get("bgg_rating", 0.0),
                "weight": parsed["weight"] if parsed else rec.get("weight", 0.0),
                "mechanics": parsed["mechanics"] if parsed else rec.get("mechanics", []),
                "publishers": ver_pubs or (parsed["publishers"] if parsed else []) or rec.get("publishers", []),
                "designers": (parsed["designers"] if parsed else []) or rec.get("designers", []),
            }
        )
        preordered_list.append(rec)
    preordered_list.sort(key=lambda p: p.get("title", "").lower())

    new_db = {
        "meta": {
            **existing_db.get("meta", {}),
            "last_bgg_sync": utc_now_iso(),
        },
        "games": games_list,
        "unlinked_expansions": unlinked_expansions,
        "collections": existing_db.get("collections", []),
        "challenges": existing_db.get("challenges", []),
        "preordered": preordered_list,
    }
    save_games_db(new_db)
    mechanics_list = _update_mechanics(games_list)
    publishers_list = _update_publishers(games_list)
    designers_list = _update_designers(games_list)

    return {
        "username": username,
        "owned_items_fetched": len(owned_ids),
        "preordered_items": len(preordered_list),
        "base_games": len(games_list),
        "linked_expansions": sum(len(g["expansions"]) for g in games_list),
        "unlinked_expansions": len(unlinked_expansions),
        "new_items_added": new_items_count,
        "images_downloaded": images_downloaded,
        "mechanics_count": len(mechanics_list),
        "publishers_count": len(publishers_list),
        "designers_count": len(designers_list),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync BGG collection and download WebP covers.")
    parser.add_argument("--refresh-cache", action="store_true", help="Re-fetch raw XML from BGG")
    parser.add_argument("--refresh-images", action="store_true", help="Re-download & resize all WebP covers")
    parser.add_argument("--no-images", action="store_true", help="Skip downloading images")
    args = parser.parse_args()

    summary = sync_collection(
        refresh_cache=args.refresh_cache,
        refresh_images=args.refresh_images,
        skip_images=args.no_images,
    )
    print("BGG sync complete:")
    for key, value in summary.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
