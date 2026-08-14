import cv2
import mediapipe as mp
import pyautogui

from . import config
from .action_hand import NonDominantHandTracker
from .dominant_hand import DominantHandTracker
from .state import pointer_state


def hand_tracking_thread(show_feed=True):
    mp_hands = mp.solutions.hands
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=2,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6,
    )
    mp_draw = mp.solutions.drawing_utils

    cap = cv2.VideoCapture(config.CAM_INDEX)

    dominant = DominantHandTracker()
    action = NonDominantHandTracker()

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue

        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)

        dominant_lm, nondominant_lm = _route_hands(results, mp_draw, mp_hands, frame)

        if dominant_lm is not None:
            paused = dominant.process(dominant_lm)
            status = "PAUSED (pinky up)" if paused else "TRACKING"
            cv2.putText(frame, f"{config.DOMINANT_HAND}: {status}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (0, 0, 255) if paused else (0, 255, 0), 2)
        else:
            dominant.on_hand_missing()
            cv2.putText(frame, f"{config.DOMINANT_HAND}: NOT DETECTED", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (0, 0, 255), 2)

        if nondominant_lm is not None:
            cursor_pos = (dominant.current_x, dominant.current_y)
            active_gestures = action.process(nondominant_lm, cursor_pos)
            if active_gestures:
                cv2.putText(frame, f"{config.NON_DOMINANT_HAND}: " + ", ".join(sorted(active_gestures)),
                            (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 200, 0), 2)
        else:
            action.on_hand_missing()

        if show_feed:
            cv2.imshow("Finger Tracker (press q here to quit)", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                if action.dragging:
                    pyautogui.mouseUp()
                pointer_state["quit"] = True
                break

    cap.release()
    cv2.destroyAllWindows()


def _route_hands(results, mp_draw, mp_hands, frame):
    dominant_lm = None
    nondominant_lm = None
    if results.multi_hand_landmarks and results.multi_handedness:
        for hand_landmarks, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            label = handedness.classification[0].label
            if label == config.DOMINANT_LABEL:
                dominant_lm = hand_landmarks.landmark
            elif label == config.NON_DOMINANT_LABEL:
                nondominant_lm = hand_landmarks.landmark
    return dominant_lm, nondominant_lm
