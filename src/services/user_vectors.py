"""
User data retrieval from Firestore.
"""

from fastapi import HTTPException, status
from google.cloud.firestore import Client

from src.config import WEIGHT_KEYS

DEFAULT_VALUE = 0.5


async def get_user_full_data(db: Client, uid: str) -> dict:
    """
    Fetch the full user document from Firestore.
    Raises HTTPException(404) if the document does not exist.
    """
    user_doc = db.collection("users").document(uid).get()
    if not user_doc.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {uid} not found.",
        )
    return user_doc.to_dict()


async def get_user_preferences_raw(db: Client, uid: str) -> dict:
    """Return the `preferences` sub-map for a user."""
    data = await get_user_full_data(db, uid)
    return data.get("preferences", {})
