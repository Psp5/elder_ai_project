from flask import Flask, render_template, Response, request
from exercise_rules import EXERCISES
from video_library import VIDEO_LIBRARY
from angle_calculator import calculate_angle
from session_tracker import SessionTracker
from report_generator import generate_report

import cv2
import time
import os

app = Flask(__name__)

# --------------------------------
# GLOBAL VARIABLES
# --------------------------------

camera = None          # ← NOT opened here anymore
detector = None
tracker = SessionTracker("exercise")
session_start_time = time.time()

# --------------------------------
# LAZY INIT HELPERS
# --------------------------------

def get_camera():
    global camera
    # Re-open if None OR if camera was opened but is no longer working
    if camera is None or not camera.isOpened():
        if camera is not None:
            camera.release()        # release the broken one first
        camera = cv2.VideoCapture(0)
        if not camera.isOpened():
            print("❌  Could not open camera on index 0, trying index 1...")
            camera = cv2.VideoCapture(1)
    return camera

def get_detector():
    global detector
    if detector is None:
        from pose_detector import PoseDetector
        detector = PoseDetector()
    return detector

# --------------------------------
# HOME PAGE
# --------------------------------

@app.route('/')
def home():
    return render_template("index.html")

# --------------------------------
# EXERCISE PAGE
# --------------------------------

@app.route('/exercise')
def exercise():
    return render_template(
        "exercise.html",
        exercises=EXERCISES
    )

# --------------------------------
# START PAGE
# --------------------------------

@app.route('/start/<exercise_id>')
def start_exercise(exercise_id):
    global tracker, session_start_time

    exercise = EXERCISES.get(exercise_id)
    exercise["id"] = exercise_id

    tracker = SessionTracker(exercise_id)
    session_start_time = time.time()

    videos = VIDEO_LIBRARY.get(exercise_id, [])

    return render_template(
        "start.html",
        exercise=exercise,
        videos=videos
    )

# --------------------------------
# CAMERA PAGE
# --------------------------------

@app.route('/camera')
def camera_page():
    selected_video = request.args.get("video_url")
    exercise_id = request.args.get("exercise")

    video_id = ""

    if "watch?v=" in selected_video:
        video_id = selected_video.split("watch?v=")[1]
    elif "youtu.be/" in selected_video:
        video_id = selected_video.split("youtu.be/")[1]

    video_id = video_id.split("?")[0].split("&")[0]

    embed_url = f"https://www.youtube.com/embed/{video_id}"

    return render_template(
        "camera.html",
        embed_url=embed_url,
        exercise_id=exercise_id
    )

# --------------------------------
# GENERATE CAMERA FRAMES
# --------------------------------

def generate_frames(exercise_id):
    global tracker

    exercise = EXERCISES.get(exercise_id)
    ideal_range = exercise.get("ideal_range", (60, 120))
    points = exercise.get("points", (11, 13, 15))
    p1, p2, p3 = points

    stage = {"value": None}

    det = get_detector()
    cam = get_camera()          # get once outside the loop

    if not cam.isOpened():
        # Yield a blank error frame so the browser shows something
        print("❌  Camera could not be opened for streaming.")
        return

    while True:
        success, frame = cam.read()

        if not success:
            # Camera dropped — try to reconnect once
            print("⚠️  Camera read failed, attempting reconnect...")
            cam.release()
            time.sleep(0.5)
            cam = get_camera()
            if not cam.isOpened():
                print("❌  Reconnect failed.")
                break
            continue

        frame = det.find_pose(frame, draw=True)
        landmarks = det.get_landmarks(frame)

        if all(k in landmarks for k in [p1, p2, p3]):

            angle = calculate_angle(
                landmarks[p1],
                landmarks[p2],
                landmarks[p3]
            )

            cv2.putText(
                frame,
                f"Angle: {int(angle)}",
                (20, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1, (0, 255, 0), 2
            )

            cv2.putText(
                frame,
                f"Exercise: {exercise['name']}",
                (20, 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8, (255, 255, 0), 2
            )

            low, high = ideal_range
            mid = (low + high) / 2

            if low <= angle <= high:
                status = "GOOD FORM"
                color = (0, 255, 0)
            elif angle < low:
                status = "GO HIGHER"
                color = (0, 165, 255)
            else:
                status = "TOO HIGH"
                color = (0, 0, 255)

            cv2.putText(
                frame,
                f"Form: {status}",
                (20, 150),
                cv2.FONT_HERSHEY_SIMPLEX,
                1, color, 3
            )

            if angle < low:
                stage["value"] = "down"

            if angle >= mid and stage["value"] == "down":
                stage["value"] = "up"
                tracker.reps += 1

        cv2.putText(
            frame,
            f"Reps: {tracker.reps}",
            (20, 220),
            cv2.FONT_HERSHEY_SIMPLEX,
            1, (255, 0, 0), 3
        )

        ret, buffer = cv2.imencode('.jpg', frame)
        if not ret:
            continue

        frame_bytes = buffer.tobytes()

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' +
            frame_bytes +
            b'\r\n'
        )

# --------------------------------
# VIDEO FEED
# --------------------------------

@app.route('/video')
def video():
    exercise_id = request.args.get("exercise")
    return Response(
        generate_frames(exercise_id),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

# --------------------------------
# STOP PAGE
# --------------------------------

@app.route('/stop')
def stop_exercise():
    global tracker, session_start_time, camera

    # Release camera cleanly when session ends
    if camera is not None and camera.isOpened():
        camera.release()
        camera = None

    duration = int(time.time() - session_start_time)

    os.makedirs("static/reports", exist_ok=True)

    report_path = "static/reports/exercise_report.pdf"

    summary = {
        "exercise":      tracker.exercise_name,
        "reps":          tracker.reps,
        "avg_accuracy":  0,
        "duration_sec":  duration,
        "frame_results": tracker.frame_results
    }

    generate_report(summary, filename=report_path)

    return render_template(
        "stop.html",
        reps=tracker.reps,
        duration=duration,
        report_file="reports/exercise_report.pdf"
    )

# --------------------------------
# RUN APP
# --------------------------------

if __name__ == "__main__":
    app.run(debug=True, threaded=True)