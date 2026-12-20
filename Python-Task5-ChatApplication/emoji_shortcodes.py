"""
Emoji shortcode rendering.

Turns ``:smile:``-style shortcodes into Unicode emoji. Pure and unit tested.

Author: Sathwik Guntakala
"""

import re

SHORTCODES = {
    ":smile:": "\U0001F604",
    ":grin:": "\U0001F601",
    ":laughing:": "\U0001F602",
    ":wink:": "\U0001F609",
    ":heart:": "\u2764\ufe0f",
    ":thumbsup:": "\U0001F44D",
    ":+1:": "\U0001F44D",
    ":thumbsdown:": "\U0001F44E",
    ":fire:": "\U0001F525",
    ":tada:": "\U0001F389",
    ":rocket:": "\U0001F680",
    ":wave:": "\U0001F44B",
    ":ok:": "\U0001F44C",
    ":sad:": "\U0001F622",
    ":100:": "\U0001F4AF",
    ":eyes:": "\U0001F440",
    ":clap:": "\U0001F44F",
}

_PATTERN = re.compile("|".join(re.escape(code) for code in SHORTCODES))


def render(text):
    """Replace any known shortcodes in ``text`` with Unicode emoji."""
    if not text:
        return text
    return _PATTERN.sub(lambda m: SHORTCODES[m.group(0)], text)
