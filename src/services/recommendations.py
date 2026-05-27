"""
Recommendation service.

1. Read the full user document from Firestore in one fetch.
2. Build the 14-dim feature vector.
3. Query the NN index for a larger candidate pool (k * 3 + already-rated count).
   The NN index uses Euclidean similarity (see src.ml.nearest_neighbor).
4. Exclude activities the user has already rated.
5. Re-rank remaining candidates using a soft category preference boost.
6. Return the top-k (activity_id, match_score) pairs.
"""

import random
from collections import defaultdict

from google.cloud.firestore import Client

from src.config import EXCLUDED_ACTIVITY_IDS, WEIGHT_KEYS
from src.ml.nearest_neighbor import NearestNeighborIndex
from src.models.user import CategoryPreferences
from src.services.user_vectors import DEFAULT_VALUE, get_user_data

CATEGORY_BOOST_ALPHA = 0.3
"""
Strength of the category preference boost on top of NN similarity.
    final_score = similarity + ALPHA * (cat_pref - 0.5)
At ALPHA=0.3, a maximally preferred category (1.0) adds +0.15;
a maximally disliked category (0.0) subtracts -0.15.

The boost drives ranking AND feeds into the displayed match score, so the
displayed score is always monotonic with the rank.
"""

MATCH_SCORE_INPUT_FLOOR = 0.65
MATCH_SCORE_INPUT_CEILING = 1.0
MATCH_SCORE_DISPLAY_FLOOR = 40
"""
Match score calibration.

The displayed match (0-100) is a linear rescale of `final_score`
(= NN similarity + category_boost) from
[MATCH_SCORE_INPUT_FLOOR, MATCH_SCORE_INPUT_CEILING] onto [0, 100], then
clamped to [MATCH_SCORE_DISPLAY_FLOOR, 100].

Why these numbers:
- The NN index uses Euclidean similarity (see src.ml.nearest_neighbor),
  which over 14-dim vectors in [0,1]^14 typically spreads top-K results
  across roughly [0.65, 0.95]. The input range [0.65, 1.0] maps that
  realistic band cleanly onto [0, 100].
- A perfect feature match (similarity = 1.0, no boost) displays as 100.
  A near-perfect match plus a maximally preferred category
  (final_score > 1.0) also displays as 100 — both qualify as "ideal
  match" territory.
- The 40 floor guarantees that even the least-similar item in a top-k
  list still reads as a reasonable match.
- Using `final_score` (not raw similarity) guarantees that a higher
  displayed score never ranks below a lower displayed score.
"""


def _to_match_score(final_score: float) -> int:
    raw = (final_score - MATCH_SCORE_INPUT_FLOOR) / (
        MATCH_SCORE_INPUT_CEILING - MATCH_SCORE_INPUT_FLOOR
    )
    pct = round(raw * 100)
    return max(MATCH_SCORE_DISPLAY_FLOOR, min(100, pct))


async def get_recommendations(
    uid: str,
    k: int,
    db: Client,
    nn_index: NearestNeighborIndex,
    activity_categories: dict[str, str],
) -> list[tuple[str, int]]:
    """
    Return the top-k recommended (activity_id, match_score) pairs for a user.

    Match scores are calibrated 0-100 values derived from the same `final_score`
    used for ranking (NN similarity + category preference boost), so the
    displayed score is always monotonic with the rank.

    Parameters
    ----------
    uid:
        Firebase user UID.
    k:
        Number of results to return.
    db:
        Firestore client.
    nn_index:
        Fitted nearest-neighbour index (built at startup).
    activity_categories:
        Mapping of activity doc_id -> category slug, built at startup.
        Used to look up each candidate's category without a Firestore read.

    Returns
    -------
    list[tuple[str, int]]
        Ordered list of (activity_id, match_score) pairs, best match first.
    """
    user_data = await get_user_data(db, uid)
    preferences = user_data.get("preferences", {})
    features_raw = preferences.get("features", {})
    categories_raw = preferences.get("categories", {})
    rated_ids: set[str] = set(user_data.get("activityRatings", {}).keys())

    feature_vector = [features_raw.get(key, DEFAULT_VALUE) for key in WEIGHT_KEYS]

    category_prefs = CategoryPreferences(**{
        k: categories_raw.get(k, DEFAULT_VALUE)
        for k in CategoryPreferences.model_fields
    })

    n_candidates = min(k * 3 + len(rated_ids), len(activity_categories))
    candidates: list[tuple[str, float]] = nn_index.query(
        feature_vector, k=n_candidates, return_distances=True
    )

    candidates = [(aid, sim) for aid, sim in candidates if aid not in rated_ids]

    scored: list[tuple[float, str]] = []
    for activity_id, similarity in candidates:
        category_slug = activity_categories.get(activity_id)
        cat_pref = category_prefs.get(category_slug) if category_slug else DEFAULT_VALUE
        final_score = similarity + CATEGORY_BOOST_ALPHA * (cat_pref - 0.5)
        scored.append((final_score, activity_id))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        (activity_id, _to_match_score(final_score))
        for final_score, activity_id in scored[:k]
    ]


async def get_collaborative_recommendations(
    uid: str,
    k: int,
    db: Client,
    historical_user_activities: list[dict[str, float]],
) -> list[str]:
    """
    Return the top-k collaborative activity IDs for a user.

    For every historical user profile, compute a relevance weight equal to the
    sum of frequencies for activities the current user has tried. Then aggregate
    the historical user's other activities, weighted by that relevance and the
    activity's frequency in their profile. Activities the user has already tried
    and explicitly excluded IDs are filtered out.
    """
    user_data = await get_user_data(db, uid)
    tried_activity_ids = set(user_data.get("activityRatings", {}).keys())

    activity_scores: dict[str, float] = defaultdict(float)

    for user_profile in historical_user_activities:
        relevance = sum(
            user_profile.get(activity_id, 0.0)
            for activity_id in tried_activity_ids
        )
        if relevance == 0.0:
            continue

        for activity_id, freq in user_profile.items():
            if activity_id in tried_activity_ids or activity_id in EXCLUDED_ACTIVITY_IDS:
                continue
            activity_scores[activity_id] += relevance * freq

    ranked = sorted(activity_scores, key=lambda a: activity_scores[a], reverse=True)
    return ranked[:k]


async def get_random_recommendations(
    uid: str,
    k: int,
    db: Client,
    activity_categories: dict[str, str],
) -> list[tuple[str, int]]:
    """
    Return k random (activity_id, match_score) pairs for a user study control group.

    Candidates exclude already-rated activities and EXCLUDED_ACTIVITY_IDS (the
    category cache is already built from the filtered set at startup, so we only
    need to subtract rated IDs). Scores are random integers in [40, 100] sorted
    descending so the response looks indistinguishable from a real one.
    """
    user_data = await get_user_data(db, uid)
    rated_ids: set[str] = set(user_data.get("activityRatings", {}).keys())

    candidates = [aid for aid in activity_categories if aid not in rated_ids]
    chosen = random.sample(candidates, min(k, len(candidates)))

    scores = sorted(
        [random.randint(MATCH_SCORE_DISPLAY_FLOOR, 100) for _ in chosen],
        reverse=True,
    )
    return list(zip(chosen, scores))


async def get_random_collaborative_recommendations(
    uid: str,
    k: int,
    db: Client,
    activity_categories: dict[str, str],
) -> list[str]:
    """
    Return k random activity IDs for a user study control group.

    Same filtering as the real collaborative endpoint: excludes already-rated
    activities and EXCLUDED_ACTIVITY_IDS.
    """
    user_data = await get_user_data(db, uid)
    rated_ids: set[str] = set(user_data.get("activityRatings", {}).keys())

    candidates = [aid for aid in activity_categories if aid not in rated_ids]
    return random.sample(candidates, min(k, len(candidates)))
