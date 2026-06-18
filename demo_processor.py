import cv2
import json
import os
from pose_detector import PoseDetector
from angle_calculator import calculate_angle
from exercise_rules import EXERCISES

def process_demo_video(exercise_name, video_path, save_folder="data"):
    os.makedirs(save_folder, exist_ok=True)
    json_path = os.path.join(save_folder, f"{exercise_name}_angles.json")

    if os.path.exists(json_path):
        print(f"✅ Demo angles already processed: {json_path}")
        return json_path

    exercise = EXERCISES[exercise_name]
    p1, p2, p3 = exercise["points"]

    detector = PoseDetector()
    cap = cv2.VideoCapture(video_path)
    angles = []
    frame_idx = 0

    print(f"⚙️  Processing demo video for '{exercise_name}'...")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        detector.find_pose(frame, draw=False)
        landmarks = detector.get_landmarks(frame)

        if all(k in landmarks for k in [p1, p2, p3]):
            angle = calculate_angle(landmarks[p1], landmarks[p2], landmarks[p3])
        else:
            angle = None

        angles.append({"frame": frame_idx, "angle": angle})
        frame_idx += 1

    cap.release()

    with open(json_path, "w") as f:
        json.dump({"exercise": exercise_name, "total_frames": frame_idx, "angles": angles}, f, indent=2)

    print(f"✅ Demo angles saved: {json_path} ({frame_idx} frames)")
    return json_path