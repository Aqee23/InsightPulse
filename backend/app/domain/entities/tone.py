"""Voice/tone applied to a generated hook."""

from enum import Enum


class Tone(str, Enum):
    PROFESSIONAL = "professional"
    FRIENDLY = "friendly"
    BOLD = "bold"
    LUXURY = "luxury"
    PLAYFUL = "playful"
