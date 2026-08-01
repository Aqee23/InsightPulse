"""Deterministic, offline AI-analysis provider.

Derives plausible, structured insights from the caption using light heuristics
plus a caption-seeded RNG, so the same caption always yields the same result.
No network, no API key, no cost — ideal as the default and for tests.
"""

import hashlib
import random
import re

from app.application.interfaces.ai_provider import (
    AIProvider,
    AnalysisInput,
    AnalysisResult,
)
from app.domain.entities.engagement_level import EngagementLevel
from app.domain.entities.sentiment import Sentiment

_POSITIVE = (
    "love", "excited", "thrilled", "proud", "celebrat", "grateful", "amazing",
    "best", "win", "happy", "new", "launch", "thank", "milestone",
)
_NEGATIVE = (
    "sorry", "issue", "problem", "delay", "unfortunately", "apolog", "sad",
    "cancel", "down", "outage",
)
_TONES = (
    "professional", "casual", "inspirational", "humorous", "informative",
)
_CTA_PATTERNS = (
    ("link in bio", "Visit the link in bio"),
    ("shop now", "Shop now"),
    ("available now", "Shop now"),
    ("sign up", "Sign up"),
    ("learn more", "Learn more"),
    ("tell us", "Reply in the comments"),
    ("comment below", "Reply in the comments"),
    ("don't miss", "Act now"),
    ("swipe up", "Swipe up"),
)
_STOPWORDS = {
    "this", "that", "with", "your", "from", "have", "will", "just", "about",
    "here", "were", "they", "what", "when", "make", "them", "then", "than",
    "over", "into", "some", "more", "very", "been", "being", "there", "their",
    "our", "you", "for", "and", "the", "are",
}


def _seed(text: str) -> int:
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


class MockAIProvider(AIProvider):
    name = "mock"

    def analyze(self, content: AnalysisInput) -> AnalysisResult:
        caption = (content.caption or "").strip()
        low = caption.lower()
        rng = random.Random(_seed(low or content.platform))

        # Sentiment: keyword heuristic, else a deterministic lean.
        if any(w in low for w in _POSITIVE):
            sentiment = Sentiment.POSITIVE
        elif any(w in low for w in _NEGATIVE):
            sentiment = Sentiment.NEGATIVE
        elif caption:
            sentiment = rng.choice([Sentiment.POSITIVE, Sentiment.NEUTRAL])
        else:
            sentiment = Sentiment.NEUTRAL

        hashtags = re.findall(r"#\w+", caption)

        keywords: list[str] = []
        for word in re.findall(r"[a-zA-Z]{4,}", low):
            if word not in _STOPWORDS and word not in keywords:
                keywords.append(word)
        keywords = keywords[:6]

        if any(
            w in low
            for w in ("shop", "sale", "drop", "buy", "discount", "available", "link in bio")
        ):
            content_type = "promotional"
        elif any(w in low for w in ("how to", "tip", "learn", "guide", "tutorial")):
            content_type = "educational"
        elif any(w in low for w in ("behind the scenes", "team", "community", "thank")):
            content_type = "community"
        elif any(w in low for w in ("announc", "launch", "introduc", "coming", "new")):
            content_type = "announcement"
        else:
            content_type = rng.choice(("entertainment", "informational"))

        cta: str | None = None
        for pattern, label in _CTA_PATTERNS:
            if pattern in low:
                cta = label
                break

        signals = (
            (1 if cta else 0)
            + (1 if hashtags else 0)
            + (1 if content.media_type in ("video", "carousel") else 0)
            + (1 if len(caption) > 60 else 0)
        )
        if signals >= 3:
            engagement = EngagementLevel.HIGH
        elif signals >= 1:
            engagement = EngagementLevel.MEDIUM
        else:
            engagement = EngagementLevel.LOW

        tone = "promotional" if content_type == "promotional" else rng.choice(_TONES)

        snippet = caption[:100] + ("…" if len(caption) > 100 else "")
        summary = (
            f"A {sentiment.value} {content_type} post"
            + (f' about: "{snippet}".' if snippet else " with no caption.")
        )

        confidence = round(0.7 + rng.random() * 0.25, 2)

        return AnalysisResult(
            sentiment=sentiment,
            tone=tone,
            content_type=content_type,
            language="en",
            hashtags=hashtags,
            keywords=keywords,
            cta=cta,
            engagement_prediction=engagement,
            summary=summary,
            confidence_score=confidence,
        )
