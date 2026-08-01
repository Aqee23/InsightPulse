"""Prompt engineering for LLM-backed content analysis.

Kept separate from the provider so the prompt can evolve (and be tested)
independently of the transport. The contract here must stay in lock-step with
``AnalysisResult`` and the ``Sentiment`` / ``EngagementLevel`` enums.
"""

from app.application.interfaces.ai_provider import AnalysisInput

SYSTEM_PROMPT = (
    "You are an expert social-media content analyst. Analyze a single post and "
    "produce structured insights. Respond with a SINGLE JSON object and nothing "
    "else — no prose, no markdown, no code fences.\n\n"
    "The JSON object MUST contain exactly these keys:\n"
    '- "sentiment": one of "positive", "negative", "neutral", "mixed".\n'
    '- "tone": a short lowercase label for the writing tone (e.g. professional, '
    "casual, humorous, inspirational, promotional, informative).\n"
    '- "content_type": a short lowercase category (e.g. promotional, educational, '
    "entertainment, announcement, community, news).\n"
    '- "language": the caption\'s ISO 639-1 code (e.g. "en", "es"); use "en" if '
    "unclear.\n"
    '- "hashtags": array of hashtags actually present in the caption, each with '
    "its leading '#'. Empty array if none. Never invent hashtags.\n"
    '- "keywords": array of 3-8 salient lowercase keywords or topics (no '
    "stopwords, no '#').\n"
    '- "cta": the call-to-action as a short string, or null if there is none.\n'
    '- "engagement_prediction": one of "low", "medium", "high", based on hook '
    "strength, CTA, media type and clarity.\n"
    '- "summary": exactly one concise sentence describing the post.\n'
    '- "confidence_score": a number from 0.0 to 1.0 for your overall confidence.\n\n'
    "Rules: use ONLY the allowed enum values for sentiment and "
    "engagement_prediction; output must be valid, strictly-parseable JSON."
)

# One few-shot example pins the exact output shape for the model.
_EXAMPLE_INPUT = AnalysisInput(
    caption=(
        "Big news! Our new summer collection drops Friday. "
        "Shop the preview now - link in bio. #SummerVibes #NewDrop"
    ),
    platform="instagram",
    media_type="carousel",
    likes=1200,
    comments=45,
    shares=10,
)
_EXAMPLE_OUTPUT = (
    '{"sentiment": "positive", "tone": "promotional", '
    '"content_type": "promotional", "language": "en", '
    '"hashtags": ["#SummerVibes", "#NewDrop"], '
    '"keywords": ["summer collection", "new drop", "preview", "shop"], '
    '"cta": "Shop the preview via the link in bio", '
    '"engagement_prediction": "high", '
    '"summary": "An upbeat promotional post teasing a new summer collection '
    'with a shop call-to-action.", "confidence_score": 0.9}'
)


def format_post(content: AnalysisInput) -> str:
    """Render a post as the user-message payload for the model."""
    return (
        f"Platform: {content.platform}\n"
        f"Media type: {content.media_type}\n"
        f"Engagement: likes={content.likes}, comments={content.comments}, "
        f"shares={content.shares}, views={content.views}\n"
        f"Caption:\n{content.caption or '(no caption)'}"
    )


def build_messages(content: AnalysisInput) -> list[dict[str, str]]:
    """System + few-shot + the real post, ready for the chat API."""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": format_post(_EXAMPLE_INPUT)},
        {"role": "assistant", "content": _EXAMPLE_OUTPUT},
        {"role": "user", "content": format_post(content)},
    ]
