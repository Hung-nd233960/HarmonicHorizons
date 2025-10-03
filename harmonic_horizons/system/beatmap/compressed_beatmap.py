# harmonic_horizons/system/beatmap/compressed_beatmap.py
# pylint: disable=missing-class-docstring,missing-function-docstring, missing-module-docstring
from dataclasses import dataclass
import logging
from harmonic_horizons.system.beatmap.vertices import InitialVertex
from harmonic_horizons.system.exceptions import (
    InvalidBeatIndexError,
    NoneVerticesError,
    InvalidBeatmapError,
)
from harmonic_horizons.system.beatmap.basic_beatmap import BasicBeatmap

# Configure logger for this module
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CompressedBeatMap(BasicBeatmap[InitialVertex]):
    """A collection of vertices defining a compressed beatmap.
    Attributes:
        vertices (Tuple[InitialVertex, ...]): A tuple of vertex instances.
        beat_indices (Tuple[int, ...]): A tuple of beat indices extracted from vertices.
        altitudes (Tuple[float, ...]): A tuple of altitudes extracted from vertices.
        validate (bool): Whether to validate the beatmap upon initialization.
    WARNING: The vertices here are turning points only and initial/final vertices.
    """

    def __post_init__(self) -> None:
        logger.info("Initializing CompressedBeatMap with %d vertices", len(self))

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
        if len(self) < 4:
            logger.error("Insufficient vertices: %d, minimum required: 4", len(self))
            raise InvalidBeatIndexError("At least 4 vertices are required.")
        logger.debug("Vertex count validation passed")

        # Duplicate beat index validation
        unique_beat_indices = set(self.beat_indices)
        if len(unique_beat_indices) != len(self):
            duplicates = [
                x for x in self.beat_indices if self.beat_indices.count(x) > 1
            ]
            logger.error("Duplicate beat indices found: %s", list(set(duplicates)))
            raise InvalidBeatIndexError("Duplicate beat indices are not allowed.")
        logger.debug("Duplicate beat index validation passed")

        # Even vertex count validation
        if len(self) % 2 != 0:
            logger.error("Odd number of vertices: %d, must be even", len(self))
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

            # Only ban triple flats
            if a == b == c:
                logger.error(
                    "Redundant vertices at beats %d, %d, %d: three consecutive vertices have the same altitude %s",
                    beat_a,
                    beat_b,
                    beat_c,
                    a,
                )
                raise InvalidBeatmapError(
                    f"Redundant vertices at beats {beat_a}, {beat_b}, {beat_c}: "
                    "three consecutive vertices have the same altitude."
                )

        logger.debug("Vertex pattern validation passed")
        logger.info("CompressedBeatMap validation completed successfully")
        logger.info(
            "CompressedBeatMap initialized successfully with %d vertices",
            len(self),
        )
