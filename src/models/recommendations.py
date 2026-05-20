"""
Recommendation request/response schemas.
"""

from pydantic import BaseModel, Field


class RecommendationItem(BaseModel):
    item_id: str
    match_score: int = Field(
        ...,
        ge=0,
        le=100,
        description=(
            "Calibrated 0-100 match between the user's preference vector "
            "and the activity's feature vector. 100 means a perfect feature match."
        ),
    )


class RecommendationResponse(BaseModel):
    items: list[RecommendationItem]


class CollaborativeRecommendationResponse(BaseModel):
    item_ids: list[str]
