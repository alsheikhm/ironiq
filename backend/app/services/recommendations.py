def calculate_recommended_weight(
    current_weight: float,
    rpe: float,
    increment: float = 5,
) -> float:
    if rpe <= 8:
        return min(10000, round(current_weight + increment, 1))

    if rpe <= 9:
        return round(current_weight, 1)

    return round(
        current_weight - increment if current_weight > increment else current_weight, 1
    )


def build_recommendation_reason(
    rpe: float,
) -> str:
    if rpe <= 8:
        return (
            "You completed the workout at a manageable RPE, "
            "so a small increase in weight is recommended."
        )

    if rpe <= 9:
        return (
            "The workout was challenging but manageable, "
            "so keeping the same weight is recommended."
        )

    return (
        "The workout was very difficult, so a small reduction "
        "in weight may help you complete the target reps."
    )
