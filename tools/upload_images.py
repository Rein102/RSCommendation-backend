"""
Upload activity images to a public GCS bucket and update Firestore `imageUrl` fields.

Usage (from the backend repo root):
    uv run python tools/upload_images.py --flutter-root /path/to/RSCommendation

    # Preview without uploading:
    uv run python tools/upload_images.py --flutter-root /path/to/RSCommendation --dry-run

Requires:
    - GCP Application Default Credentials: gcloud auth application-default login
    - google-cloud-storage package (already in pyproject.toml)
    - GOOGLE_CLOUD_PROJECT env var set (via .env)

The script:
    1. Creates the public bucket if it doesn't exist.
    2. Reads the image mapping from the Flutter resolver file.
    3. For each activity that has both a local image AND a seeded Firestore document,
       uploads the image to gs://<project>-public/activity-images/<activity_id>.<ext>
    4. Updates the Firestore `activities/{id}` document with the public URL.

Idempotent — re-running overwrites existing images and URLs.
"""

import argparse
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv()

from google.cloud import storage as gcs
from google.cloud.storage import Bucket
from google.api_core.exceptions import Conflict
from src.config import EXCLUDED_ACTIVITY_IDS
from src.firebase import get_app, get_db


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BUCKET_LOCATION = "europe-west4"
STORAGE_PREFIX = "activity-images"


def _bucket_name(project: str) -> str:
    return f"{project}-public"


# ---------------------------------------------------------------------------
# Parse the Dart resolver file to extract the activity_id -> image_path map
# ---------------------------------------------------------------------------

def parse_resolver(flutter_root: Path) -> dict[str, Path]:
    """Read the Dart map literal and return {activity_id: absolute_image_path}."""
    resolver_path = flutter_root / "lib" / "shared" / "utils" / "activity_image_resolver.dart"
    if not resolver_path.exists():
        print(f"Error: resolver not found at {resolver_path}")
        sys.exit(1)

    text = resolver_path.read_text()
    pattern = re.compile(r"'([^']+)'\s*:\s*'([^']+)'")
    mapping: dict[str, Path] = {}
    for match in pattern.finditer(text):
        activity_id, relative_path = match.group(1), match.group(2)
        absolute_path = flutter_root / relative_path
        if absolute_path.exists():
            mapping[activity_id] = absolute_path
        else:
            print(f"  Warning: image file not found for {activity_id}: {absolute_path}")
    return mapping


# ---------------------------------------------------------------------------
# Bucket setup
# ---------------------------------------------------------------------------

def ensure_public_bucket(client: gcs.Client, bucket_name: str) -> Bucket:
    """Create the bucket if it doesn't exist and grant public read access."""
    try:
        bucket = client.create_bucket(bucket_name, location=BUCKET_LOCATION)
        print(f"Created bucket: {bucket_name}")
    except Conflict:
        bucket = client.get_bucket(bucket_name)
        print(f"Bucket already exists: {bucket_name}")

    # Enable uniform bucket-level access (required for IAM-only policies).
    bucket.iam_configuration.uniform_bucket_level_access_enabled = True
    bucket.patch()

    # Grant allUsers read access so images are publicly served.
    policy = bucket.get_iam_policy(requested_policy_version=3)
    binding = {"role": "roles/storage.objectViewer", "members": {"allUsers"}}
    if binding not in policy.bindings:
        policy.bindings.append(binding)
        bucket.set_iam_policy(policy)
        print("  Granted public read access (allUsers → objectViewer)")
    else:
        print("  Public read access already configured")

    return bucket


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------

def upload_images(flutter_root: Path, *, dry_run: bool = False) -> None:
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    if not project:
        print("Error: GOOGLE_CLOUD_PROJECT env var not set")
        sys.exit(1)

    bucket_name = _bucket_name(project)

    print(f"Flutter root:    {flutter_root}")
    print(f"Storage bucket:  {bucket_name}")
    print(f"Storage prefix:  {STORAGE_PREFIX}/")
    print()

    # Parse image mapping
    image_map = parse_resolver(flutter_root)
    print(f"Found {len(image_map)} activity-to-image mappings")

    # Get seeded activity IDs from Firestore
    print("Initialising Firebase…")
    get_app()
    db = get_db()
    activities_ref = db.collection("activities")
    seeded_ids = {doc.id for doc in activities_ref.list_documents()}
    print(f"Found {len(seeded_ids)} seeded activities in Firestore")

    # Filter to activities that exist in both, excluding EXCLUDED_ACTIVITY_IDS
    excluded = {aid for aid in image_map if aid in EXCLUDED_ACTIVITY_IDS}
    not_seeded = {aid for aid in image_map if aid not in seeded_ids and aid not in excluded}
    uploadable = {
        aid: path for aid, path in image_map.items()
        if aid in seeded_ids and aid not in EXCLUDED_ACTIVITY_IDS
    }
    print(f"Will upload {len(uploadable)} images")
    if excluded:
        print(f"  Skipped {len(excluded)} excluded: {sorted(excluded)}")
    if not_seeded:
        print(f"  Skipped {len(not_seeded)} not seeded: {sorted(not_seeded)}")
    print()

    if dry_run:
        print("DRY RUN — no uploads or Firestore writes.")
        for aid, path in sorted(uploadable.items()):
            ext = path.suffix
            url = f"https://storage.googleapis.com/{bucket_name}/{STORAGE_PREFIX}/{aid}{ext}"
            print(f"  {aid} → {url}")
        return

    # Create / verify the public bucket
    client = gcs.Client(project=project)
    bucket = ensure_public_bucket(client, bucket_name)
    print()

    # Upload images and update Firestore
    batch = db.batch()
    batch_count = 0

    for i, (activity_id, image_path) in enumerate(sorted(uploadable.items()), 1):
        ext = image_path.suffix  # .jpg or .png
        blob_name = f"{STORAGE_PREFIX}/{activity_id}{ext}"
        content_type = "image/jpeg" if ext == ".jpg" else "image/png"

        blob = bucket.blob(blob_name)
        blob.cache_control = "public, max-age=86400"
        blob.upload_from_filename(str(image_path), content_type=content_type)

        public_url = f"https://storage.googleapis.com/{bucket_name}/{blob_name}"

        # Update Firestore
        doc_ref = activities_ref.document(activity_id)
        batch.update(doc_ref, {"imageUrl": public_url})
        batch_count += 1

        print(f"  [{i}/{len(uploadable)}] {activity_id} → {public_url}")

        # Firestore batches are limited to 500 operations
        if batch_count == 499:
            batch.commit()
            batch = db.batch()
            batch_count = 0

    if batch_count > 0:
        batch.commit()

    print()
    print(f"Done — uploaded {len(uploadable)} images and updated Firestore.")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Upload activity images to a public GCS bucket and update Firestore.",
    )
    parser.add_argument(
        "--flutter-root",
        type=Path,
        required=True,
        help="Path to the Flutter project root (e.g. /Users/robert/Code/RSCommendation)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be done without uploading or writing to Firestore",
    )
    args = parser.parse_args()

    if not args.flutter_root.is_dir():
        print(f"Error: {args.flutter_root} is not a directory")
        sys.exit(1)

    upload_images(args.flutter_root, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
