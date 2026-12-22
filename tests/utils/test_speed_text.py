import pytest

from dro.utils.speed_text import format_speed


@pytest.mark.parametrize("value, text", [
    (0.0, "+0.0000"), (0.95, "+0.9500"), (-0.95, "-0.9500"),
    (9.99994, "+9.9999"), (9.99996, "+10.000"),        # rounding carries a digit
    (12.5, "+12.500"), (123.456, "+123.46"), (-1234.56, "-1234.6"),
    (12345.6, "+12346"), (123456.0, "+123456"),        # widens rather than lie
])
def test_digit_count_stays_fixed(value, text):
    assert format_speed("{:+0.4f} m/min", value) == text + " m/min"


def test_configured_decimals_set_the_digit_count():
    assert format_speed("{:+0.3f} ft/min", 1.5) == "+1.500 ft/min"
    assert format_speed("{:+0.3f} ft/min", 150) == "+150.0 ft/min"


def test_other_formats_are_left_alone():
    assert format_speed("{} m/min", 5) == "5 m/min"
