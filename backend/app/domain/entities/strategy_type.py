"""Stop / Start / Continue classification for a strategy."""

from enum import Enum


class StrategyType(str, Enum):
    STOP = "stop"
    START = "start"
    CONTINUE = "continue"
