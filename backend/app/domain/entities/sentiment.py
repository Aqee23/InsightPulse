"""Sentiment classification for a post."""

from enum import Enum


class Sentiment(str, Enum):
    """Overall sentiment of a post's content."""

    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    MIXED = "mixed"
