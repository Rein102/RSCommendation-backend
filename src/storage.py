import json
from pathlib import Path

_ARTIFACT_PATH = Path(__file__).resolve().parent.parent / "model_artifacts" / "historical_user_activities.json"


def load_historical_activities() -> list[dict[str, float]]:
    """
    Load historical user activity profiles from the local artifact file.

    Returns a list of {activity_id: relative_frequency} dicts, one per
    historical user. Returns an empty list if the artifact does not exist yet.
    """
    if not _ARTIFACT_PATH.exists():
        return []
    with open(_ARTIFACT_PATH, encoding="utf-8") as f:
        data: dict[str, dict[str, float]] = json.load(f)
    return list(data.values())
