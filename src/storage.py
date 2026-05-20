import json
import os
from pathlib import Path

_LOCAL_PATH = Path(__file__).resolve().parent.parent / "model_artifacts" / "historical_user_activities.json"
_GCS_BLOB = "model_artifacts/historical_user_activities.json"


def load_historical_activities() -> list[dict[str, float]]:
    """
    Load historical user activity profiles.

    Loads from Google Cloud Storage when the GCS_BUCKET_NAME environment variable
    is set (production / Cloud Run). Falls back to the local artifact file otherwise
    (local development).

    Returns a list of {activity_id: relative_frequency} dicts, one per
    historical user. Returns an empty list if the artifact does not exist yet.
    """
    bucket_name = os.getenv("GCS_BUCKET_NAME")
    if bucket_name:
        return _load_from_gcs(bucket_name)
    return _load_from_local()


def _load_from_gcs(bucket_name: str) -> list[dict[str, float]]:
    from google.cloud import storage  # imported lazily — not needed in local dev

    client = storage.Client()
    blob = client.bucket(bucket_name).blob(_GCS_BLOB)
    data: dict[str, dict[str, float]] = json.loads(blob.download_as_text(encoding="utf-8"))
    return list(data.values())


def _load_from_local() -> list[dict[str, float]]:
    if not _LOCAL_PATH.exists():
        return []
    with open(_LOCAL_PATH, encoding="utf-8") as f:
        data: dict[str, dict[str, float]] = json.load(f)
    return list(data.values())
