# harmonic_horizons/system/beatmap/vertices.py
# pylint: disable=missing-module-docstring

from dataclasses import dataclass
from enum import Enum
import logging

from harmonic_horizons.system.exceptions import (
    InvalidAltitudeError,
    InvalidBeatIndexError,
)

logger = logging.getLogger(__name__)


class VertexClassification(Enum):
    """Enumeration of possible beat classifications."""

    START = "start"
    END = "end"
    ENTRY = "entry"
    EXIT = "exit"
    FLAT = "flat"
    MID = "mid"


@dataclass(frozen=True)
class InitialVertex:
    """
    A single beat vertex, defining one point in the beatmap.
    Attributes:
        beat_index (int): The beat index of the vertex (>=0).
        altitude (float): The normalized altitude, between 0.0 and 1.0.

    """

    beat_index: int
    altitude: float

    def __post_init__(self) -> None:
        logger.debug(
            "Creating InitialVertex: beat_index=%s, altitude=%s",
            self.beat_index,
            self.altitude,
        )

        if not 0.0 <= self.altitude <= 1.0:
            logger.error(
                "Invalid altitude %s for beat index %s", self.altitude, self.beat_index
            )
            raise InvalidAltitudeError("Altitude must be between 0.0 and 1.0.")
        if self.beat_index < 0:
            logger.error("Invalid beat index %s", self.beat_index)
            raise InvalidBeatIndexError("Beat index must be non-negative.")

        logger.debug("InitialVertex created successfully: %s", self)


@dataclass(frozen=True)
class ExtendedVertex(InitialVertex):
    """
    A single beat vertex, defining one point in the beatmap.
    Attributes:
        beat_index (int): The beat index of the vertex (>=0).
        altitude (float): The normalized altitude, between 0.0 and 1.0.
        classification (BeatClassification): The classification of the beat.
    """

    classification: VertexClassification

    def __post_init__(self) -> None:
        super().__post_init__()
        logger.debug(
            "Creating ExtendedVertex: beat_index=%s, altitude=%s, classification=%s",
            self.beat_index,
            self.altitude,
            self.classification,
        )
        if not isinstance(self.classification, VertexClassification):
            logger.error(
                "Invalid classification %s for beat index %s",
                self.classification,
                self.beat_index,
            )
            raise ValueError(
                "classification must be an instance of VertexClassification."
            )
        logger.debug("ExtendedVertex created successfully: %s", self)
