"""One-time / idempotent importer for bgg_import.csv -> data/games.json."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

from storage import (
    DEFAULT_CSV_PATH,
    default_expansion_record,
    default_game_record,
    load_games_db,
    save_games_db,
    utc_now_iso,
)


def _to_int(val: Any, default: int = 0) -> int:
    try:
        if val is None or str(val).strip() == "":
            return default
        return int(float(str(val).strip()))
    except (ValueError, TypeError):
        return default


def _to_float_1dp(val: Any, default: float = 0.0) -> float:
    try:
        if val is None or str(val).strip() == "":
            return default
        return round(float(str(val).strip()), 1)
    except (ValueError, TypeError):
        return default


def _parse_best_players(raw: str | None) -> list[int]:
    if not raw:
        return []
    result: list[int] = []
    for part in str(raw).split(","):
        part = part.strip().rstrip("+")
        if part.isdigit():
            num = int(part)
            if num not in result:
                result.append(num)
    return sorted(result)


def _derive_played(inv_location: str, numplays: int) -> bool:
    loc = inv_location.lower()
    if "opportunity" in loc:
        return False
    if "experience" in loc:
        return True
    return numplays > 0


def _extract_sleeve_info(private_comment: str) -> tuple[str, str]:
    if "sleeve" not in private_comment.lower():
        return "Unprotected", ""
    lines = [ln.strip() for ln in private_comment.splitlines() if "sleeve" in ln.lower()]
    sleeve_notes = "; ".join(lines) if lines else private_comment.strip()
    return "Fully Sleeved", sleeve_notes


def _flatten_existing(db: dict[str, Any]) -> dict[int, dict[str, Any]]:
    """Index all existing records (base games, nested expansions, unlinked expansions) by bgg_id."""
    by_id: dict[int, dict[str, Any]] = {}
    for g in db.get("games", []):
        bid = int(g["bgg_id"])
        by_id[bid] = g
        for exp in g.get("expansions", []):
            by_id[int(exp["bgg_id"])] = exp
    for exp in db.get("unlinked_expansions", []):
        by_id[int(exp["bgg_id"])] = exp
    return by_id


def import_bgg_csv(csv_path: Path | str = DEFAULT_CSV_PATH, force: bool = False) -> dict[str, Any]:
    """Parse bgg_import.csv and seed data/games.json."""
    csv_file = Path(csv_path)
    if not csv_file.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_file}")

    existing_db = load_games_db()
    existing_by_id = {} if force else _flatten_existing(existing_db)

    standalone_rows: list[dict[str, Any]] = []
    expansion_rows: list[dict[str, Any]] = []

    with csv_file.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            bgg_id = _to_int(row.get("objectid"), 0)
            if not bgg_id:
                continue
            itemtype = (row.get("itemtype") or "standalone").strip().lower()
            if itemtype == "expansion":
                expansion_rows.append(row)
            else:
                standalone_rows.append(row)

    games: list[dict[str, Any]] = []
    games_by_id: dict[int, dict[str, Any]] = {}
    sleeve_detected_count = 0

    for row in standalone_rows:
        bgg_id = _to_int(row.get("objectid"))
        title = (row.get("objectname") or row.get("originalname") or f"Game {bgg_id}").strip()
        inv_location = (row.get("invlocation") or "").strip()
        numplays = _to_int(row.get("numplays"), 0)
        private_comment = (row.get("privatecomment") or "").strip()
        sleeved_status, sleeve_notes = _extract_sleeve_info(private_comment)
        if sleeved_status == "Fully Sleeved":
            sleeve_detected_count += 1

        existing = existing_by_id.get(bgg_id)
        if existing and not force:
            rec = dict(default_game_record(bgg_id, title))
            rec.update(existing)
            # Fill metadata if empty
            if not rec.get("title"):
                rec["title"] = title
            if not rec.get("year_published"):
                rec["year_published"] = _to_int(row.get("yearpublished"), 0)
            if not rec.get("min_players"):
                rec["min_players"] = _to_int(row.get("minplayers"), 0)
            if not rec.get("max_players"):
                rec["max_players"] = _to_int(row.get("maxplayers"), 0)
            if not rec.get("best_players"):
                rec["best_players"] = _parse_best_players(row.get("bggbestplayers"))
            if not rec.get("min_playtime"):
                rec["min_playtime"] = _to_int(row.get("minplaytime"), 0)
            if not rec.get("max_playtime"):
                rec["max_playtime"] = _to_int(row.get("maxplaytime"), 0)
            if not rec.get("playing_time"):
                rec["playing_time"] = _to_int(row.get("playingtime"), 0)
            if not rec.get("bgg_rating"):
                rec["bgg_rating"] = _to_float_1dp(row.get("average"), 0.0)
            if not rec.get("weight"):
                rec["weight"] = _to_float_1dp(row.get("avgweight"), 0.0)
            if not rec.get("inv_location") and inv_location:
                rec["inv_location"] = inv_location
            if not rec.get("private_notes") and private_comment:
                rec["private_notes"] = private_comment
            if rec.get("sleeved") == "Unprotected" and sleeved_status != "Unprotected":
                rec["sleeved"] = sleeved_status
                rec["sleeve_notes"] = sleeve_notes
            rec["expansions"] = []
        else:
            rec = default_game_record(bgg_id, title)
            rec.update(
                {
                    "title": title,
                    "year_published": _to_int(row.get("yearpublished"), 0),
                    "min_players": _to_int(row.get("minplayers"), 0),
                    "max_players": _to_int(row.get("maxplayers"), 0),
                    "best_players": _parse_best_players(row.get("bggbestplayers")),
                    "min_playtime": _to_int(row.get("minplaytime"), 0),
                    "max_playtime": _to_int(row.get("maxplaytime"), 0),
                    "playing_time": _to_int(row.get("playingtime"), 0),
                    "bgg_rating": _to_float_1dp(row.get("average"), 0.0),
                    "weight": _to_float_1dp(row.get("avgweight"), 0.0),
                    "played": _derive_played(inv_location, numplays),
                    "inv_location": inv_location,
                    "private_notes": private_comment,
                    "sleeved": sleeved_status,
                    "sleeve_notes": sleeve_notes,
                    "in_bgg": True,
                }
            )
        games.append(rec)
        games_by_id[bgg_id] = rec

    # Sort base games by descending title length for prefix matching expansions
    title_candidates = sorted(
        [(g["bgg_id"], g["title"]) for g in games if g.get("title")],
        key=lambda item: len(item[1]),
        reverse=True,
    )

    unlinked_expansions: list[dict[str, Any]] = []
    linked_count = 0

    for row in expansion_rows:
        bgg_id = _to_int(row.get("objectid"))
        title = (row.get("objectname") or row.get("originalname") or f"Expansion {bgg_id}").strip()
        inv_location = (row.get("invlocation") or "").strip()
        private_comment = (row.get("privatecomment") or "").strip()
        sleeved_status, sleeve_notes = _extract_sleeve_info(private_comment)
        if sleeved_status == "Fully Sleeved":
            sleeve_detected_count += 1

        existing = existing_by_id.get(bgg_id)
        if existing and not force:
            exp_rec = dict(default_expansion_record(bgg_id, title))
            exp_rec.update(existing)
            if not exp_rec.get("title"):
                exp_rec["title"] = title
            if not exp_rec.get("year_published"):
                exp_rec["year_published"] = _to_int(row.get("yearpublished"), 0)
            if not exp_rec.get("inv_location") and inv_location:
                exp_rec["inv_location"] = inv_location
            if not exp_rec.get("private_notes") and private_comment:
                exp_rec["private_notes"] = private_comment
            if exp_rec.get("sleeved") == "Unprotected" and sleeved_status != "Unprotected":
                exp_rec["sleeved"] = sleeved_status
                exp_rec["sleeve_notes"] = sleeve_notes
        else:
            exp_rec = default_expansion_record(bgg_id, title)
            exp_rec.update(
                {
                    "title": title,
                    "year_published": _to_int(row.get("yearpublished"), 0),
                    "inv_location": inv_location,
                    "private_notes": private_comment,
                    "sleeved": sleeved_status,
                    "sleeve_notes": sleeve_notes,
                    "in_bgg": True,
                }
            )

        parent_id = exp_rec.get("parent_override_bgg_id")
        if parent_id and int(parent_id) in games_by_id:
            games_by_id[int(parent_id)]["expansions"].append(exp_rec)
            linked_count += 1
            continue

        # Best-effort prefix match until BGG XML sync resolves authoritative parent links
        matched_parent_id = None
        title_lower = title.lower()
        for cand_id, cand_title in title_candidates:
            prefix = cand_title.lower() + ":"
            prefix_dash = cand_title.lower() + " –"
            prefix_hyphen = cand_title.lower() + " -"
            if (
                title_lower.startswith(prefix)
                or title_lower.startswith(prefix_dash)
                or title_lower.startswith(prefix_hyphen)
            ):
                matched_parent_id = cand_id
                break

        if matched_parent_id and matched_parent_id in games_by_id:
            games_by_id[matched_parent_id]["expansions"].append(exp_rec)
            linked_count += 1
        else:
            unlinked_expansions.append(exp_rec)

    games.sort(key=lambda g: (g.get("rank_order", 9999), g.get("title", "").lower()))

    new_db = {
        "meta": {
            **existing_db.get("meta", {}),
            "last_csv_import": utc_now_iso(),
        },
        "games": games,
        "unlinked_expansions": unlinked_expansions,
    }
    save_games_db(new_db)

    summary = {
        "standalone_games": len(games),
        "total_expansions": len(expansion_rows),
        "linked_expansions": linked_count,
        "unlinked_expansions": len(unlinked_expansions),
        "sleeve_detected": sleeve_detected_count,
        "played_true": sum(1 for g in games if g.get("played")),
        "played_false": sum(1 for g in games if not g.get("played")),
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Import bgg_import.csv into data/games.json")
    parser.add_argument("--csv", default=str(DEFAULT_CSV_PATH), help="Path to CSV export")
    parser.add_argument("--force", action="store_true", help="Overwrite existing manual fields")
    args = parser.parse_args()

    summary = import_bgg_csv(Path(args.csv), force=args.force)
    print("CSV import complete:")
    for key, value in summary.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
