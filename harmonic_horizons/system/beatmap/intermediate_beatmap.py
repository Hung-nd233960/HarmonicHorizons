from dataclasses import dataclass, field
from typing import Tuple
from enum import Enum
import logging
from harmonic_horizons.system.exceptions import (
    InvalidAltitudeError,
    InvalidBeatIndexError,
    InvalidBeatmapError,
)
from harmonic_horizons.system.beatmap.initial_beatmap import CompressedBeatMap

# Configure logger for this module
logger = logging.getLogger(__name__)


class VertexClassification(Enum):
    """Enumeration of possible beat classifications."""

    START = "start"
    END = "end"
    ENTRY = "entry"
    EXIT = "exit"
    FLAT = "flat"
    MID = "mid"


ALLOWED_INTERMEDIATE_TRANSITIONS = {
    VertexClassification.START: [VertexClassification.ENTRY],
    VertexClassification.ENTRY: [VertexClassification.EXIT],
    VertexClassification.EXIT: [
        VertexClassification.ENTRY,
        VertexClassification.END,
    ],
    VertexClassification.END: [],
}


@dataclass
class ExtendedVertex:
    """
    A single beat vertex, defining one point in the beatmap.
    Attributes:
        beat_index (int): The beat index of the vertex (>=0).
        altitude (float): The normalized altitude, between 0.0 and 1.0.
        classification (BeatClassification): The classification of the beat.
    """

    beat_index: int
    altitude: float
    classification: VertexClassification

    def __post_init__(self) -> None:
        logger.debug(
            "Creating ExtendedVertex: beat_index=%s, altitude=%s, classification=%s",
            self.beat_index,
            self.altitude,
            self.classification,
        )

        if not 0.0 <= self.altitude <= 1.0:
            logger.error(
                "Invalid altitude %s for beat index %s", self.altitude, self.beat_index
            )
            raise InvalidAltitudeError("Altitude must be between 0.0 and 1.0.")
        if self.beat_index < 0:
            logger.error("Invalid beat index %s", self.beat_index)
            raise InvalidBeatIndexError("Beat index must be non-negative.")

        logger.debug("ExtendedVertex created successfully: %s", self)


@dataclass(frozen=True)
class IntermediateBeatMap:
    """A collection of vertices defining an intermediate beatmap.
    Attributes:
        vertices (Tuple[ExtendedVertex, ...]): A tuple of vertex instances.
        validate (bool): Whether to validate the beatmap upon initialization.
    WARNING: The vertices here are turning points only and initial/final vertices.
    """

    vertices: Tuple["ExtendedVertex", ...]
    beat_indices: Tuple[int, ...] = field(init=False)
    altitudes: Tuple[float, ...] = field(init=False)
    classifications: Tuple[VertexClassification, ...] = field(init=False)
    validate: bool = field(default=True, compare=False)

    def __post_init__(self) -> None:
        logger.info(
            "Initializing IntermediateBeatMap with %d vertices", len(self.vertices)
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
        object.__setattr__(
            self, "classifications", tuple(v.classification for v in sorted_vertices)
        )

        logger.debug("Beat indices: %s", self.beat_indices)
        logger.debug("Classifications: %s", [c.value for c in self.classifications])

        if self.validate:
            logger.info("Running beatmap validation")
            self.validator()
            logger.info("Beatmap validation passed")
        else:
            logger.warning("Beatmap validation skipped")

        logger.info(
            "IntermediateBeatMap initialized successfully with length %d", self.length
        )

    def validator(self) -> None:
        """Validates the beatmap according to defined rules."""
        logger.debug("Starting beatmap validation")

        # Check first vertex
        if self.classifications[0] != VertexClassification.START:
            logger.error(
                "First vertex has classification %s, expected START",
                self.classifications[0].value,
            )
            raise InvalidBeatmapError("First vertex must be classified as START.")
        logger.debug("First vertex START check passed")

        # Check last vertex
        if self.classifications[-1] != VertexClassification.END:
            logger.error(
                "Last vertex has classification %s, expected END",
                self.classifications[-1].value,
            )
            raise InvalidBeatmapError("Last vertex must be classified as END.")
        logger.debug("Last vertex END check passed")

        # Check for multiple start/end classifications
        start_count = self.classifications.count(VertexClassification.START)
        if start_count > 1:
            logger.error("Found %d START vertices, expected exactly 1", start_count)
            raise InvalidBeatmapError("There can only be one START vertex.")

        end_count = self.classifications.count(VertexClassification.END)
        if end_count > 1:
            logger.error("Found %d END vertices, expected exactly 1", end_count)
            raise InvalidBeatmapError("There can only be one END vertex.")
        logger.debug("Multiple START/END check passed")

        # Validate transitions between classifications
        logger.debug("Validating classification transitions")
        for i in range(len(self.classifications) - 1):
            curr, next_ = self.classifications[i], self.classifications[i + 1]
            if next_ not in ALLOWED_INTERMEDIATE_TRANSITIONS[curr]:
                logger.error(
                    "Invalid transition from %s at beat %d to %s at beat %d",
                    curr.value,
                    self.beat_indices[i],
                    next_.value,
                    self.beat_indices[i + 1],
                )
                raise InvalidBeatmapError(
                    f"Invalid transition from {curr.value} at beat {self.beat_indices[i]} "
                    f"to {next_.value} at beat {self.beat_indices[i+1]}"
                )
            logger.debug(
                "Transition %s -> %s at beats %d -> %d is valid",
                curr.value,
                next_.value,
                self.beat_indices[i],
                self.beat_indices[i + 1],
            )

        logger.debug("All validation checks passed")

    @property
    def length(self) -> int:
        """Returns the length of the beatmap in beats."""
        return len(self.beat_indices)


def compressed_to_intermediate_beatmap(
    compressed_beatmap: CompressedBeatMap,
) -> IntermediateBeatMap:
    """Converts a CompressedBeatMap to an IntermediateBeatMap by classifying vertices.
    Args:
        compressed_beatmap (CompressedBeatMap): The compressed beatmap to convert.
    Returns:
        IntermediateBeatMap: The resulting intermediate beatmap.
    """
    logger.info(
        "Converting CompressedBeatMap to IntermediateBeatMap with %d vertices",
        len(compressed_beatmap.vertices),
    )

    vertices = []
    n = len(compressed_beatmap.vertices)

    logger.debug("Processing %d vertices for classification", n)

    for i, vertex in enumerate(compressed_beatmap.vertices):
        if i == 0:
            classification = VertexClassification.START
        elif i == n - 1:
            classification = VertexClassification.END
        else:
            if i % 2 == 1:
                classification = VertexClassification.ENTRY
            else:
                classification = VertexClassification.EXIT

        logger.debug(
            "Vertex %d: beat_index=%d, altitude=%s, classification=%s",
            i,
            vertex.beat_index,
            vertex.altitude,
            classification.value,
        )

        extended_vertex = ExtendedVertex(
            beat_index=vertex.beat_index,
            altitude=vertex.altitude,
            classification=classification,
        )
        vertices.append(extended_vertex)

    logger.info("Successfully classified all vertices, creating IntermediateBeatMap")
    intermediate_beatmap = IntermediateBeatMap(vertices=tuple(vertices), validate=False)
    logger.info("Conversion completed successfully")

    return intermediate_beatmap
