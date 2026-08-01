"""Strategy focus areas."""

from enum import Enum


class StrategyCategory(str, Enum):
    CONTENT = "content"
    ENGAGEMENT = "engagement"
    HASHTAGS = "hashtags"
    KEYWORDS = "keywords"
    POSTING_FREQUENCY = "posting_frequency"
    TIMING = "timing"
    CTA = "cta"
    CONTENT_MIX = "content_mix"
    AUDIENCE = "audience"
