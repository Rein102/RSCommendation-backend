EXCLUDED_ACTIVITY_IDS: frozenset[str] = frozenset({
    # Meet & Play event formats
    "meet_and_play_beach_volleyball",
    "meet_and_play_basketball",
    "meet_and_play_volleyball",
    "meet_and_play_tennis",
    "beach_volleyball_meetplay",
    "volleyball_meetplay",
    "tennis_meetplay",
    # Internal competition event
    "internal_comp",
    # Assessment & advisory services
    "fms_test",
    "run_analysis",
    "nutrition_advice",
    "nutrition_advice_medical",
    # Generic cultural/coaching umbrella entries (not specific activities)
    "culture",
    "mental_sport",
    # One-off events
    "lecture",
    "performance",
    "workshop",
    "spinning_movie",
    "spinning_ftp",
})

WEIGHT_KEYS: list[str] = [
    "social", "goal", "energy_type", "variety",
    "intensity", "strength", "fitness", "coordination", "flexibility",
    "contact", "opponent", "social_interaction", "tactical", "mental_calm",
]
