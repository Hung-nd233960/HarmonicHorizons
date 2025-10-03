# pylint: disable=missing-class-docstring,missing-function-docstring, C0209
from typing import Tuple, List
from dataclasses import field, dataclass
import logging
from harmonic_horizons.system.exceptions import (
    InvalidAltitudeError,
    InvalidBeatIndexError,
    NoneVerticesError,
    InvalidBeatmapError,
)

# Configure logger for this module
logger = logging.getLogger(__name__)


@dataclass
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
class CompressedBeatMap:
    """A collection of vertices defining a compressed beatmap.
    Attributes:
        vertices (Tuple[vertex, ...]): A tuple of vertex instances.
    WARNING: The vertices here are turning points only and initial/final vertices.
    """

    vertices: Tuple[InitialVertex, ...]
    beat_indices: Tuple[int, ...] = field(init=False)
    altitudes: Tuple[float, ...] = field(init=False)

    def __post_init__(self) -> None:
        logger.info(
            "Initializing CompressedBeatMap with %d vertices", len(self.vertices)
        )

        sorted_vertices = tuple(sorted(self.vertices, key=lambda v: v.beat_index))
        logger.debug(
            "Vertices sorted by beat index: %s", [v.beat_index for v in sorted_vertices]
        )

        object.__setattr__(self, "vertices", sorted_vertices)
        object.__setattr__(
            self, "beat_indices", tuple(v.beat_index for v in sorted_vertices)
        )
        object.__setattr__(
            self, "altitudes", tuple(v.altitude for v in sorted_vertices)
        )

        logger.debug("Beat indices: %s", self.beat_indices)
        logger.debug("Altitudes: %s", self.altitudes)

        logger.info("Starting beatmap validation")

        # Basic count validation
        if not self.vertices:
            logger.error("No vertices provided to beatmap")
            raise NoneVerticesError("BeatMap must contain at least four vertices.")
        if len(self.vertices) < 4:
            logger.error(
                "Insufficient vertices: %d, minimum required: 4", len(self.vertices)
            )
            raise InvalidBeatIndexError("At least 4 vertices are required.")
        logger.debug("Vertex count validation passed")

        # Duplicate beat index validation
        unique_beat_indices = set(self.beat_indices)
        if len(unique_beat_indices) != len(self.beat_indices):
            duplicates = [
                x for x in self.beat_indices if self.beat_indices.count(x) > 1
            ]
            logger.error("Duplicate beat indices found: %s", list(set(duplicates)))
            raise InvalidBeatIndexError("Duplicate beat indices are not allowed.")
        logger.debug("Duplicate beat index validation passed")

        # Even vertex count validation
        if len(self.vertices) % 2 != 0:
            logger.error("Odd number of vertices: %d, must be even", len(self.vertices))
            raise InvalidBeatIndexError("Number of vertices must be even.")
        logger.debug("Even vertex count validation passed")

        # Initial/final vertex slope validation
        if self.altitudes[0] != self.altitudes[1]:
            logger.error(
                "Initial vertices form a slope: %s != %s at beats %d, %d",
                self.altitudes[0],
                self.altitudes[1],
                self.beat_indices[0],
                self.beat_indices[1],
            )
            raise InvalidBeatIndexError("Initial vertices should not be a slope.")
        if self.altitudes[-1] != self.altitudes[-2]:
            logger.error(
                "Final vertices form a slope: %s != %s at beats %d, %d",
                self.altitudes[-2],
                self.altitudes[-1],
                self.beat_indices[-2],
                self.beat_indices[-1],
            )
            raise InvalidBeatIndexError("Final vertices should not be a slope.")
        logger.debug("Initial/final vertex slope validation passed")

        # Three consecutive vertices validation
        logger.debug("Validating vertex patterns")
        for i in range(len(self.altitudes) - 2):
            a, b, c = self.altitudes[i], self.altitudes[i + 1], self.altitudes[i + 2]
            beat_a, beat_b, beat_c = (
                self.beat_indices[i],
                self.beat_indices[i + 1],
                self.beat_indices[i + 2],
            )

            logger.debug(
                "Checking pattern at vertices %d-%d-%d: altitudes (%s, %s, %s)",
                i,
                i + 1,
                i + 2,
                a,
                b,
                c,
            )

            if a == b == c:
                logger.error(
                    "Redundant vertices at beats %d, %d, %d: three consecutive vertices have the same altitude %s",
                    beat_a,
                    beat_b,
                    beat_c,
                    a,
                )
                raise InvalidBeatmapError(
                    "Redundant vertices at beats %d, %d, %d: "
                    "three consecutive vertices have the same altitude."
                    % (beat_a, beat_b, beat_c)
                )
            if (a < b < c) or (a > b > c):
                logger.error(
                    "Monotonic slope at beats %d, %d, %d: altitudes (%s, %s, %s)",
                    beat_a,
                    beat_b,
                    beat_c,
                    a,
                    b,
                    c,
                )
                raise InvalidBeatmapError(
                    "Redundant vertices at beats %d, %d, %d: "
                    "three consecutive vertices form a monotonic slope."
                    % (beat_a, beat_b, beat_c)
                )
            if (a < b > c) or (a > b < c):
                logger.error(
                    "Invalid pattern at beats %d, %d, %d: altitudes (%s, %s, %s) - two consecutive slopes in opposite directions",
                    beat_a,
                    beat_b,
                    beat_c,
                    a,
                    b,
                    c,
                )
                raise InvalidBeatmapError(
                    "Invalid vertices at beats %d, %d, %d: "
                    "two consecutive slopes in opposite directions."
                    % (beat_a, beat_b, beat_c)
                )

        logger.debug("Vertex pattern validation passed")
        logger.info("CompressedBeatMap validation completed successfully")
        logger.info(
            "CompressedBeatMap initialized successfully with %d vertices",
            self.num_vertices,
        )

    @property
    def num_vertices(self) -> int:
        """Number of vertices in the beatmap."""
        return len(self.vertices)

    @classmethod
    def from_list(cls, vertices: List[InitialVertex]) -> "CompressedBeatMap":
        """Convenience constructor from a list of vertices."""
        logger.info(
            "Creating CompressedBeatMap from list of %d vertices", len(vertices)
        )
        logger.debug("Vertex beat indices: %s", [v.beat_index for v in vertices])
        return cls(tuple(vertices))
