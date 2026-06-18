import cv2
import mediapipe as mp
import os

# Suppress TensorFlow and MediaPipe logs
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["GLOG_minloglevel"] = "2"

class PoseDetector:
    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            model_complexity=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.results = None

    def find_pose(self, frame, draw=True):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        self.results = self.pose.process(rgb)
        rgb.flags.writeable = True
        if self.results and self.results.pose_landmarks and draw:
            self.mp_draw.draw_landmarks(
                frame,
                self.results.pose_landmarks,
                self.mp_pose.POSE_CONNECTIONS
            )
        return frame

    def get_landmarks(self, frame):
        landmarks = {}
        if self.results and self.results.pose_landmarks:
            h, w, _ = frame.shape
            for idx, lm in enumerate(self.results.pose_landmarks.landmark):
                landmarks[idx] = (int(lm.x * w), int(lm.y * h))
        return landmarks