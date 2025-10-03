import cv2
import mediapipe as mp
import math
from multiprocessing import Process, Manager, Lock
from system.settings import SettingsManager


class HandPoseDetector:
    def __init__(self, shared_dict, lock):
        self.settings = SettingsManager()
        self.shared_dict = shared_dict
        self.lock = lock

    def process_frame(self, image_rgb, pose):
        results = pose.process(image_rgb)
        if not results.pose_landmarks:
            return

        landmarks = results.pose_landmarks.landmark

        # Get key landmarks
        left_shoulder = landmarks[mp.solutions.pose.PoseLandmark.LEFT_SHOULDER]
        right_shoulder = landmarks[mp.solutions.pose.PoseLandmark.RIGHT_SHOULDER]
        left_hip = landmarks[mp.solutions.pose.PoseLandmark.LEFT_HIP]
        right_hip = landmarks[mp.solutions.pose.PoseLandmark.RIGHT_HIP]
        left_hand = landmarks[mp.solutions.pose.PoseLandmark.LEFT_WRIST]
        right_hand = landmarks[mp.solutions.pose.PoseLandmark.RIGHT_WRIST]

        detection_results = {
            "left_hand_up": left_hand.y < left_shoulder.y,
            "right_hand_up": right_hand.y < right_shoulder.y,
            "left_hand_down": abs(left_hand.y - left_hip.y) <= 0.1,
            "right_hand_down": abs(right_hand.y - right_hip.y) <= 0.1,
            "cross_arm": not (
                left_hand.x > right_shoulder.x and right_hand.x < left_shoulder.x
            ),
        }

        # Update shared_dict safely
        with self.lock:
            self.shared_dict.update(detection_results)

    def run(self):
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("Error: Cannot access the camera.")
            return

        mp_pose = mp.solutions.pose
        mp_drawing = mp.solutions.drawing_utils
        pose = mp_pose.Pose(
            min_detection_confidence=self.settings.motion_detection_sensitivity,
            min_tracking_confidence=self.settings.motion_detection_sensitivity,
        )

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Convert to RGB and process the frame
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            self.process_frame(image_rgb, pose)

            # Draw landmarks
            results = pose.process(image_rgb)
            if results.pose_landmarks:
                mp_drawing.draw_landmarks(
                    frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS
                )

            # Render debugging UI
            with self.lock:
                text_lines = [
                    f"Left Hand Up: {self.shared_dict.get('left_hand_up', False)}",
                    f"Right Hand Up: {self.shared_dict.get('right_hand_up', False)}",
                    f"Left Hand Down: {self.shared_dict.get('left_hand_down', False)}",
                    f"Right Hand Down: {self.shared_dict.get('right_hand_down', False)}",
                    f"Cross Arm: {self.shared_dict.get('cross_arm', False)}",
                ]
            for i, line in enumerate(text_lines):
                cv2.putText(
                    frame,
                    line,
                    (10, 30 + i * 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2,
                )

            # Display the video feed with overlays
            cv2.imshow("Hand Pose Detection", frame)

            # Exit loop on 'q' key press or if ended
            if cv2.waitKey(10) & 0xFF == ord("q"):
                break

        cap.release()
        cv2.destroyAllWindows()


def run_hand_detection(shared_dict, lock):
    detector = HandPoseDetector(shared_dict, lock)
    detector.run()


if __name__ == "__main__":
    # Shared dictionary and lock for inter-process communication
    with Manager() as manager:
        shared_dict = manager.dict()
        lock = Lock()

        # Create and start the hand detection process
        hand_detection_process = Process(
            target=run_hand_detection, args=(shared_dict, lock)
        )
        hand_detection_process.start()

        try:
            # Main process can perform other tasks while the detection runs
            while True:
                with lock:
                    print(shared_dict)  # Print detection results for debugging
        except KeyboardInterrupt:
            print("Stopping hand detection...")
        finally:
            hand_detection_process.join()
