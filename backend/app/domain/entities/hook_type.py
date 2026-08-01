"""Marketing hook styles the generator can produce."""

from enum import Enum


class HookType(str, Enum):
    CURIOSITY = "curiosity"
    PROBLEM = "problem"
    QUESTION = "question"
    STORY = "story"
    EDUCATIONAL = "educational"
    AUTHORITY = "authority"
    FOMO = "fomo"
    EMOTIONAL = "emotional"
    BENEFIT = "benefit"
    STATISTIC = "statistic"
