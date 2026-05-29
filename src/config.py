EXCLUDED_ACTIVITY_IDS: frozenset[str] = frozenset({
    "mom_fit",
    "body_workout_shape_60",
    "dance_workout_60",
    "latin_mix_60",
    "pilates_60",
    "strength_technique_60",
    "strength_training_60",
    "tennis_60",
    "drawing_painting",
    "guitar",
    "photography",
    "theatre",
    "singer_songwriter",
    "vocals",
    "literature",
    "chess",
})

WEIGHT_KEYS: list[str] = [
    "social", "goal", "energy_type", "variety",
    "intensity", "strength", "fitness", "coordination", "flexibility",
    "contact", "opponent", "social_interaction", "tactical", "mental_calm",
]
