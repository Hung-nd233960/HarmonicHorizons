# harmonic_horizons/system/beatmap/intermediate_beatmap.py
# pylint: disable=missing-module-docstring
from dataclasses import dataclass, field
from typing import Tuple
import logging
from harmonic_horizons.system.exceptions import (
    InvalidBeatmapError,
)
from harmonic_horizons.system.beatmap.basic_beatmap import (
    BasicBeatmap,
)
from harmonic_horizons.system.beatmap.compressed_beatmap import CompressedBeatMap
from harmonic_horizons.system.beatmap.vertices import (
    ExtendedVertex,
    VertexClassification,
)

# Configure logger for this module
logger = logging.getLogger(__name__)


ALLOWED_INTERMEDIATE_TRANSITIONS = {
    VertexClassification.START: [VertexClassification.ENTRY],
    VertexClassification.ENTRY: [VertexClassification.EXIT],
    VertexClassification.EXIT: [
        VertexClassification.ENTRY,
        VertexClassification.END,
    ],
    VertexClassification.END: [],
}


@dataclass(frozen=True)
class IntermediateBeatMap(BasicBeatmap[ExtendedVertex]):
    """A collection of vertices defining an intermediate beatmap.
    Attributes:
        vertices (Tuple[ExtendedVertex, ...]): A tuple of vertex instances.
        beat_indices (Tuple[int, ...]): A tuple of beat indices extracted from vertices.
        altitudes (Tuple[float, ...]): A tuple of altitudes extracted from vertices.
        classifications (Tuple[VertexClassification, ...]): A tuple of vertex classifications.
        validate (bool): Whether to validate the beatmap upon initialization.
    WARNING: The vertices here are turning points only and initial/final vertices.
    """

    classifications: Tuple[VertexClassification, ...] = field(init=False)
    validate: bool = field(default=True, compare=False)

    def __post_init__(self) -> None:
        logger.info("Initializing IntermediateBeatMap with %d vertices", len(self))

        sorted_vertices = tuple(sorted(self, key=lambda v: v.beat_index))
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
            "IntermediateBeatMap initialized successfully with length %d", len(self)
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
        len(compressed_beatmap),
    )

    vertices = []
    n = len(compressed_beatmap)

    logger.debug("Processing %d vertices for classification", n)

    for i, vertex in enumerate(compressed_beatmap):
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
