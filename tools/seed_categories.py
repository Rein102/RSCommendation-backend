"""
Seed the Firestore `categories` collection with the RSC activity categories.

Only categories that have at least one non-excluded activity are seeded.
Category documents that no longer have any activities are deleted from
Firestore to keep the data consistent.

Usage (from the backend repo root):
    python tools/seed_categories.py

Requires GCP Application Default Credentials:
    gcloud auth application-default login

Uses `set()` (not `create()`), so it is idempotent — safe to re-run.
Document IDs match the CategorySlug enum values (e.g. "team_sports").

Document schema
---------------
    slug    str            Category slug — matches the document ID
    nameEn  str            English display name
    nameNl  str            Dutch display name
    icon    str | None     Flutter Material icon name
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
from src.config import EXCLUDED_ACTIVITY_IDS
from src.firebase import get_app, get_db
from src.models.category import CategorySlug
from tools.seed_activities import ACTIVITIES

load_dotenv()

# (slug, nameEn, nameNl, icon)
CATEGORIES: list[tuple[CategorySlug, str, str, str | None]] = [
    (CategorySlug.team_sports,       "Team Sports",        "Teamsporten",          "groups"),
    (CategorySlug.racket_sports,     "Racket Sports",      "Racketsport",          "sports_tennis"),
    (CategorySlug.combat_sports,     "Combat Sports",      "Vechtsporten",         "sports_martial_arts"),
    (CategorySlug.dance,             "Dance",              "Dans",                 "music_note"),
    (CategorySlug.fitness_strength,  "Fitness & Strength", "Fitness & Kracht",     "fitness_center"),
    (CategorySlug.group_cardio,      "Group Cardio",       "Groepscardio",         "directions_bike"),
    (CategorySlug.mind_body,         "Mind & Body",        "Mind & Body",          "self_improvement"),
    (CategorySlug.individual_sports, "Individual Sports",  "Individuele sporten",  "directions_run"),
    (CategorySlug.outdoor_adventure, "Outdoor & Adventure","Buiten & Avontuur",    "landscape"),
    (CategorySlug.creative_cultural, "Creative & Cultural","Creatief & Cultureel", "palette"),
]


def _active_category_slugs() -> set[str]:
    """Return category slugs that have at least one non-excluded activity."""
    return {
        a["category"].value
        for a in ACTIVITIES
        if a["id"] not in EXCLUDED_ACTIVITY_IDS
    }


def seed() -> None:
    print("Initialising Firebase…")
    get_app()
    db = get_db()

    active_slugs = _active_category_slugs()
    all_slugs = {slug.value for slug, *_ in CATEGORIES}
    inactive_slugs = all_slugs - active_slugs

    collection = db.collection("categories")

    # ------------------------------------------------------------------
    # 1. Delete category documents that have no non-excluded activities
    # ------------------------------------------------------------------
    if inactive_slugs:
        del_batch = db.batch()
        for slug_val in sorted(inactive_slugs):
            del_batch.delete(collection.document(slug_val))
            print(f"  Queued delete (no activities): {slug_val}")
        del_batch.commit()
        print(f"  Deleted {len(inactive_slugs)} empty category documents.\n")

    # ------------------------------------------------------------------
    # 2. Seed active categories
    # ------------------------------------------------------------------
    batch = db.batch()
    seeded = 0

    for slug, name_en, name_nl, icon in CATEGORIES:
        if slug.value not in active_slugs:
            print(f"  Skipped (no activities): {slug.value}")
            continue

        data = {
            "slug":   slug.value,
            "nameEn": name_en,
            "nameNl": name_nl,
            "icon":   icon,
        }
        ref = collection.document(slug.value)
        batch.set(ref, data)
        seeded += 1
        print(f"  Queued: {slug.value}")

    batch.commit()
    print(f"Done — seeded {seeded} active categories, "
          f"skipped {len(inactive_slugs)} empty.")


if __name__ == "__main__":
    seed()
