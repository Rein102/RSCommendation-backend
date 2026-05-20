"""
Training script: build historical user activity profiles.

Reads all delta CSV files from the RSC network drive and writes
model_artifacts/historical_user_activities.json.

Usage (from the backend repo root):
    python tools/build_historical_profiles.py

Requires the RSC network drive to be mounted at:
    \\ru.nl\WrkGrp\STD-RSC-NML\Delta-datafiles

Rerun whenever the delta CSVs are updated or the activity catalogue
in tools/seed_activities.py changes.
"""

import csv
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from seed_activities import ACTIVITIES  # noqa: E402
from src.config import EXCLUDED_ACTIVITY_IDS  # noqa: E402

DELTA_ROOT = Path(r"\\ru.nl\WrkGrp\STD-RSC-NML\Delta-datafiles")
OUTPUT_PATH = REPO_ROOT / "model_artifacts" / "historical_user_activities.json"
MIN_SESSIONS = 10


def _build_name_to_id() -> dict[str, str]:
    """
    Map lowercase Dutch activity name -> Firestore doc ID.
    When multiple activities share the same nameNl, the one with extra=None wins.
    """
    # ACTIVITIES tuple: (doc_id, name_en, name_nl, extra, category, icon, scores)
    mapping: dict[str, str] = {}
    for doc_id, _, name_nl, extra, *_ in ACTIVITIES:
        key = name_nl.lower()
        if key not in mapping or extra is None:
            mapping[key] = doc_id
    return mapping


def _read_csv(path: Path) -> csv.DictReader:
    """Open a CSV, trying UTF-8-with-BOM first then cp1252."""
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            f = open(path, encoding=encoding, newline="")
            f.read(512)
            f.seek(0)
            return csv.DictReader(f)
        except UnicodeDecodeError:
            f.close()
    raise ValueError(f"Could not decode {path} with utf-8-sig or cp1252")


def build_profiles() -> None:
    name_to_id = _build_name_to_id()

    delta_dirs = sorted(DELTA_ROOT.glob("delta*"))
    if not delta_dirs:
        print(f"ERROR: No delta folders found under {DELTA_ROOT}", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(delta_dirs)} delta folders.")

    # klant_hash -> {activity_id: attendance count}
    user_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    for delta_dir in delta_dirs:
        csv_path = delta_dir / "delta_activiteit.csv"
        if not csv_path.exists():
            print(f"  WARNING: {delta_dir.name}: delta_activiteit.csv not found, skipping.")
            continue

        reader = _read_csv(csv_path)
        required = {"geprint", "klant_hash", "naam"}
        if not required.issubset(set(reader.fieldnames or [])):
            missing = required - set(reader.fieldnames or [])
            print(f"  WARNING: {delta_dir.name}: missing columns {missing}, skipping.")
            continue

        rows_loaded = 0
        for row in reader:
            if row.get("geprint") != "aanwezig":
                continue
            klant_hash = row.get("klant_hash", "").strip()
            name = row.get("naam", "").lower().strip()
            if not klant_hash or not name:
                continue
            doc_id = name_to_id.get(name)
            if doc_id is None or doc_id in EXCLUDED_ACTIVITY_IDS:
                continue
            user_counts[klant_hash][doc_id] += 1
            rows_loaded += 1

        print(f"  {delta_dir.name}: {rows_loaded} attendance rows.")

    print(f"\nAggregated {len(user_counts)} users before filtering.")

    profiles: dict[str, dict[str, float]] = {}
    for klant_hash, counts in user_counts.items():
        total = sum(counts.values())
        if total < MIN_SESSIONS:
            continue
        profiles[klant_hash] = {
            activity_id: round(count / total, 6)
            for activity_id, count in counts.items()
        }

    print(f"Retained {len(profiles)} users (>= {MIN_SESSIONS} sessions).")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(profiles, f)

    print(f"Written to {OUTPUT_PATH}")


if __name__ == "__main__":
    build_profiles()
