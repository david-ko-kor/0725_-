from __future__ import annotations

"""Control a four-motor MODI+ car with hand gestures."""

# import argparse
# import time
# from dataclasses import dataclass
# from typing import Tuple
#
# import modi_plus
#
#
# GESTURE_TO_COMMAND = {
#     0: "BACKWARD",
#     1: "FORWARD",
#     2: "LEFT",
#     3: "RIGHT",
#     5: "STOP",
# }
#
#
# @dataclass
# class CarConfig:
#     speed: int = 45
#     turn_speed: int = 45
#     # Motor order: front-left, rear-left, front-right, rear-right.
#     motor_signs: Tuple[int, int, int, int] = (1, 1, -1, -1)
#
#
# class ModiCar:
#     def __init__(self, config):
#         self.config = config
#         self.bundle = None
#         self.motors = []
#         self.display = None
#         self.env = None
#         self.led = None
#         self.last_command = ""
#         self.last_stop_sent = 0.0
#         self.last_drive_sent = 0.0
#         self.closed = False
#
#         print("Connecting to MODI+ over USB serial...")
#         self.bundle = modi_plus.MODIPlus(
#             connection_type="serialport",
#         )
#
#         print("MODI+ serial connection successful")
#         print("Connected modules:")
#         print(self.bundle.modules)
#
#         self.motors = list(self.bundle.motors)
#         if len(self.motors) < 4:
#             found = len(self.motors)
#             self.close()
#             raise RuntimeError(
#                 "Four motors are required; found {}.".format(found)
#             )
#
#         self.motors = self.motors[:4]
#         displays = list(self.bundle.displays)
#         self.display = displays[0] if displays else None
#
#         envs = list(self.bundle.envs)
#         leds = list(self.bundle.leds)
#         self.env = envs[0] if envs else None
#         self.led = leds[0] if leds else None
#         self.last_temperature_check = 0.0
#         self.temperature_check_interval = 0.5
#         # None ensures that an initial green/red command is always sent.
#         self.temperature_led_on = None
#         self.current_temperature = None
#
#         if self.env is None:
#             print("Warning: Env module was not found.")
#         else:
#             print("Env temperature sensor detected: 0x{:X}".format(self.env.id))
#
#         if self.led is None:
#             print("Warning: LED module was not found.")
#         else:
#             print("Temperature warning LED detected: 0x{:X}".format(self.led.id))
#
#         print("Selected motor IDs:")
#         for index, motor in enumerate(self.motors, start=1):
#             print("  {}: 0x{:X}".format(index, motor.id))
#
#         self.stop(force=True)
#
#     def _set_speeds(self, values):
#         for motor, value, sign in zip(
#             self.motors,
#             values,
#             self.config.motor_signs,
#         ):
#             motor.speed = max(-100, min(100, value * sign))
#
#     def drive(self, command, force=False):
#         if self.closed:
#             return
#
#         now = time.monotonic()
#         command_changed = command != self.last_command
#
#         # Re-send movement commands at 5 Hz. A single BLE packet can be missed.
#         if not force and not command_changed and now - self.last_drive_sent < 0.2:
#             return
#
#         speed = self.config.speed
#         turn_speed = self.config.turn_speed
#         speeds = {
#             "FORWARD": (speed, speed, speed, speed),
#             "BACKWARD": (-speed, -speed, -speed, -speed),
#             "LEFT": ( -turn_speed, -turn_speed,turn_speed, turn_speed,),
#             "RIGHT": ( turn_speed, turn_speed,-turn_speed, -turn_speed,),
#             "STOP": (0, 0, 0, 0),
#         }
#
#         if command not in speeds:
#             command = "STOP"
#
#         if command == "STOP":
#             self.stop()
#             return
#
#         self._set_speeds(speeds[command])
#         self.last_command = command
#         self.last_drive_sent = now
#
#         if command_changed:
#             print("Command:", command)
#
#         if self.display is not None:
#             try:
#                 self.display.text = command
#             except Exception as error:
#                 print("Display error:", error)
#
#     def stop(self, force=False):
#         if self.closed or not self.motors:
#             return
#
#         now = time.monotonic()
#         entering_stop = self.last_command != "STOP"
#
#         # BLE has much less bandwidth than USB serial. Send STOP immediately
#         # when entering the state, then refresh it only once per second.
#         if not (
#             force
#             or self.last_command != "STOP"
#             or now - self.last_stop_sent >= 0.5
#         ):
#             return
#
#         for motor in self.motors:
#             try:
#                 # A zero-speed command stops drive output immediately. The
#                 # explicit stop command then locks in the stopped state.
#                 motor.set_speed(0)
#                 motor.stop()
#             except Exception as error:
#                 print("Motor stop error:", error)
#
#         # On the transition into STOP, confirm it once after the movement
#         # packets already in the BLE queue have had time to drain.
#         if entering_stop or force:
#             time.sleep(0.08)
#             for motor in self.motors:
#                 try:
#                     motor.stop()
#                 except Exception as error:
#                     print("Motor stop confirmation error:", error)
#
#         self.last_stop_sent = now
#         self.last_command = "STOP"
#
#         if entering_stop:
#             print("Command: STOP")
#
#         if self.display is not None:
#             try:
#                 self.display.text = "STOP"
#             except Exception:
#                 pass
#
#     def close(self):
#         if self.closed:
#             return
#
#         print("Closing MODI+ connection...")
#         try:
#             self.stop(force=True)
#         finally:
#             if self.led is not None:
#                 try:
#                     self.led.turn_off()
#                 except Exception as error:
#                     print("LED shutdown error:", error)
#
#             self.closed = True
#             if self.bundle is not None:
#                 try:
#                     self.bundle.close()
#                     print("MODI+ connection closed")
#                 except Exception as error:
#                     print("MODI+ close error:", error)
#
#     def update_temperature_led(self):
#         """Red at 30 C or above; green below 30 C."""
#         if self.closed or self.env is None or self.led is None:
#             return self.current_temperature
#
#         now = time.monotonic()
#         if now - self.last_temperature_check < self.temperature_check_interval:
#             return self.current_temperature
#
#         self.last_temperature_check = now
#
#         try:
#             temperature = self.env.temperature
#             self.current_temperature = temperature
#             should_be_red = temperature >= 30
#
#             # Send an LED command only when the color needs to change.
#             if should_be_red != self.temperature_led_on:
#                 if should_be_red:
#                     # self.led.set_rgb(255, 0, 0)
#
#                     print("Temperature {} C: LED RED".format(temperature))
#                 else:
#                     # self.led.set_rgb(0, 255, 0)
#
#                     print("Temperature {} C: LED GREEN".format(temperature))
#
#                 self.temperature_led_on = should_be_red
#
#             return self.current_temperature
#         except Exception as error:
#             print("Temperature read error:", error)
#             return self.current_temperature
#
#
# def count_fingers(hand_landmarks, handedness):
#     points = hand_landmarks.landmark
#     count = 0
#
#     if handedness == "Right":
#         count += points[4].x < points[3].x
#     else:
#         count += points[4].x > points[3].x
#
#     for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
#         count += points[tip].y < points[pip].y
#
#     return int(count)
#
#
# def run(camera, speed, motor_signs):
#     car = None
#     cap = None
#     cv2 = None
#
#     try:
#         config = CarConfig(
#             speed=speed,
#             turn_speed=speed,
#             motor_signs=motor_signs,
#         )
#
#         # Connect before loading the camera libraries.
#         car = ModiCar(config)
#
#         import cv2 as cv2_module
#         import mediapipe as mp
#
#         cv2 = cv2_module
#         cap = cv2.VideoCapture(camera)
#         if not cap.isOpened():
#             raise RuntimeError("Could not open camera {}.".format(camera))
#
#         hands_api = mp.solutions.hands
#         drawer = mp.solutions.drawing_utils
#         candidate = "STOP"
#         candidate_since = time.monotonic()
#         stable_command = "STOP"
#         stable_seconds = 0.35
#
#         print("Camera connected. Press Q or ESC to quit.")
#
#         with hands_api.Hands(
#             max_num_hands=1,
#             min_detection_confidence=0.65,
#             min_tracking_confidence=0.65,
#         ) as hands:
#             while True:
#                 temperature = car.update_temperature_led()
#
#                 ok, frame = cap.read()
#                 if not ok:
#                     print("Could not read a camera frame.")
#                     break
#
#                 frame = cv2.flip(frame, 1)
#                 rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#                 result = hands.process(rgb_frame)
#
#                 command = "STOP"
#                 fingers = None
#
#                 if result.multi_hand_landmarks:
#                     landmarks = result.multi_hand_landmarks[0]
#                     handedness = (
#                         result.multi_handedness[0].classification[0].label
#                     )
#                     # fingers = count_fingers(landmarks, handedness)
#                     # command = GESTURE_TO_COMMAND.get(fingers, "STOP")
#                     wrist_x = landmarks.landmark[0].x
#                     wrist_y = landmarks.landmark[0].y
#                     # wrist_x = landmarks.landmark[0].x
#                     # wrist_y = landmarks.landmark[0].y
#                     #
#                     # # 미션 1: 위아래 전진/정지
#                     if wrist_y < 0.3:
#                         command = "FORWARD"
#                         car.led.set_rgb(255, 0, 0)
#                         print("LED: GREEN")
#                     # 👉 미션 2: 화면 왼쪽/오른쪽으로 손을 뻗어 좌/우회전 핸들을 만들어보세요!
#                     # elif wrist_x < 0.3:  # 왼쪽 영역
#                     #     command = "LEFT"
#                     # elif wrist_x > 0.7:  # 오른쪽 영역
#                     #     command = "RIGHT"
#                     else:
#                         command = "STOP"
#                         car.led.set_rgb(0, 0, 255)
#                         print("LED: GREEN")
#
#                     # 손목의 위치에 따라 방향을 결정합니다.
#                     # if wrist_y < 0.3:  # 손이 화면 위쪽(30% 이내)에 있으면
#                     #     command = "FORWARD"
#                     #     car.led.rgb=(255,0,0)
#                     # else:  # 손이 화면 중앙에 있으면
#                     #     command = "STOP"
#                     #     car.led.rgb = (0, 0, 255)
#                     drawer.draw_landmarks(
#                         frame,
#                         landmarks,
#                         hands_api.HAND_CONNECTIONS,
#                     )
#
#                 now = time.monotonic()
#                 if command != candidate:
#                     candidate = command
#                     candidate_since = now
#
#                 if command == "STOP":
#                     stable_command = "STOP"
#                     car.stop()
#                 elif now - candidate_since >= stable_seconds:
#                     # Keep sending the active movement command periodically.
#                     stable_command = command
#                     car.drive(command)
#
#                 finger_text = "-" if fingers is None else str(fingers)
#                 label = "{}  fingers={}".format(command, finger_text)
#                 color = (0, 0, 255) if command == "STOP" else (0, 255, 0)
#
#                 cv2.putText(
#                     frame,
#                     label,
#                     (20, 45),
#                     cv2.FONT_HERSHEY_SIMPLEX,
#                     1,
#                     color,
#                     2,
#                 )
#
#                 if temperature is not None:
#                     cv2.putText(
#                         frame,
#                         "Temperature: {} C".format(temperature),
#                         (20, 80),
#                         cv2.FONT_HERSHEY_SIMPLEX,
#                         0.7,
#                         (0, 0, 255) if temperature >= 30 else (0, 255, 0),
#                         2,
#                     )
#                 cv2.putText(
#                     frame,
#                     "0:BACK  1:FWD  2:LEFT  3:RIGHT  5:STOP  Q:QUIT",
#                     (20, frame.shape[0] - 20),
#                     cv2.FONT_HERSHEY_SIMPLEX,
#                     0.55,
#                     (255, 255, 255),
#                     2,
#                 )
#                 cv2.imshow("MODI+ Gesture Car", frame)
#
#                 key = cv2.waitKey(1) & 0xFF
#                 if key == ord("q") or key == 27:
#                     break
#
#     except KeyboardInterrupt:
#         print("Keyboard interrupt received.")
#     finally:
#         if car is not None:
#             car.close()
#         if cap is not None:
#             cap.release()
#         if cv2 is not None:
#             cv2.destroyAllWindows()
#
#
# def parse_signs(value):
#     try:
#         signs = tuple(int(item.strip()) for item in value.split(","))
#     except ValueError as error:
#         raise argparse.ArgumentTypeError(
#             "Motor signs must be 1 or -1."
#         ) from error
#
#     if len(signs) != 4 or any(sign not in (-1, 1) for sign in signs):
#         raise argparse.ArgumentTypeError(
#             "Use four comma-separated 1/-1 values, for example 1,1,-1,-1."
#         )
#     return signs
#
#
# def main():
#     parser = argparse.ArgumentParser(
#         description="Control a MODI+ car with hand gestures."
#     )
#     parser.add_argument("--camera", type=int, default=0)
#     parser.add_argument(
#         "--speed",
#         type=int,
#         choices=range(1, 101),
#         default=20,
#     )
#     parser.add_argument(
#         "--motor-signs",
#         type=parse_signs,
#         default=(1, 1, -1, -1),
#         help="FL,RL,FR,RR direction signs (default: 1,1,-1,-1)",
#     )
#     args = parser.parse_args()
#     run(args.camera, args.speed, args.motor_signs)
#
#
# if __name__ == "__main__":
#     main()
#
# import argparse
# import threading
# import time
# from dataclasses import dataclass
# from typing import Tuple
#
# import modi_plus
#
#
# GESTURE_TO_COMMAND = {
#     0: "BACKWARD",
#     1: "FORWARD",
#     2: "LEFT",
#     3: "RIGHT",
#     5: "STOP",
# }
#
# VOICE_WORDS = {
#     "전진": "FORWARD",
#     "앞으로": "FORWARD",
#     "앞": "FORWARD",
#     "후진": "BACKWARD",
#     "뒤로": "BACKWARD",
#     "뒤": "BACKWARD",
#     "왼쪽": "LEFT",
#     "좌회전": "LEFT",
#     "오른쪽": "RIGHT",
#     "우회전": "RIGHT",
#     "정지": "STOP",
#     "멈춰": "STOP",
#     "스톱": "STOP",
# }
#
#
# class VoiceController:
#     """Listen for Korean commands without blocking the camera loop."""
#
#     def __init__(self, active_seconds=3.0):
#         self.active_seconds = active_seconds
#         self.command = None
#         self.command_until = 0.0
#         self.lock = threading.Lock()
#         self.stop_listening = None
#         self.available = False
#
#     def start(self):
#         try:
#             import speech_recognition as sr
#
#             recognizer = sr.Recognizer()
#             microphone = sr.Microphone()
#
#             print("Calibrating microphone noise level...")
#             with microphone as source:
#                 recognizer.adjust_for_ambient_noise(source, duration=1.0)
#
#             def heard(recognizer_object, audio):
#                 try:
#                     text = recognizer_object.recognize_google(
#                         audio,
#                         language="ko-KR",
#                     ).replace(" ", "")
#                     print("Voice heard:", text)
#
#                     matched = None
#                     # Prefer longer words so '앞으로' is checked before '앞'.
#                     for word in sorted(VOICE_WORDS, key=len, reverse=True):
#                         if word in text:
#                             matched = VOICE_WORDS[word]
#                             break
#
#                     if matched is None:
#                         print("Voice command not recognized")
#                         return
#
#                     with self.lock:
#                         self.command = matched
#                         if matched == "STOP":
#                             self.command_until = time.monotonic() + 1.0
#                         else:
#                             self.command_until = (
#                                 time.monotonic() + self.active_seconds
#                             )
#
#                     print("Voice command:", matched)
#                 except sr.UnknownValueError:
#                     pass
#                 except sr.RequestError as error:
#                     print("Voice recognition service error:", error)
#                 except Exception as error:
#                     print("Voice recognition error:", error)
#
#             self.stop_listening = recognizer.listen_in_background(
#                 microphone,
#                 heard,
#                 phrase_time_limit=2.5,
#             )
#             self.available = True
#             print(
#                 "Voice control ready: 전진, 후진, 왼쪽, 오른쪽, 정지"
#             )
#         except Exception as error:
#             print("Voice control disabled:", error)
#             print(
#                 "Install SpeechRecognition and PyAudio to use voice control."
#             )
#
#     def get_active_command(self):
#         with self.lock:
#             if self.command is None:
#                 return None
#             if time.monotonic() > self.command_until:
#                 self.command = None
#                 return None
#             return self.command
#
#     def close(self):
#         if self.stop_listening is not None:
#             self.stop_listening(wait_for_stop=False)
#             self.stop_listening = None
#
#
# @dataclass
# class CarConfig:
#     speed: int = 45
#     turn_speed: int = 45
#     # Motor order: front-left, rear-left, front-right, rear-right.
#     motor_signs: Tuple[int, int, int, int] = (1, 1, -1, -1)
#
#
# class ModiCar:
#     def __init__(self, config):
#         self.config = config
#         self.bundle = None
#         self.motors = []
#         self.display = None
#         self.env = None
#         self.led = None
#         self.last_command = ""
#         self.last_stop_sent = 0.0
#         self.last_drive_sent = 0.0
#         self.closed = False
#
#         print("Connecting to MODI+ over USB serial...")
#         self.bundle = modi_plus.MODIPlus(
#             connection_type="serialport",
#         )
#
#         print("MODI+ serial connection successful")
#         print("Connected modules:")
#         print(self.bundle.modules)
#
#         self.motors = list(self.bundle.motors)
#         if len(self.motors) < 4:
#             found = len(self.motors)
#             self.close()
#             raise RuntimeError(
#                 "Four motors are required; found {}.".format(found)
#             )
#
#         self.motors = self.motors[:4]
#         displays = list(self.bundle.displays)
#         self.display = displays[0] if displays else None
#
#         envs = list(self.bundle.envs)
#         leds = list(self.bundle.leds)
#         self.env = envs[0] if envs else None
#         self.led = leds[0] if leds else None
#         self.last_temperature_check = 0.0
#         self.temperature_check_interval = 0.5
#         # None ensures that an initial green/red command is always sent.
#         self.temperature_led_on = None
#         self.current_temperature = None
#
#         if self.env is None:
#             print("Warning: Env module was not found.")
#         else:
#             print("Env temperature sensor detected: 0x{:X}".format(self.env.id))
#
#         if self.led is None:
#             print("Warning: LED module was not found.")
#         else:
#             print("Temperature warning LED detected: 0x{:X}".format(self.led.id))
#
#         print("Selected motor IDs:")
#         for index, motor in enumerate(self.motors, start=1):
#             print("  {}: 0x{:X}".format(index, motor.id))
#
#         self.stop(force=True)
#
#     def _set_speeds(self, values):
#         for motor, value, sign in zip(
#             self.motors,
#             values,
#             self.config.motor_signs,
#         ):
#             motor.speed = max(-100, min(100, value * sign))
#
#     def drive(self, command, force=False):
#         if self.closed:
#             return
#
#         now = time.monotonic()
#         command_changed = command != self.last_command
#
#         # Re-send movement commands at 5 Hz. A single BLE packet can be missed.
#         if not force and not command_changed and now - self.last_drive_sent < 0.2:
#             return
#
#         speed = self.config.speed
#         turn_speed = self.config.turn_speed
#         speeds = {
#             "FORWARD": (speed, speed, speed, speed),
#             "BACKWARD": (-speed, -speed, -speed, -speed),
#             "LEFT": (-turn_speed, -turn_speed, turn_speed, turn_speed),
#             "RIGHT": (turn_speed, turn_speed, -turn_speed, -turn_speed),
#             "STOP": (0, 0, 0, 0),
#         }
#
#         if command not in speeds:
#             command = "STOP"
#
#         if command == "STOP":
#             self.stop()
#             return
#
#         self._set_speeds(speeds[command])
#         self.last_command = command
#         self.last_drive_sent = now
#
#         if command_changed:
#             print("Command:", command)
#
#         if self.display is not None:
#             try:
#                 self.display.text = command
#             except Exception as error:
#                 print("Display error:", error)
#
#     def stop(self, force=False):
#         if self.closed or not self.motors:
#             return
#
#         now = time.monotonic()
#         entering_stop = self.last_command != "STOP"
#
#         # BLE has much less bandwidth than USB serial. Send STOP immediately
#         # when entering the state, then refresh it only once per second.
#         if not (
#             force
#             or self.last_command != "STOP"
#             or now - self.last_stop_sent >= 0.5
#         ):
#             return
#
#         for motor in self.motors:
#             try:
#                 # A zero-speed command stops drive output immediately. The
#                 # explicit stop command then locks in the stopped state.
#                 motor.set_speed(0)
#                 motor.stop()
#             except Exception as error:
#                 print("Motor stop error:", error)
#
#         # On the transition into STOP, confirm it once after the movement
#         # packets already in the BLE queue have had time to drain.
#         if entering_stop or force:
#             time.sleep(0.08)
#             for motor in self.motors:
#                 try:
#                     motor.stop()
#                 except Exception as error:
#                     print("Motor stop confirmation error:", error)
#
#         self.last_stop_sent = now
#         self.last_command = "STOP"
#
#         if entering_stop:
#             print("Command: STOP")
#
#         if self.display is not None:
#             try:
#                 self.display.text = "STOP"
#             except Exception:
#                 pass
#
#     def close(self):
#         if self.closed:
#             return
#
#         print("Closing MODI+ connection...")
#         try:
#             self.stop(force=True)
#         finally:
#             if self.led is not None:
#                 try:
#                     self.led.turn_off()
#                 except Exception as error:
#                     print("LED shutdown error:", error)
#
#             self.closed = True
#             if self.bundle is not None:
#                 try:
#                     self.bundle.close()
#                     print("MODI+ connection closed")
#                 except Exception as error:
#                     print("MODI+ close error:", error)
#
#     def update_temperature_led(self):
#         """Red at 30 C or above; green below 30 C."""
#         if self.closed or self.env is None or self.led is None:
#             return self.current_temperature
#
#         now = time.monotonic()
#         if now - self.last_temperature_check < self.temperature_check_interval:
#             return self.current_temperature
#
#         self.last_temperature_check = now
#
#         try:
#             temperature = self.env.temperature
#             self.current_temperature = temperature
#             should_be_red = temperature >= 30
#
#             # Send an LED command only when the color needs to change.
#             if should_be_red != self.temperature_led_on:
#                 if should_be_red:
#                     self.led.set_rgb(100, 0, 0)
#                     print("Temperature {} C: LED RED".format(temperature))
#                 else:
#                     self.led.set_rgb(0, 100, 0)
#                     print("Temperature {} C: LED GREEN".format(temperature))
#
#                 self.temperature_led_on = should_be_red
#
#             return self.current_temperature
#         except Exception as error:
#             print("Temperature read error:", error)
#             return self.current_temperature
#
#
# def count_fingers(hand_landmarks, handedness):
#     points = hand_landmarks.landmark
#     count = 0
#
#     if handedness == "Right":
#         count += points[4].x < points[3].x
#     else:
#         count += points[4].x > points[3].x
#
#     for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
#         count += points[tip].y < points[pip].y
#
#     return int(count)
#
#
# def run(camera, speed, motor_signs, voice_enabled=True, voice_seconds=3.0):
#     car = None
#     cap = None
#     cv2 = None
#     voice = None
#
#     try:
#         config = CarConfig(
#             speed=speed,
#             turn_speed=speed,
#             motor_signs=motor_signs,
#         )
#
#         # Connect before loading the camera libraries.
#         car = ModiCar(config)
#
#         if voice_enabled:
#             voice = VoiceController(active_seconds=voice_seconds)
#             voice.start()
#
#         import cv2 as cv2_module
#         import mediapipe as mp
#
#         cv2 = cv2_module
#         cap = cv2.VideoCapture(camera)
#         if not cap.isOpened():
#             raise RuntimeError("Could not open camera {}.".format(camera))
#
#         hands_api = mp.solutions.hands
#         drawer = mp.solutions.drawing_utils
#         candidate = "STOP"
#         candidate_since = time.monotonic()
#         stable_command = "STOP"
#         stable_seconds = 0.35
#
#         print("Camera connected. Press Q or ESC to quit.")
#
#         with hands_api.Hands(
#             max_num_hands=1,
#             min_detection_confidence=0.65,
#             min_tracking_confidence=0.65,
#         ) as hands:
#             while True:
#                 temperature = car.update_temperature_led()
#
#                 ok, frame = cap.read()
#                 if not ok:
#                     print("Could not read a camera frame.")
#                     break
#
#                 frame = cv2.flip(frame, 1)
#                 rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#                 result = hands.process(rgb_frame)
#
#                 command = "STOP"
#                 fingers = None
#
#                 if result.multi_hand_landmarks:
#                     landmarks = result.multi_hand_landmarks[0]
#                     handedness = (
#                         result.multi_handedness[0].classification[0].label
#                     )
#                     fingers = count_fingers(landmarks, handedness)
#                     command = GESTURE_TO_COMMAND.get(fingers, "STOP")
#                     drawer.draw_landmarks(
#                         frame,
#                         landmarks,
#                         hands_api.HAND_CONNECTIONS,
#                     )
#
#                 voice_command = (
#                     voice.get_active_command()
#                     if voice is not None and voice.available
#                     else None
#                 )
#                 control_source = "GESTURE"
#                 if voice_command is not None:
#                     command = voice_command
#                     control_source = "VOICE"
#
#                 now = time.monotonic()
#                 if command != candidate:
#                     candidate = command
#                     candidate_since = now
#
#                 if command == "STOP":
#                     stable_command = "STOP"
#                     car.stop()
#                 elif voice_command is not None:
#                     stable_command = command
#                     car.drive(command)
#                 elif now - candidate_since >= stable_seconds:
#                     # Keep sending the active movement command periodically.
#                     stable_command = command
#                     car.drive(command)
#
#                 finger_text = "-" if fingers is None else str(fingers)
#                 label = "{}  fingers={}  source={}".format(
#                     command,
#                     finger_text,
#                     control_source,
#                 )
#                 color = (0, 0, 255) if command == "STOP" else (0, 255, 0)
#
#                 cv2.putText(
#                     frame,
#                     label,
#                     (20, 45),
#                     cv2.FONT_HERSHEY_SIMPLEX,
#                     1,
#                     color,
#                     2,
#                 )
#
#                 if temperature is not None:
#                     cv2.putText(
#                         frame,
#                         "Temperature: {} C".format(temperature),
#                         (20, 80),
#                         cv2.FONT_HERSHEY_SIMPLEX,
#                         0.7,
#                         (0, 0, 255) if temperature >= 30 else (0, 255, 0),
#                         2,
#                     )
#                 cv2.putText(
#                     frame,
#                     "0:BACK  1:FWD  2:LEFT  3:RIGHT  5:STOP  Q:QUIT",
#                     (20, frame.shape[0] - 20),
#                     cv2.FONT_HERSHEY_SIMPLEX,
#                     0.55,
#                     (255, 255, 255),
#                     2,
#                 )
#                 cv2.imshow("MODI+ Gesture Car", frame)
#
#                 key = cv2.waitKey(1) & 0xFF
#                 if key == ord("q") or key == 27:
#                     break
#
#     except KeyboardInterrupt:
#         print("Keyboard interrupt received.")
#     finally:
#         if voice is not None:
#             voice.close()
#         if car is not None:
#             car.close()
#         if cap is not None:
#             cap.release()
#         if cv2 is not None:
#             cv2.destroyAllWindows()
#
#
# def parse_signs(value):
#     try:
#         signs = tuple(int(item.strip()) for item in value.split(","))
#     except ValueError as error:
#         raise argparse.ArgumentTypeError(
#             "Motor signs must be 1 or -1."
#         ) from error
#
#     if len(signs) != 4 or any(sign not in (-1, 1) for sign in signs):
#         raise argparse.ArgumentTypeError(
#             "Use four comma-separated 1/-1 values, for example 1,1,-1,-1."
#         )
#     return signs
#
#
# def main():
#     parser = argparse.ArgumentParser(
#         description="Control a MODI+ car with hand gestures."
#     )
#     parser.add_argument("--camera", type=int, default=0)
#     parser.add_argument(
#         "--speed",
#         type=int,
#         choices=range(1, 101),
#         default=45,
#     )
#     parser.add_argument(
#         "--motor-signs",
#         type=parse_signs,
#         default=(1, 1, -1, -1),
#         help="FL,RL,FR,RR direction signs (default: 1,1,-1,-1)",
#     )
#     parser.add_argument(
#         "--no-voice",
#         action="store_true",
#         help="Disable microphone voice control.",
#     )
#     parser.add_argument(
#         "--voice-seconds",
#         type=float,
#         default=3.0,
#         help="Voice movement duration in seconds (default: 3).",
#     )
#     args = parser.parse_args()
#     run(
#         args.camera,
#         args.speed,
#         args.motor_signs,
#         voice_enabled=not args.no_voice,
#         voice_seconds=args.voice_seconds,
#     )
#
#
# if __name__ == "__main__":
#     main()
# import argparse
# import threading
# import time
# from dataclasses import dataclass
# from typing import Tuple
#
# import modi_plus
# from flask import Flask, render_template, request
#
# # Flask 앱 설정 (templates 폴더 안의 index.html을 렌더링)
# app = Flask(__name__)
#
# # 전역 변수로 자동차 객체와 현재 모드 관리
# car_instance = None
# current_system_mode = "MANUAL"  # "AUTO", "MANUAL", "UI_CONTROL"
# current_ui_command = "STOP"
#
# GESTURE_TO_COMMAND = {
#     0: "BACKWARD",
#     1: "FORWARD",
#     2: "LEFT",
#     3: "RIGHT",
#     5: "STOP",
# }
#
# VOICE_WORDS = {
#     "전진": "FORWARD",
#     "앞으로": "FORWARD",
#     "앞": "FORWARD",
#     "후진": "BACKWARD",
#     "뒤로": "BACKWARD",
#     "뒤": "BACKWARD",
#     "왼쪽": "LEFT",
#     "좌회전": "LEFT",
#     "오른쪽": "RIGHT",
#     "우회전": "RIGHT",
#     "정지": "STOP",
#     "멈춰": "STOP",
#     "스톱": "STOP",
# }
#
#
# class VoiceController:
#     """Listen for Korean commands without blocking the camera loop."""
#
#     def __init__(self, active_seconds=3.0):
#         self.active_seconds = active_seconds
#         self.command = None
#         self.command_until = 0.0
#         self.lock = threading.Lock()
#         self.stop_listening = None
#         self.available = False
#
#     def start(self):
#         try:
#             import speech_recognition as sr
#
#             recognizer = sr.Recognizer()
#             microphone = sr.Microphone()
#
#             print("Calibrating microphone noise level...")
#             with microphone as source:
#                 recognizer.adjust_for_ambient_noise(source, duration=1.0)
#
#             def heard(recognizer_object, audio):
#                 try:
#                     text = recognizer_object.recognize_google(
#                         audio,
#                         language="ko-KR",
#                     ).replace(" ", "")
#                     print("Voice heard:", text)
#
#                     matched = None
#                     for word in sorted(VOICE_WORDS, key=len, reverse=True):
#                         if word in text:
#                             matched = VOICE_WORDS[word]
#                             break
#
#                     if matched is None:
#                         return
#
#                     with self.lock:
#                         self.command = matched
#                         if matched == "STOP":
#                             self.command_until = time.monotonic() + 1.0
#                         else:
#                             self.command_until = (
#                                 time.monotonic() + self.active_seconds
#                             )
#
#                     print("Voice command:", matched)
#                 except Exception:
#                     pass
#
#             self.stop_listening = recognizer.listen_in_background(
#                 microphone,
#                 heard,
#                 phrase_time_limit=2.5,
#             )
#             self.available = True
#             print("Voice control ready: 전진, 후진, 왼쪽, 오른쪽, 정지")
#         except Exception as error:
#             print("Voice control disabled:", error)
#
#     def get_active_command(self):
#         with self.lock:
#             if self.command is None:
#                 return None
#             if time.monotonic() > self.command_until:
#                 self.command = None
#                 return None
#             return self.command
#
#     def close(self):
#         if self.stop_listening is not None:
#             self.stop_listening(wait_for_stop=False)
#             self.stop_listening = None
#
#
# @dataclass
# class CarConfig:
#     speed: int = 45
#     turn_speed: int = 45
#     # motor_signs: Tuple[int, int, int, int] = (1, 1, 1, 1)
#     motor_signs: Tuple[int, int, int, int] = (1, 1, 1, 1)
#
# class ModiCar:
#     def __init__(self, config):
#         self.config = config
#         self.bundle = None
#         self.motors = []
#         self.display = None
#         self.env = None
#         self.led = None
#         self.tof = None
#         self.closed = False
#         self.last_command = ""
#
#         print("Connecting to MODI+ over USB serial...")
#         self.bundle = modi_plus.MODIPlus(connection_type="serialport")
#         print("MODI+ serial connection successful")
#
#         self.motors = list(self.bundle.motors)[:4]
#         if len(self.motors) < 4:
#             raise RuntimeError("Four motors are required.")
#
#         displays = list(self.bundle.displays)
#         self.display = displays[0] if displays else None
#
#         envs = list(self.bundle.envs)
#         leds = list(self.bundle.leds)
#         self.env = envs[0] if envs else None
#         self.led = leds[0] if leds else None
#
#         # ToF 센서 모듈 탐색
#         if self.bundle.modules:
#             for module in self.bundle.modules:
#                 if hasattr(module, "type") and "tof" in str(module.type).lower():
#                     self.tof = module
#                     break
#                 elif "tof" in str(type(module)).lower():
#                     self.tof = module
#                     break
#
#         if self.tof is None:
#             print("Warning: ToF distance module was not found.")
#         else:
#             print("ToF distance sensor detected: 0x{:X}".format(self.tof.id))
#
#         self.stop(force=True)
#
#     def _set_speeds(self, values):
#         for motor, value, sign in zip(
#             self.motors,
#             values,
#             self.config.motor_signs,
#         ):
#             motor.speed = max(-100, min(100, value * sign))
#
#     def drive(self, command):
#         if self.closed:
#             return
#         speed = self.config.speed
#         turn_speed = self.config.turn_speed
#         speeds = {
#             "FORWARD": (speed, speed, speed, speed),
#             "BACKWARD": (-speed, -speed, -speed, -speed),
#             "LEFT": (-turn_speed, -turn_speed, turn_speed, turn_speed),
#             "RIGHT": (turn_speed, turn_speed, -turn_speed, -turn_speed),
#             "STOP": (0, 0, 0, 0),
#         }
#         if command not in speeds:
#             command = "STOP"
#
#         if command == "STOP":
#             self.stop()
#             return
#
#         self._set_speeds(speeds[command])
#         self.last_command = command
#
#     def stop(self, force=False):
#         if self.closed or not self.motors:
#             return
#         for motor in self.motors:
#             try:
#                 motor.set_speed(0)
#                 motor.stop()
#             except Exception:
#                 pass
#         self.last_command = "STOP"
#
#     def get_distance(self):
#         if self.closed or self.tof is None:
#             return 100
#         try:
#             return self.tof.distance
#         except Exception:
#             return 100
#
#     def get_sensors_status_string(self):
#         """웹 UI 센서 상태용 (30cm 이내 장애물 감지 시 '1', 아니면 '0')"""
#         distance = self.get_distance()
#         is_obstacle = "1" if distance < 30 else "0"
#         return f"0{is_obstacle}0"
#
#     def close(self):
#         if self.closed:
#             return
#         self.stop(force=True)
#         self.closed = True
#         if self.bundle:
#             self.bundle.close()
#
#
# # --- Flask 웹 서버 라우팅 ---
#
# @app.route("/")
# def index():
#     return render_template("index.html")
#
#
# @app.route("/set_mode")
# def set_mode():
#     global current_system_mode
#     mode = request.args.get("mode", "MANUAL").upper()
#     if mode in ["AUTO", "MANUAL", "UI_CONTROL"]:
#         current_system_mode = mode
#         print(f"System Mode Changed to: {current_system_mode}")
#     return "OK", 200
#
#
# # @app.route("/command")
# # def web_command():
# #     global current_ui_command
# #     cmd = request.args.get("cmd", "stop").upper()
# #     mapping = {
# #         "FORWARD": "FORWARD",
# #         "BACKWARD": "BACKWARD",
# #         "LEFT": "LEFT",
# #         "RIGHT": "RIGHT",
# #         "STOP": "STOP",
# #     }
# #     target_cmd = mapping.get(cmd, "STOP")
# #     current_ui_command = target_cmd
# #
# #     if car_instance and current_system_mode == "UI_CONTROL":
# #         if target_cmd == "STOP":
# #             car_instance.stop()
# #         else:
# #             car_instance.drive(target_cmd)
# #
# #     return "OK", 200
#
# @app.route("/command")
# def web_command():
#     global current_ui_command
#     cmd = request.args.get("cmd", "stop").upper()
#     mapping = {
#         "FORWARD": "FORWARD",
#         "BACKWARD": "BACKWARD",
#         "LEFT": "LEFT",
#         "RIGHT": "RIGHT",
#         "STOP": "STOP",
#     }
#     target_cmd = mapping.get(cmd, "STOP")
#     current_ui_command = target_cmd
#
#     if car_instance and current_system_mode == "UI_CONTROL":
#         if target_cmd == "STOP":
#             # 💡 멈춤 명령이 들어오면 모터를 강제로 즉시 정지시킵니다.
#             car_instance.stop(force=True)
#         else:
#             car_instance.drive(target_cmd)
#
#     return "OK", 200
# @app.route("/status")
# def web_status():
#     if car_instance:
#         return car_instance.get_sensors_status_string()
#     return "000", 200
#
#
# def run_flask():
#     app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
#
#
# def run(camera, speed, motor_signs, voice_enabled=True, voice_seconds=3.0):
#     global car_instance, current_system_mode, current_ui_command
#     cap = None
#     cv2 = None
#     voice = None
#
#     try:
#         config = CarConfig(
#             speed=speed,
#             turn_speed=speed,
#             motor_signs=motor_signs,
#         )
#         car = ModiCar(config)
#         car_instance = car
#
#         # Flask 서버 백그라운드 스레드 시작
#         flask_thread = threading.Thread(target=run_flask, daemon=True)
#         flask_thread.start()
#         print("Web UI Control Server started at http://127.0.0.1:5000")
#
#         if voice_enabled:
#             voice = VoiceController(active_seconds=voice_seconds)
#             voice.start()
#
#         import cv2 as cv2_module
#         import mediapipe as mp
#
#         cv2 = cv2_module
#         cap = cv2.VideoCapture(camera)
#         if not cap.isOpened():
#             raise RuntimeError("Could not open camera {}.".format(camera))
#
#         hands_api = mp.solutions.hands
#         drawer = mp.solutions.drawing_utils
#         candidate = "STOP"
#         candidate_since = time.monotonic()
#         stable_seconds = 0.35
#
#         print("Camera connected. Press Q or ESC to quit.")
#
#         with hands_api.Hands(
#             max_num_hands=1,
#             min_detection_confidence=0.65,
#             min_tracking_confidence=0.65,
#         ) as hands:
#             while True:
#                 ok, frame = cap.read()
#                 if not ok:
#                     break
#
#                 frame = cv2.flip(frame, 1)
#                 rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#                 result = hands.process(rgb_frame)
#
#                 command = "STOP"
#                 fingers = None
#
#                 if result.multi_hand_landmarks:
#                     landmarks = result.multi_hand_landmarks[0]
#                     handedness = (
#                         result.multi_handedness[0].classification[0].label
#                     )
#                     fingers = count_fingers(landmarks, handedness)
#                     command = GESTURE_TO_COMMAND.get(fingers, "STOP")
#                     drawer.draw_landmarks(
#                         frame,
#                         landmarks,
#                         hands_api.HAND_CONNECTIONS,
#                     )
#
#                 voice_command = (
#                     voice.get_active_command()
#                     if voice and voice.available
#                     else None
#                 )
#
#                 now = time.monotonic()
#
#                 # --- 3가지 모드별 제어 분기 처리 ---
#                 if current_system_mode == "AUTO":
#                     # 자율 주행 모드 (ToF 센서로 장애물 회피)
#                     dist = car.get_distance()
#                     print("disteeeeeee",dist)
#                     if dist < 30:
#                         car.drive("LEFT")
#                     else:
#                         car.drive("FORWARD")
#                     mode_label = "Mode: AUTO (Self-Driving)"
#
#                 elif current_system_mode == "MANUAL":
#                     # 수동 모드 (제스처 & 음성 제어)
#                     if command != candidate:
#                         candidate = command
#                         candidate_since = now
#
#                     if voice_command is not None:
#                         car.drive(voice_command)
#                     elif now - candidate_since >= stable_seconds:
#                         if result.multi_hand_landmarks:
#                             car.drive(command)
#                         else:
#                             car.stop()
#                     mode_label = "Mode: MANUAL (Gesture/Voice)"
#
#                 elif current_system_mode == "UI_CONTROL":
#                     # 웹 UI 제어 모드 (웹에서 들어오는 명령 유지)
#                     mode_label = "Mode: UI CONTROL (Web Panel)"
#
#                 # OpenCV 화면에 현재 모드 및 상태 표시
#                 cv2.putText(
#                     frame,
#                     mode_label,
#                     (20, 45),
#                     cv2.FONT_HERSHEY_SIMPLEX,
#                     0.7,
#                     (0, 255, 0),
#                     2,
#                 )
#                 cv2.imshow("MODI+ Control Center", frame)
#
#                 key = cv2.waitKey(1) & 0xFF
#                 if key == ord("q") or key == 27:
#                     break
#
#     except KeyboardInterrupt:
#         print("Keyboard interrupt received.")
#     finally:
#         if voice:
#             voice.close()
#         if car_instance:
#             car_instance.close()
#         if cap:
#             cap.release()
#         if cv2:
#             cv2.destroyAllWindows()
#
#
# def count_fingers(hand_landmarks, handedness):
#     points = hand_landmarks.landmark
#     count = 0
#     if handedness == "Right":
#         count += points[4].x < points[3].x
#     else:
#         count += points[4].x > points[3].x
#     for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
#         count += points[tip].y < points[pip].y
#     return int(count)
#
#
# def parse_signs(value):
#     try:
#         signs = tuple(int(item.strip()) for item in value.split(","))
#     except ValueError as error:
#         raise argparse.ArgumentTypeError(
#             "Motor signs must be 1 or -1."
#         ) from error
#     if len(signs) != 4 or any(sign not in (-1, 1) for sign in signs):
#         raise argparse.ArgumentTypeError(
#             "Use four comma-separated 1/-1 values."
#         )
#     return signs
#
#
# def main():
#     parser = argparse.ArgumentParser(
#         description="MODI+ Car Control with 3 Modes"
#     )
#     parser.add_argument("--camera", type=int, default=0)
#     parser.add_argument("--speed", type=int, default=45)
#     parser.add_argument(
#         "--motor-signs",
#         type=parse_signs,
#         default=(1, 1, -1, -1),
#     )
#     parser.add_argument("--no-voice", action="store_true")
#     parser.add_argument("--voice-seconds", type=float, default=3.0)
#     args = parser.parse_args()
#
#     run(
#         args.camera,
#         args.speed,
#         args.motor_signs,
#         not args.no_voice,
#         args.voice_seconds,
#     )
#
#
# if __name__ == "__main__":
#     main()
import argparse
import threading
import time
from dataclasses import dataclass
from typing import Tuple

import modi_plus
from flask import Flask, render_template, request
import random

NETWORK_UUID = "D20550E"

app = Flask(__name__)

car_instance = None
current_system_mode = "MANUAL"
current_ui_command = "STOP"

GESTURE_TO_COMMAND = {
    0: "BACKWARD",
    1: "FORWARD",
    2: "LEFT",
    3: "RIGHT",
    5: "STOP",
}

VOICE_WORDS = {
    "전진": "FORWARD",
    "앞으로": "FORWARD",
    "앞": "FORWARD",
    "후진": "BACKWARD",
    "뒤로": "BACKWARD",
    "뒤": "BACKWARD",
    "왼쪽": "LEFT",
    "좌회전": "LEFT",
    "오른쪽": "RIGHT",
    "우회전": "RIGHT",
    "정지": "STOP",
    "멈춰": "STOP",
    "스톱": "STOP",
}


class VoiceController:
    def __init__(self, active_seconds=3.0):
        self.active_seconds = active_seconds
        self.command = None
        self.command_until = 0.0
        self.lock = threading.Lock()
        self.stop_listening = None
        self.available = False

    def start(self):
        try:
            import speech_recognition as sr

            recognizer = sr.Recognizer()
            microphone = sr.Microphone()

            print("마이크 주변 소음을 측정하는 중...")
            with microphone as source:
                recognizer.adjust_for_ambient_noise(
                    source,
                    duration=1.0,
                )

            def heard(recognizer_object, audio):
                try:
                    text = recognizer_object.recognize_google(
                        audio,
                        language="ko-KR",
                    ).replace(" ", "")
                    print("인식된 음성:", text)

                    matched = None
                    for word in sorted(
                        VOICE_WORDS,
                        key=len,
                        reverse=True,
                    ):
                        if word in text:
                            matched = VOICE_WORDS[word]
                            break

                    if matched is None:
                        return

                    with self.lock:
                        self.command = matched
                        duration = (
                            1.0
                            if matched == "STOP"
                            else self.active_seconds
                        )
                        self.command_until = (
                            time.monotonic() + duration
                        )

                    print("음성 명령:", matched)
                except Exception:
                    pass

            self.stop_listening = recognizer.listen_in_background(
                microphone,
                heard,
                phrase_time_limit=2.5,
            )
            self.available = True
            print(
                "음성 제어 준비 완료: 전진, 후진, "
                "왼쪽, 오른쪽, 정지"
            )
        except Exception as error:
            print("음성 제어를 사용할 수 없습니다:", error)

    def get_active_command(self):
        with self.lock:
            if self.command is None:
                return None
            if time.monotonic() > self.command_until:
                self.command = None
                return None
            return self.command

    def close(self):
        if self.stop_listening is not None:
            self.stop_listening(wait_for_stop=False)
            self.stop_listening = None


@dataclass
class CarConfig:
    speed: int = 40
    turn_speed: int = 40
    # 모터 순서: 왼쪽, 오른쪽
    motor_signs: Tuple[int, int] = (1, -1)


class ModiCar:
    def __init__(self, config):
        self.config = config
        self.bundle = None
        self.motors = []
        self.display = None
        self.env = None
        self.led = None
        self.tof = None
        self.closed = False
        self.last_command = "STOP"
        self.lock = threading.Lock()
        self.current_temperature = None
        self.last_temperature_check = 0.0
        self.temperature_check_interval = 1.0
        self.temperature_led_is_red = None
        print(
            "MODI+ Network 모듈 "
            f"MODI+_{NETWORK_UUID}에 BLE로 연결하는 중..."
        )
        self.bundle = modi_plus.MODIPlus(
            connection_type="ble",
            network_uuid=NETWORK_UUID,
        )

        time.sleep(2.0)
        print("MODI+ BLE 연결 성공")

        detected_motors = list(self.bundle.motors)
        if len(detected_motors) < 2:
            found = len(detected_motors)
            self.bundle.close()
            raise RuntimeError(
                f"모터 2개가 필요하지만 {found}개만 발견했습니다."
            )

        self.motors = detected_motors[:2]

        for index, motor in enumerate(self.motors):
            side = "왼쪽" if index == 0 else "오른쪽"
            print(f"{side} 모터 ID: 0x{motor.id:X}")

        displays = list(self.bundle.displays)
        envs = list(self.bundle.envs)
        leds = list(self.bundle.leds)
        self.display = displays[0] if displays else None
        self.env = envs[0] if envs else None
        self.led = leds[0] if leds else None

        for module in list(self.bundle.modules):
            module_type = (
                str(getattr(module, "type", ""))
                + str(type(module))
            ).lower()
            if "tof" in module_type:
                self.tof = module
                break

        if self.tof is None:
            print("경고: ToF 거리 센서를 찾지 못했습니다.")
        else:
            print(f"ToF 센서 ID: 0x{self.tof.id:X}")

        self.stop(force=True)

    def _set_speeds(self, values):
        for motor, value, sign in zip(
            self.motors,
            values,
            self.config.motor_signs,
        ):
            target = max(-100, min(100, value * sign))
            motor.set_speed(target)

    def drive(self, command, force=False):
        with self.lock:
            if self.closed:
                return

            speed = self.config.speed
            turn_speed = self.config.turn_speed
            speeds = {
                "FORWARD": (speed, speed),
                "BACKWARD": (-speed, -speed),
                "LEFT": (-turn_speed, turn_speed),
                "RIGHT": (turn_speed, -turn_speed),
            }

            if command not in speeds:
                self._stop_without_lock(force=True)
                return

            # 같은 명령을 반복 전송해 BLE 큐가 쌓이지 않게 합니다.
            if command == self.last_command and not force:
                return

            self._set_speeds(speeds[command])
            self.last_command = command
            print("주행 명령:", command)

            if self.display is not None:
                try:
                    self.display.text = command
                except Exception:
                    pass

    def _stop_without_lock(self, force=False):
        if self.closed or not self.motors:
            return
        if self.last_command == "STOP" and not force:
            return

        # BLE 환경에서 확실히 정지하도록 두 명령을 모두 보냅니다.
        for motor in self.motors:
            try:
                motor.set_speed(0)
            except Exception as error:
                print("모터 속도 0 설정 오류:", error)

        for motor in self.motors:
            try:
                motor.stop()
            except Exception as error:
                print("모터 정지 오류:", error)

        self.last_command = "STOP"
        print("주행 명령: STOP")

        if self.display is not None:
            try:
                self.display.text = "STOP"
            except Exception:
                pass

    def stop(self, force=False):
        with self.lock:
            self._stop_without_lock(force=force)

    def get_distance(self):
        if self.closed or self.tof is None:
            return 100
        try:
            return self.tof.distance
        except Exception:
            return 100

    def get_sensors_status_string(self):
        distance = self.get_distance()
        obstacle = "1" if distance < 30 else "0"
        return f"0{obstacle}0"

    def update_temperature_led(self):
        """30°C 이상이면 빨강, 미만이면 초록으로 표시합니다."""
        if self.closed or self.env is None or self.led is None:
            return self.current_temperature

        now = time.monotonic()

        if (
                now - self.last_temperature_check
                < self.temperature_check_interval
        ):
            return self.current_temperature

        self.last_temperature_check = now

        try:
            temperature = self.env.temperature
            self.current_temperature = temperature
            should_be_red = temperature >= 30

            if should_be_red != self.temperature_led_is_red:
                if should_be_red:
                    self.led.set_rgb(255, 0, 0)
                    print(f"온도 {temperature}°C: LED 빨강")
                else:
                    self.led.set_rgb(0, 255, 0)
                    print(f"온도 {temperature}°C: LED 초록")

                self.temperature_led_is_red = should_be_red

            return temperature

        except Exception as error:
            print("온도 읽기 또는 LED 제어 오류:", error)
            return self.current_temperature
    def close(self):
        with self.lock:
            if self.closed:
                return

            self._stop_without_lock(force=True)
            self.closed = True

            if self.led is not None:
                try:
                    self.led.turn_off()
                except Exception:
                    pass

            if self.bundle is not None:
                self.bundle.close()

            print("MODI+ BLE 연결 종료")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/set_mode")
def set_mode():
    global current_system_mode

    mode = request.args.get("mode", "MANUAL").upper()
    if mode in ("AUTO", "MANUAL", "UI_CONTROL"):
        if car_instance is not None:
            car_instance.stop(force=True)
        current_system_mode = mode
        print("모드 변경:", current_system_mode)

    return "OK", 200


@app.route("/command")
def web_command():
    global current_ui_command

    command = request.args.get("cmd", "STOP").upper()
    valid_commands = {
        "FORWARD",
        "BACKWARD",
        "LEFT",
        "RIGHT",
        "STOP",
    }
    current_ui_command = (
        command if command in valid_commands else "STOP"
    )

    if (
        car_instance is not None
        and current_system_mode == "UI_CONTROL"
    ):
        if current_ui_command == "STOP":
            car_instance.stop(force=True)
        else:
            car_instance.drive(current_ui_command)

    return "OK", 200


@app.route("/status")
def web_status():
    if car_instance is not None:
        return car_instance.get_sensors_status_string()
    return "000", 200


def run_flask():
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False,
    )


def count_fingers(hand_landmarks, handedness):
    points = hand_landmarks.landmark
    count = 0

    if handedness == "Right":
        count += points[4].x < points[3].x
    else:
        count += points[4].x > points[3].x

    for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
        count += points[tip].y < points[pip].y

    return int(count)


def run(
    camera,
    speed,
    motor_signs,
    voice_enabled=True,
    voice_seconds=3.0,
):
    global car_instance

    cap = None
    cv2 = None
    voice = None

    try:
        config = CarConfig(
            speed=speed,
            turn_speed=speed,
            motor_signs=motor_signs,
        )
        car_instance = ModiCar(config)

        flask_thread = threading.Thread(
            target=run_flask,
            daemon=True,
        )
        flask_thread.start()
        print("웹 UI: http://127.0.0.1:5000")

        if voice_enabled:
            voice = VoiceController(
                active_seconds=voice_seconds,
            )
            voice.start()

        import cv2 as cv2_module
        import mediapipe as mp

        cv2 = cv2_module
        cap = cv2.VideoCapture(camera)
        if not cap.isOpened():
            raise RuntimeError(
                f"카메라 {camera}를 열 수 없습니다."
            )

        hands_api = mp.solutions.hands
        drawer = mp.solutions.drawing_utils
        candidate = "STOP"
        candidate_since = time.monotonic()
        stable_seconds = 0.35

        print("카메라 연결 완료. Q 또는 ESC로 종료합니다.")

        with hands_api.Hands(
            max_num_hands=1,
            min_detection_confidence=0.65,
            min_tracking_confidence=0.65,
        ) as hands:
            while True:
                temperature = car_instance.update_temperature_led()
                ok, frame = cap.read()
                if not ok:
                    break

                frame = cv2.flip(frame, 1)
                rgb_frame = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB,
                )
                result = hands.process(rgb_frame)

                gesture_command = "STOP"
                fingers = None

                if result.multi_hand_landmarks:
                    landmarks = result.multi_hand_landmarks[0]
                    handedness = (
                        result.multi_handedness[0]
                        .classification[0]
                        .label
                    )
                    fingers = count_fingers(
                        landmarks,
                        handedness,
                    )
                    gesture_command = GESTURE_TO_COMMAND.get(
                        fingers,
                        "STOP",
                    )
                    drawer.draw_landmarks(
                        frame,
                        landmarks,
                        hands_api.HAND_CONNECTIONS,
                    )

                voice_command = (
                    voice.get_active_command()
                    if voice is not None and voice.available
                    else None
                )
                now = time.monotonic()

                if current_system_mode == "AUTO":
                    distance = car_instance.get_distance()

                    if distance < 30:
                        # 장애물을 처음 발견했을 때만 방향을 선택합니다.
                        if avoid_direction is None:
                            avoid_direction = random.choice(
                                ["LEFT", "RIGHT"]
                            )
                            print("장애물 회피 방향:", avoid_direction)

                        # 장애물이 사라질 때까지 같은 방향으로 회전합니다.
                        car_instance.drive(avoid_direction)

                    else:
                        # 장애물이 사라지면 다음 회피 방향을 다시 선택할 수 있습니다.
                        avoid_direction = None
                        car_instance.drive("FORWARD")

                    mode_label = (
                        f"Mode: AUTO  distance={distance}cm"
                    )

                elif current_system_mode == "MANUAL":
                    if gesture_command != candidate:
                        candidate = gesture_command
                        candidate_since = now

                    if voice_command is not None:
                        if voice_command == "STOP":
                            car_instance.stop(force=True)
                        else:
                            car_instance.drive(voice_command)
                    elif (
                        now - candidate_since >= stable_seconds
                    ):
                        if result.multi_hand_landmarks:
                            if gesture_command == "STOP":
                                car_instance.stop()
                            else:
                                car_instance.drive(
                                    gesture_command
                                )
                        else:
                            car_instance.stop()

                    mode_label = "Mode: MANUAL"

                else:
                    mode_label = "Mode: UI CONTROL"

                finger_text = (
                    "-" if fingers is None else str(fingers)
                )
                cv2.putText(
                    frame,
                    f"{mode_label}  fingers={finger_text}",
                    (20, 45),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2,
                )
                cv2.imshow(
                    "MODI+ BLE Two-Motor Control",
                    frame,
                )

                key = cv2.waitKey(1) & 0xFF
                if key == ord("q") or key == 27:
                    break

    except KeyboardInterrupt:
        print("사용자가 프로그램을 중단했습니다.")
    finally:
        if voice is not None:
            voice.close()
        if car_instance is not None:
            car_instance.close()
            car_instance = None
        if cap is not None:
            cap.release()
        if cv2 is not None:
            cv2.destroyAllWindows()


def parse_signs(value):
    try:
        signs = tuple(
            int(item.strip()) for item in value.split(",")
        )
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "모터 사인은 1 또는 -1이어야 합니다."
        ) from error

    if (
        len(signs) != 2
        or any(sign not in (-1, 1) for sign in signs)
    ):
        raise argparse.ArgumentTypeError(
            "두 값을 입력하세요. 예: 1,-1"
        )

    return signs


def main():
    parser = argparse.ArgumentParser(
        description="MODI+ BLE 모터 2개, 3가지 모드 제어"
    )
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument(
        "--speed",
        type=int,
        choices=range(1, 101),
        default=40,
    )
    parser.add_argument(
        "--motor-signs",
        type=parse_signs,
        default=(1, -1),
        help="왼쪽,오른쪽 방향값 (기본값: 1,-1)",
    )
    parser.add_argument("--no-voice", action="store_true")
    parser.add_argument(
        "--voice-seconds",
        type=float,
        default=3.0,
    )
    args = parser.parse_args()

    run(
        args.camera,
        args.speed,
        args.motor_signs,
        voice_enabled=not args.no_voice,
        voice_seconds=args.voice_seconds,
    )


if __name__ == "__main__":
    main()
