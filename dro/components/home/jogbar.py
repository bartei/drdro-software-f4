from kivy.logger import Logger
from kivy.properties import NumericProperty, BooleanProperty
from kivy.uix.boxlayout import BoxLayout

from dro.utils.kv_loader import load_kv

log = Logger.getChild(__name__)
load_kv(__file__)

class JogBar(BoxLayout):
    desired_speed = NumericProperty(0)
    enable_jog = BooleanProperty(False)
    enable_jog_reverse = BooleanProperty(False)

    def __init__(self, **kwargs):
        from dro.app import MainApp
        self.app: MainApp = MainApp.get_running_app()
        self._releasing = False
        super().__init__(**kwargs)
        self.app.servo.bind(servoEnable=self.release_if_not_jogging)
        self.app.board.bind(connected=self.release_if_not_jogging)
        self.bind(desired_speed=self.update_jog)
        self.bind(enable_jog=self.update_jog)
        self.bind(enable_jog_reverse=self.update_jog)

    def release_if_not_jogging(self, *args):
        """Drop a latched Start once the board leaves jog mode or the link drops."""
        if self.app.board.connected and self.app.servo.servoEnable == 2:
            return
        if not (self.enable_jog or self.enable_jog_reverse):
            return
        self._releasing = True          # clearing one latch must not re-run the other
        try:
            self.enable_jog = False
            self.enable_jog_reverse = False
        finally:
            self._releasing = False
        self.app.servo.jogSpeed = 0

    def update_jog(self, instance, value):
        if self._releasing:
            return
        if self.desired_speed > self.app.servo.maxSpeed:
            self.desired_speed = self.app.servo.maxSpeed
        if self.desired_speed < -self.app.servo.maxSpeed:
            self.desired_speed = -self.app.servo.maxSpeed

        # Forward
        if self.enable_jog:
            self.app.servo.jogSpeed = self.desired_speed
            self.app.servo.servoEnable = 2

        # Reverse
        if self.enable_jog_reverse:
            self.app.servo.jogSpeed = -self.desired_speed
            self.app.servo.servoEnable = 2

        # Idle
        if not self.enable_jog_reverse and not self.enable_jog:
            self.app.servo.jogSpeed = 0
