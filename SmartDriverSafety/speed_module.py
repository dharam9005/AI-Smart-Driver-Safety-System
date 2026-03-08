"""
speed_module.py
---------------
Provides current vehicle speed.
- In a real deployment, replace get_current_speed() with a GPS / OBD-II read.
- For demo purposes the dashboard injects the slider value; this module is used
  by the CLI (main.py) fallback.
"""

import random

SPEED_LIMIT = 80  # km/h – legal limit used by risk engine


def get_current_speed(min_speed: int = 30, max_speed: int = 130) -> int:
    """Simulate a random speed in [min_speed, max_speed]."""
    return random.randint(min_speed, max_speed)


def is_overspeeding(speed: int) -> bool:
    return speed > SPEED_LIMIT
