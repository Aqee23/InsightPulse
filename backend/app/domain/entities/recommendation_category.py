"""Strategic recommendation categories."""

from enum import Enum


class RecommendationCategory(str, Enum):
    """The kinds of strategic recommendation the engine can produce."""

    CONTENT_STRATEGY = "content_strategy"
    POSTING_FREQUENCY = "posting_frequency"
    HASHTAGS = "hashtags"
    KEYWORDS = "keywords"
    CTA = "cta"
    BEST_POSTING_TIME = "best_posting_time"
    ENGAGEMENT = "engagement"
    CONTENT_MIX = "content_mix"
    SENTIMENT = "sentiment"
