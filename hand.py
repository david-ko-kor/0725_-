import cv2
import mediapipe as mp
import modi_plus
bundle = modi_plus.MODIPlus()
led = bundle.leds[0]
display = bundle.displays[0]
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1)
mp_draw = mp.solutions.drawing_utils
cap = cv2.VideoCapture(0)
colors = {
0:(0,0,0), 1:(255,0,0),
2:(0,0,255), 3:(0,255,0),
4:(255,255,0), 5:(255,255,255)
}
while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)
    count = 0
    if result.multi_hand_landmarks:
        lm = result.multi_hand_landmarks[0]
        mp_draw.draw_landmarks(
        frame, lm, mp_hands.HAND_CONNECTIONS)
        tips = [8, 12, 16, 20]
        for tip in tips:
            if lm.landmark[tip].y < lm.landmark[tip-2].y:
              count += 1
    led.rgb = colors.get(count, (0,0,0))
    display.text = f"F:{count}"
    cv2.imshow("Gesture", frame)

    if cv2.waitKey(1) == 27: break


