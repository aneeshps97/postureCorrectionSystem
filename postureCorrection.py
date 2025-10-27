import cv2
import mediapipe as mp
import math
import winsound

mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose

def euclidean_distance(p1, p2):
    """Compute Euclidean distance between two points."""
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

cap = cv2.VideoCapture(0)

with mp_pose.Pose(min_detection_confidence=0.5,
                  min_tracking_confidence=0.5) as pose:

    baseline_distance = None  # stores upright reference distance

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False
        results = pose.process(image)
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        try:
            landmarks = results.pose_landmarks.landmark

            left_shoulder = [landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x,
                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y]
            right_shoulder = [landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].x,
                              landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y]
            mouth_left = [landmarks[mp_pose.PoseLandmark.MOUTH_LEFT.value].x,
                          landmarks[mp_pose.PoseLandmark.MOUTH_LEFT.value].y]
            mouth_right = [landmarks[mp_pose.PoseLandmark.MOUTH_RIGHT.value].x,
                           landmarks[mp_pose.PoseLandmark.MOUTH_RIGHT.value].y]

            # Average shoulder and mouth positions for central points
            shoulder_center = [(left_shoulder[0] + right_shoulder[0]) / 2,
                               (left_shoulder[1] + right_shoulder[1]) / 2]
            mouth_center = [(mouth_left[0] + mouth_right[0]) / 2,
                            (mouth_left[1] + mouth_right[1]) / 2]

            # Calculate vertical distance (normalized)
            distance = abs(mouth_center[1] - shoulder_center[1])

            # Set baseline if not set yet
            if baseline_distance is None:
                baseline_distance = distance

            # Compare with baseline
            if distance < baseline_distance * 0.90:  # if 10% closer
                status = "Bad Posture: Straighten up!"
                color = (0, 0, 255)
                winsound.Beep(800, 200)
            else:
                status = "Good Posture"
                color = (0, 255, 0)

            cv2.putText(image, status, (50, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2, cv2.LINE_AA)

        except:
            pass

        mp_drawing.draw_landmarks(image, results.pose_landmarks, mp_pose.POSE_CONNECTIONS)
        cv2.imshow('Posture Monitor', image)

        if cv2.waitKey(10) & 0xFF == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()
