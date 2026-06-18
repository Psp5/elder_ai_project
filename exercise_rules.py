EXERCISES = {
    "1": {
        "key": "1",
        "name": "Knee Raise",
        "description": "Lift your knee up to 90 degrees",
        "label": "Knee Angle",
        "points": (23, 25, 27),
        "ideal_range": (80, 100),
    },
    "2": {
        "key": "2",
        "name": "Arm Raise",
        "description": "Raise your arm fully to shoulder height",
        "label": "Shoulder Angle",
        "points": (11, 13, 15),
        "ideal_range": (160, 180),
    },
    "3": {
        "key": "3",
        "name": "Seated Leg Extension",
        "description": "Extend your leg fully from seated position",
        "label": "Knee Angle",
        "points": (24, 26, 28),
        "ideal_range": (160, 180),
    },
    "4": {
        "key": "4",
        "name": "Shoulder Roll",
        "description": "Roll your shoulders forward and backward",
        "label": "Shoulder Angle",
        "points": (11, 13, 15),
        "ideal_range": (150, 180),
    },
    "5": {
        "key": "5",
        "name": "Seated March",
        "description": "March in place while seated, lifting knees alternately",
        "label": "Hip Angle",
        "points": (23, 25, 27),
        "ideal_range": (70, 100),
    },
}


def check_accuracy(angle, ideal_range):
    low, high = ideal_range
    if low <= angle <= high:
        return "correct", 100
    else:
        error = min(abs(angle - low), abs(angle - high))
        accuracy = max(0, 100 - error * 2)
        return "incorrect", round(accuracy)