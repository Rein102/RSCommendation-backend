"""
RSCommendation Backend — FastAPI entry point.

Run locally (outside Docker):
    uvicorn main:app --reload --port 8000

Run via Docker Compose:
    docker compose up
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI

from src.config import EXCLUDED_ACTIVITY_IDS, WEIGHT_KEYS
from src.firebase import get_app, get_db
from src.ml.nearest_neighbor import build_index
from src.routers import derive_preferences, health, recommendations
from src.storage import load_historical_activities

load_dotenv()


# ---------------------------------------------------------------------------
# Lifespan: runs once on startup and once on shutdown
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # --- Startup ---

    # 1. Initialise Firebase / Firestore
    get_app()
    app.state.db = get_db()

    # 2. Stream all activity documents from Firestore.
    docs = list(app.state.db.collection("activities").stream())

    # 3. Filter: must have a weights map and must not be an excluded ID.
    valid_docs = [
        d for d in docs
        if d.to_dict().get("weights") and d.id not in EXCLUDED_ACTIVITY_IDS
    ]

    # 4. Build an in-memory category lookup: doc_id → category slug.
    #    Used at recommendation time to apply the category preference boost
    #    without additional Firestore reads.
    app.state.activity_categories: dict[str, str] = {
        d.id: d.to_dict()["category"]
        for d in valid_docs
        if d.to_dict().get("category")
    }

    # 4b. Derive the set of category slugs that actually have at least one
    #     non-excluded activity.  Used by derive-preferences to avoid writing
    #     preference values for empty categories.
    app.state.active_category_slugs: set[str] = set(
        app.state.activity_categories.values()
    )

    # 5. Build an in-memory activity-weights lookup: doc_id → {feature_key: float}.
    #    Used by the derive-preferences endpoint to compute the rating-weighted
    #    feature average without re-fetching the activities collection.
    app.state.activity_weights: dict[str, dict[str, float]] = {
        d.id: {k: float(d.to_dict()["weights"].get(k, 0.5)) for k in WEIGHT_KEYS}
        for d in valid_docs
    }

    # 6. Build the nearest-neighbour index from the valid activity vectors.
    if valid_docs:
        vectors = np.array(
            [
                [d.to_dict()["weights"].get(k, 0.5) for k in WEIGHT_KEYS]
                for d in valid_docs
            ],
            dtype=np.float32,
        )
        item_ids = [d.id for d in valid_docs]
        print(f"[startup] Loaded {len(item_ids)} activities into the NN index.")
    else:
        print("[startup] WARNING: No activities found in Firestore. Index not fitted.")
        vectors = np.empty((0, len(WEIGHT_KEYS)), dtype=np.float32)
        item_ids = []

    app.state.nn_index = build_index(vectors, item_ids)

    # 7. Load historical user activity profiles for collaborative recommendations.
    app.state.historical_user_activities = load_historical_activities()
    print(
        f"[startup] Loaded {len(app.state.historical_user_activities)} "
        "historical user profiles."
    )

    yield

    # --- Shutdown ---
    # Nothing to clean up for now.


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="RSCommendation API",
    description="Radboud Sport & Culture recommendation backend.",
    version="0.1.0",
    lifespan=lifespan,
)

# Routers
app.include_router(health.router)
app.include_router(recommendations.router)
app.include_router(derive_preferences.router)
