# harmonic_horizons/system/beatmap/extended_beatmap.py
# pylint: disable=missing-module-docstring
from dataclasses import dataclass, field
from typing import Tuple
import logging
from harmonic_horizons.system.beatmap.vertices import (
    ExtendedVertex,
    VertexClassification,
)
from harmonic_horizons.system.exceptions import (
    InvalidBeatmapError,
)
from harmonic_horizons.system.beatmap.basic_beatmap import (
    BasicBeatmap,
)
from harmonic_horizons.system.beatmap.intermediate_beatmap import (
    IntermediateBeatMap,
)
from harmonic_horizons.system.beatmap.beat_system import (
    altitude_at,
    AltitudeMode,
    BeatType,
)


# Configure logger for this module
logger = logging.getLogger(__name__)

ALLOWED_EXTENDED_TRANSITIONS = {
    VertexClassification.START: [VertexClassification.ENTRY, VertexClassification.FLAT],
    VertexClassification.ENTRY: [VertexClassification.EXIT, VertexClassification.MID],
    VertexClassification.EXIT: [VertexClassification.END, VertexClassification.FLAT],
    VertexClassification.END: [],
    VertexClassification.FLAT: [VertexClassification.FLAT, VertexClassification.ENTRY],
    VertexClassification.MID: [VertexClassification.MID, VertexClassification.EXIT],
}


@dataclass(frozen=True)
class ExtendedBeatMap(BasicBeatmap[ExtendedVertex]):
    """A collection of vertices defining an extended beatmap.
    Attributes:
        vertices (Tuple[ExtendedVertex, ...]): A tuple of vertex instances.
        validate (bool): Whether to validate the beatmap upon initialization.
    WARNING: The vertices here include all beats, not just turning points.
    """

    vertices: Tuple[ExtendedVertex, ...]
    beat_indices: Tuple[int, ...] = field(init=False)
    altitudes: Tuple[float, ...] = field(init=False)
    classifications: Tuple[VertexClassification, ...] = field(init=False)
    validate: bool = field(default=False, compare=False)

    def __post_init__(self) -> None:
        logger.info("Initializing ExtendedBeatMap with %d vertices", len(self))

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
            "ExtendedBeatMap initialized successfully with length %d", len(self)
        )

    def validator(self) -> None:
        """Validates the beatmap according to defined rules."""
        logger.debug("Starting extended beatmap validation")

        for i in range(len(self.vertices) - 1):
            current_class = self.classifications[i]
            next_class = self.classifications[i + 1]

            logger.debug(
                "Checking transition %d->%d: %s -> %s at beats %d -> %d",
                i,
                i + 1,
                current_class.value,
                next_class.value,
                self.beat_indices[i],
                self.beat_indices[i + 1],
            )

            if next_class not in ALLOWED_EXTENDED_TRANSITIONS[current_class]:
                logger.error(
                    "Invalid transition from %s to %s at index %d (beats %d -> %d)",
                    current_class.value,
                    next_class.value,
                    i,
                    self.beat_indices[i],
                    self.beat_indices[i + 1],
                )
                raise InvalidBeatmapError(
                    "Invalid transition from %s to %s at index %d."
                    % (current_class, next_class, i)
                )

        logger.debug("All extended beatmap validation checks passed")


def extend_beatmap(intermediate_map: "IntermediateBeatMap") -> "ExtendedBeatMap":
    """Converts an IntermediateBeatMap to an ExtendedBeatMap by filling in intermediate beats.
    Args:
        intermediate_map (IntermediateBeatMap): The intermediate beatmap to convert.
    Returns:
        ExtendedBeatMap: The resulting extended beatmap.
    """
    logger.info(
        "Converting IntermediateBeatMap to ExtendedBeatMap with %d vertices",
        len(intermediate_map.vertices),
    )

    vertices = []
    intermediate_beats_added = 0

    for i, vertex in enumerate(intermediate_map.vertices[:-1]):
        next_vertex = intermediate_map.vertices[i + 1]
        vertices.append(vertex)

        logger.debug(
            "Processing vertex pair %d->%d: beat %d (%s) -> beat %d (%s)",
            i,
            i + 1,
            vertex.beat_index,
            vertex.classification.value,
            next_vertex.beat_index,
            next_vertex.classification.value,
        )

        # range of intermediate beats
        beat_range = range(vertex.beat_index + 1, next_vertex.beat_index)
        if beat_range:
            logger.debug(
                "Processing %d intermediate beats: %s",
                len(beat_range),
                list(beat_range),
            )

        for b in beat_range:
            if (
                vertex.classification == VertexClassification.START
                and next_vertex.classification == VertexClassification.ENTRY
            ) or (
                vertex.classification == VertexClassification.EXIT
                and next_vertex.classification
                in [VertexClassification.END, VertexClassification.ENTRY]
            ):
                classification = VertexClassification.FLAT
                altitude = vertex.altitude
                logger.debug(
                    "Adding FLAT vertex at beat %d with altitude %s (%s -> %s transition)",
                    b,
                    altitude,
                    vertex.classification.value,
                    next_vertex.classification.value,
                )
            elif (
                vertex.classification == VertexClassification.ENTRY
                and next_vertex.classification == VertexClassification.EXIT
            ):
                classification = VertexClassification.MID
                altitude = altitude_at(
                    beatmap=intermediate_map,
                    beat=b,
                    mode=AltitudeMode.EXTRAPOLATE,
                    beat_type=BeatType.INT_BEAT,
                )
                logger.debug(
                    "Adding MID vertex at beat %d with calculated altitude %s (ENTRY -> EXIT transition)",
                    b,
                    altitude,
                )
            else:
                logger.debug(
                    "Skipping beat %d - transition %s -> %s not handled",
                    b,
                    vertex.classification.value,
                    next_vertex.classification.value,
                )
                continue

            vertices.append(
                ExtendedVertex(
                    beat_index=b, altitude=altitude, classification=classification
                )
            )
            intermediate_beats_added += 1

    # append last vertex
    vertices.append(intermediate_map.vertices[-1])
    logger.debug(
        "Appended final vertex: beat %d (%s)",
        intermediate_map.vertices[-1].beat_index,
        intermediate_map.vertices[-1].classification.value,
    )

    logger.info(
        "Extended beatmap creation completed: %d original vertices + %d intermediate beats = %d total vertices",
        len(intermediate_map),
        intermediate_beats_added,
        len(vertices),
    )

    extended_beatmap = ExtendedBeatMap(vertices=tuple(vertices))
    logger.info("ExtendedBeatMap conversion completed successfully")

    return extended_beatmap
