"""Speed text with a fixed number of digits, so the readout keeps one width.

The configured decimals apply below 10. Each further integer digit takes the
place of a decimal: x.xxx, xx.xx, xxx.x. Integer digits are never dropped, so a
value too large for the field widens it.
"""
import re

_NUMBER = re.compile(r"\{:(\+?)0?\.(\d+)f\}")


def format_speed(speed_format: str, value: float) -> str:
    """`speed_format` is a format string such as "{:+0.3f} m/min"."""
    found = _NUMBER.search(speed_format)
    if found is None:
        return speed_format.format(value)
    sign, decimals = found[1], int(found[2])
    for places in range(decimals, -1, -1):
        number = f"{value:{sign}.{places}f}"   # rounds first: 9.9999 is two digits
        if sum(c.isdigit() for c in number) <= decimals + 1:
            break
    return speed_format[:found.start()] + number + speed_format[found.end():]
