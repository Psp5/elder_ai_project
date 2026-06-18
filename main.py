import cv2
import numpy as np
import sys
import yt_dlp

from pose_detector    import PoseDetector
from angle_calculator import calculate_angle
from exercise_rules   import EXERCISES
from session_tracker  import SessionTracker
from report_generator import generate_report
from video_library    import VIDEO_LIBRARY


# ──────────────────────────────────────────────────────
# 1. EXERCISE MENU
# ──────────────────────────────────────────────────────
def show_exercise_menu():
    print("\n" + "=" * 52)
    print("      ELDERLY EXERCISE MONITORING SYSTEM")
    print("=" * 52)
    print("  Select an exercise:\n")
    for key, ex in EXERCISES.items():
        print(f"  [{key}]  {ex['name']}")
        print(f"        {ex['description']}\n")
    print("=" * 52)
    while True:
        choice = input("  Enter exercise number (1-5): ").strip()
        if choice in EXERCISES:
            return EXERCISES[choice]
        print("  ❌  Invalid choice. Please enter a number from 1 to 5.")


# ──────────────────────────────────────────────────────
# 2. VIDEO SELECTION MENU  (uses local VIDEO_LIBRARY)
# ──────────────────────────────────────────────────────
def show_video_menu(exercise):
    videos = VIDEO_LIBRARY.get(exercise["key"], [])

    if not videos:
        print("\n  ❌  No videos found for this exercise.")
        sys.exit(1)

    print(f"\n  {'=' * 52}")
    print(f"  Videos for: {exercise['name']}")
    print(f"  {'=' * 52}")
    for i, v in enumerate(videos, 1):
        print(f"  [{i}]  {v['title']}")
    print(f"  {'=' * 52}")

    while True:
        choice = input(f"  Select video (1-{len(videos)}): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(videos):
            return videos[int(choice) - 1]["url"]
        print(f"  ❌  Enter a number between 1 and {len(videos)}.")


# ──────────────────────────────────────────────────────
# 3. GET DIRECT STREAM URL VIA YT-DLP
# ──────────────────────────────────────────────────────
def get_stream_url(youtube_url):
    print("\n  ⏳  Connecting to video stream...")

    # Try browser cookies first (Chrome → Edge → Firefox → none)
    cookie_options = [

        {"cookiefile": r"C:\Users\Prithvi\Desktop\elder_ai_project2\www.youtube.com_cookies.txt"},

        {"cookiesfrombrowser": ("chrome",)},

        {},

    ]

    last_error = None
    for cookie_opt in cookie_options:
        browser = cookie_opt.get("cookiesfrombrowser", ("no cookies",))[0]
        try:
            ydl_opts = {
                "format":      "best[ext=mp4]/best",
                "quiet":       True,
                "no_warnings": True,
                **cookie_opt,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(youtube_url, download=False)
                title = info.get("title", "Unknown")
                print(f"  ✅  Connected: {title}")
                return info["url"]
        except Exception as e:
            last_error = e
            print(f"  ⚠️   Attempt with {browser} failed, trying next...")
            continue

    # All attempts failed
    print(f"\n  ❌  Could not connect to video stream.")
    print(f"  Error: {last_error}")
    print()
    print("  Possible fixes:")
    print("  1. Open Chrome/Edge and log in to YouTube, then close the browser")
    print("     and run this script again.")
    print("  2. Try a different video number.")
    print("  3. Check your internet connection.")
    print()
    ans = input("  Would you like to try a different video? (y/n): ").strip().lower()
    if ans == "y":
        return None   # caller will retry
    sys.exit(1)


# ──────────────────────────────────────────────────────
# 4. GET ANGLE FROM A SINGLE FRAME
# ──────────────────────────────────────────────────────
def get_angle_from_frame(frame, points, detector):
    p1, p2, p3 = points
    detector.find_pose(frame, draw=False)
    landmarks = detector.get_landmarks(frame)
    if all(k in landmarks for k in [p1, p2, p3]):
        return calculate_angle(landmarks[p1], landmarks[p2], landmarks[p3])
    return None


# ──────────────────────────────────────────────────────
# 5. DRAW TEXT OVERLAY ON FRAME
# ──────────────────────────────────────────────────────
def draw_overlay(frame, lines, start_y=40):
    for i, (text, color) in enumerate(lines):
        cv2.putText(
            frame, text,
            (15, start_y + i * 38),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.72, color, 2,
        )


# ──────────────────────────────────────────────────────
# 6. MAIN
# ──────────────────────────────────────────────────────
def main():

    # ── Step 1: Select exercise ─────────────────────
    exercise  = show_exercise_menu()
    ex_name   = exercise["key"]
    ex_points = exercise["points"]
    ex_label  = exercise["label"]

    # ── Step 2: Select video (retry loop) ───────────
    stream_url = None
    while stream_url is None:
        youtube_url = show_video_menu(exercise)
        stream_url  = get_stream_url(youtube_url)

    # ── Step 3: Open webcam ─────────────────────────
    webcam = cv2.VideoCapture(0)
    if not webcam.isOpened():
        print("\n  ❌  Cannot open webcam. Make sure it is connected.")
        sys.exit(1)

    # ── Step 4: Open demo video stream ──────────────
    demo_cap = cv2.VideoCapture(stream_url)
    if not demo_cap.isOpened():
        print("\n  ❌  Cannot open video stream. Check your internet connection.")
        webcam.release()
        sys.exit(1)

    # ── Step 5: Setup detectors and tracker ─────────
    user_detector = PoseDetector()
    demo_detector = PoseDetector()
    tracker       = SessionTracker(ex_name)

    # ── Step 6: Display dimensions ──────────────────
    DISPLAY_H = 480
    demo_w    = int(demo_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    demo_h    = int(demo_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    DISPLAY_W = int(demo_w * DISPLAY_H / demo_h) if demo_h > 0 else 640

    print(f"\n  {'=' * 52}")
    print(f"  🎥  Starting: {exercise['name']}")
    print(f"  Press  Q  to stop and generate your PDF report")
    print(f"  {'=' * 52}\n")

    frame_count     = 0
    last_demo_angle = None

    # ── Step 7: Main loop ────────────────────────────
    while webcam.isOpened():

        ret_u, user_frame = webcam.read()
        if not ret_u:
            print("  ⚠️   Webcam read failed.")
            break

        ret_d, demo_frame = demo_cap.read()
        if not ret_d:
            # Loop demo video back to beginning
            demo_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret_d, demo_frame = demo_cap.read()
            if not ret_d:
                print("  ⚠️   Demo video stream ended.")
                break

        frame_count += 1

        # ── Process user pose ──────────────────────
        user_frame  = user_detector.find_pose(user_frame, draw=True)
        u_landmarks = user_detector.get_landmarks(user_frame)
        p1, p2, p3  = ex_points

        user_angle = None
        if all(k in u_landmarks for k in [p1, p2, p3]):
            user_angle = calculate_angle(
                u_landmarks[p1], u_landmarks[p2], u_landmarks[p3]
            )

        # ── Get demo angle every 3 frames ────────────
        if frame_count % 3 == 0:
            demo_angle = get_angle_from_frame(
                demo_frame.copy(), ex_points, demo_detector
            )
            if demo_angle is not None:
                last_demo_angle = demo_angle

        demo_angle = last_demo_angle

        # ── Compare and track ─────────────────────
        accuracy, status = None, "---"
        if user_angle is not None and demo_angle is not None:
            accuracy, status = tracker.update(user_angle, demo_angle)

        # ── Resize frames ────────────────────────
        user_resized = cv2.resize(user_frame,  (DISPLAY_W, DISPLAY_H))
        demo_resized = cv2.resize(demo_frame,  (DISPLAY_W, DISPLAY_H))

        s_color = (0, 220, 0) if status == "correct" else (0, 80, 230)

        # ── Overlay on USER frame ─────────────────
        draw_overlay(user_resized, [
            (f"{ex_label}: {user_angle if user_angle is not None else '---'}",
             (255, 255, 255)),
            (f"Demo Angle:  {demo_angle if demo_angle is not None else '---'}",
             (255, 210, 0)),
            (f"Accuracy:    {str(accuracy) + '%' if accuracy is not None else '---'}",
             s_color),
            (f"Reps:        {tracker.reps}",
             (255, 255, 255)),
            (f"Status:      {status.upper()}",
             s_color),
        ])

        # ── Labels ──────────────────────────────
        cv2.putText(demo_resized, "DEMO",
                    (15, 35), cv2.FONT_HERSHEY_SIMPLEX,
                    1.0, (255, 210, 0), 2)
        cv2.putText(user_resized, "YOU",
                    (15, DISPLAY_H - 20), cv2.FONT_HERSHEY_SIMPLEX,
                    1.0, (0, 220, 0), 2)
        cv2.putText(demo_resized, exercise["name"],
                    (15, DISPLAY_H - 20), cv2.FONT_HERSHEY_SIMPLEX,
                    0.65, (255, 255, 255), 2)

        # ── Combine side by side ──────────────────
        divider  = np.ones((DISPLAY_H, 4, 3), dtype="uint8") * 255
        combined = cv2.hconcat([demo_resized, divider, user_resized])

        win_title = (f"{exercise['name']}  |  "
                     f"Reps: {tracker.reps}  |  "
                     f"Press Q to finish")
        cv2.imshow(win_title, combined)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    # ── Step 8: Cleanup ──────────────────────────
    webcam.release()
    demo_cap.release()
    cv2.destroyAllWindows()

    # ── Step 9: Generate PDF report ──────────────
    print("\n  📊  Generating your report...")
    summary = tracker.get_summary()

    if not summary["frame_results"]:
        print("  ⚠️   No data recorded.")
        print("  Make sure your full body is visible to the webcam.")
    else:
        filename = f"{exercise['name'].replace(' ', '_')}_report.pdf"
        generate_report(summary, filename=filename)
        print(f"\n  ✅  Session complete!")
        print(f"  📄  Report saved as : {filename}")
        print(f"  🏋️   Exercise       : {exercise['name']}")
        print(f"  🔁  Total Reps      : {summary['reps']}")
        print(f"  🎯  Accuracy        : {summary['avg_accuracy']}%")
        print(f"  ⏱️   Duration       : {summary['duration_sec']} seconds")


if __name__ == "__main__":
    main()