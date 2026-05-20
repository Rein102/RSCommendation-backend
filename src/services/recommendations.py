"""
Recommendation service.

1. Read the full user document from Firestore in one fetch.
2. Build the 14-dim feature vector.
3. Query the NN index for a larger candidate pool (k * 3 + already-rated count).
4. Exclude activities the user has already rated.
5. Re-rank remaining candidates using a soft category preference boost.
6. Return the top-k activity IDs.
"""

from collections import defaultdict

from google.cloud.firestore import Client

from src.config import EXCLUDED_ACTIVITY_IDS
from src.ml.nearest_neighbor import NearestNeighborIndex
from src.models.user import CategoryPreferences
from src.services.user_vectors import DEFAULT_VALUE, WEIGHT_KEYS, get_user_data

# How strongly category preference bends the NN ranking.
# Score = cosine_similarity + ALPHA * (cat_pref - 0.5)
# At ALPHA=0.3 a maximally preferred category (1.0) adds +0.15,
# a maximally disliked category (0.0) subtracts -0.15.
CATEGORY_BOOST_ALPHA = 0.3


async def get_recommendations(
    uid: str,
    k: int,
    db: Client,
    nn_index: NearestNeighborIndex,
    activity_categories: dict[str, str],
) -> list[str]:
    """
    Return the top-k recommended activity IDs for a user.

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
        Mapping of activity doc_id → category slug, built at startup.
        Used to look up each candidate's category without a Firestore read.

    Returns
    -------
    list[str]
        Ordered list of activity document IDs, best match first.
    """
    # 1. Fetch the full user document once.
    user_data = await get_user_data(db, uid)
    preferences = user_data.get("preferences", {})
    features_raw = preferences.get("features", {})
    categories_raw = preferences.get("categories", {})
    rated_ids: set[str] = set(user_data.get("activityRatings", {}).keys())

    # 2. Build the 14-dim feature vector (missing keys → 0.5).
    feature_vector = [features_raw.get(key, DEFAULT_VALUE) for key in WEIGHT_KEYS]

    # 3. Parse category preferences; fall back to neutral defaults.
    category_prefs = CategoryPreferences(**{
        k: categories_raw.get(k, DEFAULT_VALUE)
        for k in CategoryPreferences.model_fields
    })

    # 4. Query NN index for k*3 candidates, expanded to cover rated activities
    #    that will be filtered out so we still have enough results after exclusion.
    n_candidates = min(k * 3 + len(rated_ids), len(activity_categories))
    candidates: list[tuple[str, float]] = nn_index.query(
        feature_vector, k=n_candidates, return_distances=True
    )

    # 5. Exclude activities the user has already rated (i.e. already tried).
    candidates = [(aid, sim) for aid, sim in candidates if aid not in rated_ids]

    # 6. Re-rank: cosine_similarity + alpha * (cat_pref - 0.5)
    scored: list[tuple[float, str]] = []
    for activity_id, similarity in candidates:
        category_slug = activity_categories.get(activity_id)
        cat_pref = category_prefs.get(category_slug) if category_slug else DEFAULT_VALUE
        final_score = similarity + CATEGORY_BOOST_ALPHA * (cat_pref - 0.5)
        scored.append((final_score, activity_id))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [activity_id for _, activity_id in scored[:k]]


async def get_collaborative_recommendations(
    uid: str,
    k: int,
    db: Client,
    historical_user_activities: list[dict[str, float]],
) -> list[str]:
    """
    Return the top-k collaborative recommendations for a user.

    Finds historical users with overlapping activity history and surfaces
    activities they attended that this user has not tried yet.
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
