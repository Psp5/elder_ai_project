import time

class SessionTracker:
    def __init__(self, exercise_name):
        self.exercise_name = exercise_name
        self.start_time    = time.time()
        self.frame_results = []
        self.reps          = 0
        self.in_rep        = False
        self.stage         = None   # used by app.py for simple rep counting

    # --------------------------------------------------
    # Keep 'counter' as an alias for 'reps'
    # so any old code using tracker.counter still works
    # --------------------------------------------------
    @property
    def counter(self):
        return self.reps

    @counter.setter
    def counter(self, value):
        self.reps = value

    def update(self, user_angle, demo_angle):
        """Used by main.py (side-by-side mode with demo video comparison)."""
        if user_angle is None or demo_angle is None:
            return None, None

        diff = abs(user_angle - demo_angle)

        if diff <= 10:
            accuracy = 100.0
        elif diff <= 40:
            accuracy = round(100 - ((diff - 10) / 30) * 100, 1)
        else:
            accuracy = 0.0

        status = "correct" if accuracy >= 70 else "incorrect"

        self.frame_results.append({
            "frame":      len(self.frame_results),
            "user_angle": user_angle,
            "demo_angle": demo_angle,
            "diff":       round(diff, 2),
            "accuracy":   accuracy,
            "status":     status
        })

        if status == "correct" and not self.in_rep:
            self.in_rep = True
            self.reps  += 1
        elif status == "incorrect":
            self.in_rep = False

        return accuracy, status

    def get_summary(self):
        duration = round(time.time() - self.start_time, 1)
        scores   = [r["accuracy"] for r in self.frame_results]
        avg_acc  = round(sum(scores) / len(scores), 1) if scores else 0
        return {
            "exercise":      self.exercise_name,
            "reps":          self.reps,
            "avg_accuracy":  avg_acc,
            "duration_sec":  duration,
            "frame_results": self.frame_results
        }