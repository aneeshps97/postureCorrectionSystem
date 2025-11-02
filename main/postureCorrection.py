import cv2
import mediapipe as mp
import time
import threading
import os
import sys
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.clock import Clock
from kivy.graphics.texture import Texture
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from playsound import playsound

mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose


def resource_path(relative_path):
    """Return absolute path for bundled and normal execution."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


def play_sound(file_name):
    """Play sound asynchronously."""
    sound_path = resource_path(os.path.join("sound", file_name))
    threading.Thread(target=playsound, args=(sound_path,), daemon=True).start()


class PostureMonitor:
    def __init__(self):
        self.pose = mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.cap = cv2.VideoCapture(0)
        self.baseline_distance = None
        self.running = False
        self.work_time = 50  # minutes
        self.break_time = 10  # minutes
        self.start_time = None
        self.alert_shown = False
        self.on_break = False
        self.total_elapsed = 0

    def start_monitoring(self):
        if not self.running:
            self.running = True
            self.start_time = time.time() - self.total_elapsed
            self.alert_shown = False
        else:
            self.running = False
            self.total_elapsed = time.time() - self.start_time if self.start_time else 0
            self.start_time = None

    def check_timer(self):
        if not self.running or not self.start_time:
            return False

        elapsed_minutes = (time.time() - self.start_time) / 60.0
        target = self.break_time if self.on_break else self.work_time

        if elapsed_minutes >= target and not self.alert_shown:
            self.alert_shown = True
            return True
        return False

    def reset_timer(self):
        self.start_time = time.time()
        self.alert_shown = False

    def get_elapsed_time(self):
        if self.start_time:
            elapsed = time.time() - self.start_time
        else:
            elapsed = self.total_elapsed
        hours = int(elapsed // 3600)
        minutes = int((elapsed % 3600) // 60)
        seconds = int(elapsed % 60)
        return f"{hours:02}:{minutes:02}:{seconds:02}"

    def process_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            return None

        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.pose.process(image)
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        if self.running and results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark

            left_shoulder = [landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].x,
                             landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value].y]
            right_shoulder = [landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].x,
                              landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y]
            mouth_left = [landmarks[mp_pose.PoseLandmark.MOUTH_LEFT.value].x,
                          landmarks[mp_pose.PoseLandmark.MOUTH_LEFT.value].y]
            mouth_right = [landmarks[mp_pose.PoseLandmark.MOUTH_RIGHT.value].x,
                           landmarks[mp_pose.PoseLandmark.MOUTH_RIGHT.value].y]

            shoulder_center = [(left_shoulder[0] + right_shoulder[0]) / 2,
                               (left_shoulder[1] + right_shoulder[1]) / 2]
            mouth_center = [(mouth_left[0] + mouth_right[0]) / 2,
                            (mouth_left[1] + mouth_right[1]) / 2]

            distance = abs(mouth_center[1] - shoulder_center[1])

            if self.baseline_distance is None:
                self.baseline_distance = distance

            if not self.on_break:
                if distance < self.baseline_distance * 0.80:
                    status = "Bad Posture: Straighten up!"
                    color = (0, 0, 255)
                    play_sound("error.mp3")
                else:
                    status = "Good Posture"
                    color = (0, 255, 0)
                cv2.putText(image, status, (50, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 3, cv2.LINE_AA)

        mp_drawing.draw_landmarks(image, results.pose_landmarks, mp_pose.POSE_CONNECTIONS)
        return image

    def release(self):
        self.cap.release()


class PostureApp(App):
    def build(self):
        self.monitor = PostureMonitor()
        self.active_popup = None

        layout = BoxLayout(orientation='vertical', spacing=10, padding=10)
        self.img_widget = Image(size_hint=(1, 0.8))
        layout.add_widget(self.img_widget)

        self.timer_label = Label(text="00:00:00", font_size=38, size_hint=(1, 0.2))
        layout.add_widget(self.timer_label)

        button_layout = BoxLayout(size_hint=(1, 0.1), spacing=10)
        self.start_btn = Button(text="Start", font_size=22, on_press=self.start_monitoring)
        config_btn = Button(text="Configure Breaktime", font_size=22, on_press=self.configure_breaktime)
        button_layout.add_widget(self.start_btn)
        button_layout.add_widget(config_btn)
        layout.add_widget(button_layout)

        Clock.schedule_interval(self.update, 1.0 / 30.0)
        return layout

    def start_monitoring(self, instance):
        if self.monitor.running:
            self.monitor.start_monitoring()
            self.start_btn.text = "Start"
        else:
            self.monitor.start_monitoring()
            self.monitor.reset_timer()
            self.start_btn.text = "Stop"

    def configure_breaktime(self, instance):
        if self.active_popup:
            self.active_popup.dismiss()
            self.active_popup = None

        content = BoxLayout(orientation='vertical', spacing=10, padding=10)
        work_label = Label(text=f"Work Duration: {self.monitor.work_time} min", font_size=18)
        work_slider = Slider(min=1, max=120, value=self.monitor.work_time, step=1)
        work_slider.bind(value=lambda s, v: work_label.setter('text')(work_label, f"Work Duration: {int(v)} min"))

        break_label = Label(text=f"Break Duration: {self.monitor.break_time} min", font_size=18)
        break_slider = Slider(min=1, max=60, value=self.monitor.break_time, step=1)
        break_slider.bind(value=lambda s, v: break_label.setter('text')(break_label, f"Break Duration: {int(v)} min"))

        save_btn = Button(text="Save", size_hint=(1, 0.5), font_size=20)

        def save_settings(_):
            self.monitor.work_time = int(work_slider.value)
            self.monitor.break_time = int(break_slider.value)
            popup.dismiss()

        save_btn.bind(on_press=save_settings)

        content.add_widget(work_label)
        content.add_widget(work_slider)
        content.add_widget(break_label)
        content.add_widget(break_slider)
        content.add_widget(save_btn)

        popup = Popup(title="Configure Breaktime", content=content, size_hint=(0.8, 0.6))
        self.active_popup = popup
        popup.open()

    def show_alert(self, title, message):
        if self.active_popup:
            self.active_popup.dismiss()
            self.active_popup = None
        play_sound("workover.mp3")

        popup = Popup(
            title=title,
            content=Label(text=message, font_size=20),
            size_hint=(0.6, 0.4)
        )
        self.active_popup = popup
        popup.open()

    def update(self, dt):
        frame = self.monitor.process_frame()
        if frame is not None:
            frame = cv2.flip(frame, 0)
            buf = frame.tobytes()
            texture = Texture.create(size=(frame.shape[1], frame.shape[0]), colorfmt='bgr')
            texture.blit_buffer(buf, colorfmt='bgr', bufferfmt='ubyte')
            self.img_widget.texture = texture

        self.timer_label.text = self.monitor.get_elapsed_time()

        if self.monitor.check_timer():
            if self.monitor.on_break:
                self.show_alert("Back to Work!", "Break time over.\nStart working again.")
                self.monitor.on_break = False
            else:
                self.show_alert("Break Time!", "Work session completed.\nTake a break.")
                self.monitor.on_break = True
            self.monitor.reset_timer()

    def on_stop(self):
        self.monitor.release()


if __name__ == '__main__':
    PostureApp().run()
