"""
User data retrieval and vector construction.

Provides helpers to fetch user documents from Firestore and build the
14-dimensional feature vector from `preferences.features`, defaulting
missing keys to 0.5.
"""

from fastapi import HTTPException, status
from google.cloud.firestore import Client

from src.models.user import FeaturePreferences

# Canonical order of the 14 taxonomy feature keys — must match activity weights.
WEIGHT_KEYS: list[str] = [
    "social",
    "goal",
    "energy_type",
    "variety",
    "intensity",
    "strength",
    "fitness",
    "coordination",
    "flexibility",
    "contact",
    "opponent",
    "social_interaction",
    "tactical",
    "mental_calm",
]

DEFAULT_VALUE = 0.5


async def get_user_vector(db: Client, user_id: str) -> list[float]:
    """
    Fetch user feature preferences from Firestore and return a 14-dimensional vector.

    Reads from `users/{user_id}/preferences/features`. Any missing feature key
    defaults to 0.5 (neutral).

    Parameters
    ----------
    db:
        Firestore client instance.
    user_id:
        Firebase user UID.

    Returns
    -------
    list[float]
        14-dimensional vector in canonical WEIGHT_KEYS order.

    Raises
    ------
    HTTPException(404)
        If the user document does not exist.
    """
    user_doc = db.collection("users").document(user_id).get()

    if not user_doc.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found.",
        )

    user_data = user_doc.to_dict()
    preferences = user_data.get("preferences", {})
    features = preferences.get("features", {})

    return [features.get(key, DEFAULT_VALUE) for key in WEIGHT_KEYS]


async def get_user_data(db: Client, user_id: str) -> dict:
    """
    Fetch the full user document for a given UID.

    Returns the raw Firestore dict so callers can extract any field
    (e.g. `preferences`, `activityRatings`, `manualOverrides`).
    Raises HTTPException(404) if the user document does not exist.
    """
    user_doc = db.collection("users").document(user_id).get()

    if not user_doc.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found.",
        )

    return user_doc.to_dict()
