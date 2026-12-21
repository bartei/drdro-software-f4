"""A latched jog is released when the board leaves jog mode or disconnects."""
import pytest

from dro.components.home.jogbar import JogBar


class _Servo:
    def __init__(self):
        self.servoEnable, self.jogSpeed, self.maxSpeed = 2, 100, 1000


class _Board:
    connected = True


class _App:
    def __init__(self):
        self.servo, self.board = _Servo(), _Board()


class _Bar:
    """Duck-typed JogBar whose latch properties re-run update_jog, as Kivy's do."""
    update_jog = JogBar.update_jog
    release_if_not_jogging = JogBar.release_if_not_jogging

    def __init__(self):
        self.app = _App()
        self.desired_speed = 100
        self._releasing = False
        self.enable_jog = self.enable_jog_reverse = False

    def __setattr__(self, name, value):
        changed = getattr(self, name, value) != value
        super().__setattr__(name, value)
        if changed and name.startswith("enable_jog"):
            self.update_jog(self, value)


@pytest.mark.parametrize("mode, connected", [(0, True), (1, True), (2, False)])
def test_latches_release_without_commanding_jog(mode, connected):
    bar = _Bar()
    bar.enable_jog = bar.enable_jog_reverse = True
    bar.app.servo.servoEnable, bar.app.board.connected = mode, connected

    bar.release_if_not_jogging()

    assert (bar.enable_jog, bar.enable_jog_reverse) == (False, False)
    assert bar.app.servo.servoEnable == mode      # never commanded back to 2
    assert bar.app.servo.jogSpeed == 0


def test_latch_stays_while_jogging():
    bar = _Bar()
    bar.enable_jog = True
    bar.release_if_not_jogging()
    assert bar.enable_jog is True
