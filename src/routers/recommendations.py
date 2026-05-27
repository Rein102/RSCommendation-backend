"""
Recommendations router.

GET /recommendations
    - Requires a valid Firebase ID token (Authorization: Bearer <token>)
    - Reads the authenticated user's preferences from Firestore
    - Returns the k nearest activity IDs, re-ranked by category preference
    - Optional query param `mode`: "personalized" (default) | "random"

GET /recommendations/collaborative
    - Requires a valid Firebase ID token (Authorization: Bearer <token>)
    - Reads the authenticated user's activity history from Firestore
    - Returns the k best activities based on similar historical users
    - Optional query param `mode`: "personalized" (default) | "random"
"""

from enum import Enum
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.dependencies import get_current_user
from src.ml.nearest_neighbor import NearestNeighborIndex
from src.models.recommendations import (
    CollaborativeRecommendationResponse,
    RecommendationItem,
    RecommendationResponse,
)
from src.services.recommendations import (
    get_collaborative_recommendations,
    get_random_collaborative_recommendations,
    get_random_recommendations,
    get_recommendations,
)


class RecommendationMode(str, Enum):
    personalized = "personalized"
    random = "random"

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("", response_model=RecommendationResponse)
async def recommendations(
    request: Request,
    k: int = Query(default=10, ge=1, le=50, description="Number of recommendations to return."),
    mode: RecommendationMode = Query(
        default=RecommendationMode.personalized,
        description="'personalized' (default) uses the ML pipeline; 'random' returns random activities with fake scores (user study control group).",
    ),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> RecommendationResponse:
    """
    Return the k best-matching activities for the authenticated user.

    Preferences are read from `users/{uid}` in Firestore:
    - `preferences.features`   — 14-dim feature vector for NN lookup
    - `preferences.categories` — 10-dim category preference for re-ranking

    The ML index is built once at startup from the `activities` collection.

    When `mode=random`, bypasses the ML pipeline and returns random activities
    with believable fake scores for user study control groups.
    """
    activity_categories: dict[str, str] = getattr(
        request.app.state, "activity_categories", {}
    )

    if mode == RecommendationMode.random:
        results = await get_random_recommendations(
            uid=current_user["uid"],
            k=k,
            db=request.app.state.db,
            activity_categories=activity_categories,
        )
    else:
        index: NearestNeighborIndex | None = getattr(request.app.state, "nn_index", None)

        if index is None or not index.is_fitted:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Recommendation index is not ready yet.",
            )

        results = await get_recommendations(
            uid=current_user["uid"],
            k=k,
            db=request.app.state.db,
            nn_index=index,
            activity_categories=activity_categories,
        )

    return RecommendationResponse(
        items=[
            RecommendationItem(item_id=item_id, match_score=match_score)
            for item_id, match_score in results
        ]
    )


@router.get("/collaborative", response_model=CollaborativeRecommendationResponse)
async def collaborative_recommendations(
    request: Request,
    k: int = Query(default=10, ge=1, le=50, description="Number of recommendations to return."),
    mode: RecommendationMode = Query(
        default=RecommendationMode.personalized,
        description="'personalized' (default) uses collaborative filtering; 'random' returns random activity IDs (user study control group).",
    ),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> CollaborativeRecommendationResponse:
    """
    Return the k best collaborative recommendations for the authenticated user.

    Activity history is read from `users/{uid}.activityRatings` in Firestore.
    Results are based on overlap with historical user profiles loaded at startup.

    When `mode=random`, bypasses collaborative filtering and returns random
    activity IDs for user study control groups.
    """
    activity_categories: dict[str, str] = getattr(
        request.app.state, "activity_categories", {}
    )

    if mode == RecommendationMode.random:
        item_ids = await get_random_collaborative_recommendations(
            uid=current_user["uid"],
            k=k,
            db=request.app.state.db,
            activity_categories=activity_categories,
        )
    else:
        historical_user_activities: list[dict[str, float]] = getattr(
            request.app.state, "historical_user_activities", []
        )

        item_ids = await get_collaborative_recommendations(
            uid=current_user["uid"],
            k=k,
            db=request.app.state.db,
            historical_user_activities=historical_user_activities,
        )

    return CollaborativeRecommendationResponse(item_ids=item_ids)
