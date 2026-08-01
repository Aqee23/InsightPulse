"""Types of media a collected post can contain."""

from enum import Enum


class MediaType(str, Enum):
    """Kind of media attached to a post."""

    IMAGE = "image"
    VIDEO = "video"
    CAROUSEL = "carousel"  # multiple images/videos in one post
    TEXT = "text"  # text-only (e.g. some LinkedIn / Facebook posts)
