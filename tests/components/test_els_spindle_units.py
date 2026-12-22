"""The MM/IN display unit must not change the ELS spindle sync ratio."""
from fractions import Fraction

from test_els_servo_sync import rig  # noqa: F401  (fixture)


def test_spindle_ratio_is_the_same_in_mm_and_inches(rig):  # noqa: F811
    board, servo, spindle, _ = rig
    servo.elsMode = True
    spindle.spindleMode = True
    spindle.inputs[0].encoder_ppr = 1
    spindle.inputs[0].gear_ratio_num = 1
    spindle.inputs[0].gear_ratio_den = 1

    pushed = []
    for factor in (Fraction(1), Fraction(10, 254)):
        spindle.formats.factor = factor
        board.writes.clear()
        spindle._set_sync_ratio()
        pushed.append([(n, v) for n, v, _ in board.writes if n.startswith("scales.")])

    assert pushed[0] == pushed[1]
