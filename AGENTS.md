# AGENTS.md

## Stack

- Python 3.12, package manager: **`uv`** (lockfile: `uv.lock`)
- FastAPI + Uvicorn, Firebase Admin SDK, Firestore, scikit-learn, numpy

## Dependency management

- Always use `uv add` / `uv sync` — **never `pip install`**
- `.venv/` is managed by `uv`; Docker Compose mounts it as a named volume (don't reinstall inside the container)

## Dev commands

```bash
# Local (no Docker)
uvicorn main:app --reload --port 8000

# Full stack via Docker (preferred)
docker compose up

# After changing dependencies
docker compose up --build

# Seed Firestore (run once, idempotent)
python tools/seed_categories.py
python tools/seed_activities.py
```

## Environment setup

- Requires a `.env` file at the repo root (not committed — check with the team for required keys)
- Requires GCP Application Default Credentials at `~/.config/gcloud/application_default_credentials.json`
- Firebase project: `rscommendation-493408`
- `compose.yaml` mounts ADC and sets `GOOGLE_APPLICATION_CREDENTIALS` automatically for Docker runs

## Architecture

- **Entrypoint**: `main.py:app` — FastAPI instance; lifespan startup initialises Firebase, builds the NN index, and caches the activity→category map plus the activity-weights lookup
- **Auth**: all protected routes use `src/dependencies.py:get_current_user` — verifies Firebase Bearer tokens, raises HTTP 401 on failure
- **Routers**:
    - `src/routers/health.py` (public `GET /health`)
    - `src/routers/recommendations.py` (auth-protected `GET /recommendations`, `GET /recommendations/collaborative`)
    - `src/routers/derive_preferences.py` (auth-protected `POST /derive-preferences`)
- **Shared constants**: `src/config.py` — single source of truth for `EXCLUDED_ACTIVITY_IDS` (excluded from the NN index and collaborative results) and `WEIGHT_KEYS` (canonical 14-key feature order). Imported by `main.py`, `src/services/user_vectors.py`, `src/services/recommendations.py`, and the seed/training scripts.
- **ML index**: built at startup from Firestore `activities` collection (excluding `EXCLUDED_ACTIVITY_IDS`), stored at `app.state.nn_index`
- **Activity category cache**: `app.state.activity_categories: dict[str, str]` — maps activity doc_id → category slug, built at startup to avoid per-request Firestore reads during re-ranking
- **Activity weights cache**: `app.state.activity_weights: dict[str, dict[str, float]]` — maps activity doc_id → 14-key feature weights map. Consumed by the derive-preferences service to compute the rating-weighted feature average without re-fetching the activities collection.
- **Historical user profiles cache**: `app.state.historical_user_activities: list[dict[str, float]]` — each entry is one historical user's `{activity_id: relative_frequency}` map, loaded from `model_artifacts/historical_user_activities.json` at startup via `src/storage.py:load_historical_activities()`. Consumed by the `/recommendations/collaborative` endpoint. Regenerated offline via `python tools/build_historical_profiles.py` (requires the RSC network drive).
- **Models**: Pydantic schemas in `src/models/` — `category.py`, `user.py`, `recommendations.py`
- **Services**: business logic in `src/services/` — `user_vectors.py`, `recommendations.py`, `derive_preferences.py`

## Recommendation flow

1. Client sends `GET /recommendations?k=10` with a Firebase ID token
2. Backend extracts `uid` from the verified token
3. `src/services/recommendations.py:get_recommendations()`:
   a. Fetches `users/{uid}` from Firestore — reads `preferences.features` and `preferences.categories` in one call
   b. Builds 14-dim feature vector (missing keys default to 0.5)
   c. Queries the NN index for `k * 3 + |rated|` candidates with Euclidean similarity scores (see "Similarity metric" below)
   d. Excludes activities the user has already rated
   e. Re-ranks: `final_score = similarity + 0.3 * (category_pref - 0.5)`
   f. Computes a calibrated 0–100 `match_score` per result from `final_score` (see "Match score calibration" below)
   g. Returns top-k `(activity_id, match_score)` pairs
4. Response: `{ items: [ { item_id: "...", match_score: 0-100 }, ... ] }` — ordered best match first

### Similarity metric

The NN index uses **Euclidean** distance, normalized into a `[0, 1]`
similarity score: `similarity = 1 - euclidean_distance / sqrt(n_features)`.
Defined in `src/ml/nearest_neighbor.py`.

Euclidean (not cosine) because:
- Cosine measures only direction, ignoring magnitude. For bounded preference
  vectors in `[0, 1]^14`, two vectors like `[0.5, ..., 0.5]` (neutral) and
  `[0.9, ..., 0.9]` (intense on everything) have cosine = 1.0, but they're
  clearly not a good match — the user is neutral, the activity is intense.
- Cosine values over `[0, 1]^14` cluster tightly in `[0.85, 0.99]`, which
  saturates the display calibration ceiling. Euclidean similarity spreads
  top-K results across roughly `[0.65, 0.95]`, giving meaningful
  differentiation.

### Match score calibration

The displayed `match_score` is a linear rescale of the same `final_score`
used for ranking (similarity + category boost) from
`[0.65, 1.00] → [0, 100]`, then clamped to `[40, 100]`. Defined in
`src/services/recommendations.py` as `MATCH_SCORE_INPUT_FLOOR`,
`MATCH_SCORE_INPUT_CEILING`, and `MATCH_SCORE_DISPLAY_FLOOR`.

- Using `final_score` (not raw similarity) for the display guarantees that
  the displayed score is **monotonic with the rank** — a higher-ranked item
  never shows a lower number than a lower-ranked one.
- The input range `[0.65, 1.00]` matches the realistic top-K Euclidean
  similarity band, so the display naturally spans the full `0–100` range.
- A perfect feature match (similarity = 1.0, no boost) displays as 100. A
  near-perfect match in a strongly preferred category (`final_score > 1.0`)
  also clamps to 100 — both are "ideal match" territory.
- The 40 floor means even the least-similar item in a top-k list still reads
  as a reasonable match.

## Collaborative recommendation flow

1. Client sends `GET /recommendations/collaborative?k=10` with a Firebase ID token
2. Backend extracts `uid` from the verified token
3. `src/services/recommendations.py:get_collaborative_recommendations()`:
   a. Fetches `users/{uid}` from Firestore and reads `activityRatings`
   b. For each historical user profile in `app.state.historical_user_activities`,
      computes a relevance weight = Σ of historical user's frequencies for the
      activities this user has tried. Profiles with zero overlap are skipped.
   c. Aggregates the historical user's other activities, weighted by
      `relevance × activity_frequency`. Tried activities and `EXCLUDED_ACTIVITY_IDS`
      are filtered out of candidates.
   d. Sorts by aggregated score, takes top-k activity IDs.
4. Response: `{ item_ids: ["...", "...", ...] }` — ordered best match first.
   Unlike `GET /recommendations`, this endpoint returns plain IDs with no
   calibrated `match_score`; the aggregated relevance scores have no absolute
   meaning and would require a separate calibration to be user-facing.

The historical profiles are built offline by `python tools/build_historical_profiles.py`,
which reads delta CSV files from the RSC network drive and writes
`model_artifacts/historical_user_activities.json` (committed to the repo so
the backend can load it at startup without network access).

## Derive-preferences flow

1. Client sends `POST /derive-preferences` (no body) with a Firebase ID token
2. Backend extracts `uid` from the verified token
3. `src/services/derive_preferences.py:derive_preferences()`:
   a. Reads `users/{uid}` — gets `activityRatings`, current `preferences`, and `manualOverrides`
   b. Computes pure rating-weighted derivation:
      - For each of 14 feature keys: `Σ(norm_rating × activity_weight) / Σ(norm_rating)` (default 0.5)
      - For each of 10 category slugs (Bayesian-smoothed mean):
        `(Σ norm_rating + PRIOR_STRENGTH × 0.5) / (n_ratings + PRIOR_STRENGTH)`
        with `PRIOR_STRENGTH = 2.0`. Prevents a single rating from saturating
        the category to 1.0 (1× 5★ → 0.67, 10× 5★ → 0.92). Default 0.5 for
        unrated categories falls out of the formula naturally.
      - `norm_rating = rating / 5.0`
   c. Merges with manual overrides: for each key in `manualOverrides`, keeps the current value from `users/{uid}.preferences` instead of the derived one
   d. Writes merged result to `users/{uid}.preferences` (Firestore merge)
4. Response: `{ features: {...}, categories: {...} }` — the merged preferences

Used by Flutter after any change that affects ratings (onboarding finish,
adding/removing/re-rating an activity in Profile → Activities, or the "Reset
based on tried sports" button on Profile → Preferences).

## Firestore schema

### `activities/{doc_id}`

```
name:            str            English display name
nameNl:          str            Dutch name
extra:           str | None     Sub-variant label (e.g. "Basic", "Women", "60+"), null for base activities
category:        str            Category slug (e.g. "team_sports") — see CategorySlug enum
icon:            str | None     Flutter Material icon name
imageUrl:        str | None     Reserved for future photos; null for now
weights:         map            14 float keys (0.0–1.0):
    social, goal, energy_type, variety, intensity, strength, fitness,
    coordination, flexibility, contact, opponent, social_interaction,
    tactical, mental_calm
environment:     str            One of "indoor", "outdoor", "both"
groupType:       str            One of "solo", "partner", "group", "team"
description:     str            Official RSC English activity description
descriptionNl:   str            Official RSC Dutch activity description
facilities:      str | None     Facility/location details (EN)
facilitiesNl:    str | None     Facility/location details (NL)
equipment:       str | None     Equipment/clothing requirements (EN)
equipmentNl:     str | None     Equipment/clothing requirements (NL)
prerequisites:   str | None     Experience/skill prerequisites (EN)
prerequisitesNl: str | None     Experience/skill prerequisites (NL)
studentClub:     str | None     Associated student club name
studentClubUrl:  str | None     Student club URL
booking:         str | None     Booking/reservation info (EN)
bookingNl:       str | None     Booking/reservation info (NL)
sourceUrl:       str | None     RSC website URL for the activity
```

### `categories/{slug}`

```
slug:    str     Category slug (matches the document ID)
nameEn:  str     English display name
nameNl:  str     Dutch display name
icon:    str     Flutter Material icon name
```

### `users/{uid}`

Mostly written directly by the Flutter client via the Firebase SDK. The
`preferences` field is written by the backend's `POST /derive-preferences`
endpoint.

```
onboardingComplete:  bool
activityRatings:     map    activity_id → float rating (1.0–5.0)
                            Raw ratings the user has given activities.
                            Owned by Flutter.
preferences:                Derived + override-merged preference vector.
                            Owned by the backend (POST /derive-preferences).
    features:    map    14 float keys matching activity weight keys (0.0–1.0, default 0.5)
        social, goal, energy_type, variety, intensity, strength, fitness,
        coordination, flexibility, contact, opponent, social_interaction,
        tactical, mental_calm
    categories:  map    10 float keys matching category slugs (0.0–1.0, default 0.5)
        team_sports, racket_sports, combat_sports, dance, fitness_strength,
        group_cardio, mind_body, individual_sports, outdoor_adventure, creative_cultural
manualOverrides:     list[str]  Preference keys (mix of 14 feature keys + 10
                                category slugs) the user has manually adjusted.
                                The derive-preferences endpoint preserves the
                                existing value of these keys instead of
                                overwriting with the freshly-derived one.
                                Owned by Flutter. Missing → treated as empty.
```

## Category slugs

| Slug | English name |
|---|---|
| `team_sports` | Team Sports |
| `racket_sports` | Racket Sports |
| `combat_sports` | Combat Sports |
| `dance` | Dance |
| `fitness_strength` | Fitness & Strength |
| `group_cardio` | Group Cardio |
| `mind_body` | Mind & Body |
| `individual_sports` | Individual Sports |
| `outdoor_adventure` | Outdoor & Adventure |
| `creative_cultural` | Creative & Cultural |

## Excluded activity IDs

The following activity doc IDs are seeded into the Firestore `activities` collection
(so the Flutter app can look up their metadata) but are **excluded from the NN index**
at startup via `EXCLUDED_ACTIVITY_IDS` in `src/config.py`. They will never appear in
recommendation results.

- Meet & Play formats: `meet_and_play_beach_volleyball`, `meet_and_play_basketball`, `meet_and_play_volleyball`, `meet_and_play_tennis`, `beach_volleyball_meetplay`, `volleyball_meetplay`, `tennis_meetplay`
- Internal competition: `internal_comp`
- Assessment & advisory services: `fms_test`, `run_analysis`, `nutrition_advice`, `nutrition_advice_medical`
- Generic umbrella entries: `culture`, `mental_sport`
- One-off events: `lecture`, `performance`, `workshop`, `spinning_movie`, `spinning_ftp`

## Development philosophy

Structure for rapid scaling from the start. Place new code in the correct module boundary immediately:

| Code type | Location |
|---|---|
| Route handlers | `src/routers/` |
| Pydantic schemas | `src/models/` |
| Business logic / services | `src/services/` |
| ML utilities | `src/ml/` |
| Firebase / infra helpers | `src/` top-level |

Be pragmatic: introduce the right abstraction when it's clearly needed, not speculatively.

## Tooling — nothing configured yet

No lint, formatter, type-checker, or test runner is set up. Do not assume `pytest`, `ruff`, or `mypy` are available. No CI/CD (no `.github/workflows/`) and no pre-commit hooks — verify changes manually.
