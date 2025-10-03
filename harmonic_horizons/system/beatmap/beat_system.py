# pylint: disable=missing-function-docstring, missing-module-docstring
# harmonic_horizons/beat_system.py
from enum import Enum
from typing import Union
import bisect
import logging
from harmonic_horizons.system.exceptions import (
    InvalidBeatIndexError,
)
from harmonic_horizons.system.beatmap.initial_beatmap import CompressedBeatMap
from harmonic_horizons.system.beatmap.intermediate_beatmap import (
    IntermediateBeatMap,
)
from harmonic_horizons.system.beatmap.extended_beatmap import ExtendedBeatMap

# Configure logger for this module
logger = logging.getLogger(__name__)


class AltitudeMode(Enum):
    """Modes for handling queries outside defined vertices."""

    ERROR = "error"  # Raise InvalidBeatIndexError
    CLAMP = "clamp"  # Clamp to nearest altitude
    EXTRAPOLATE = "extrapolate"  # Extend linearly beyond edges


class BeatSystem:
    """Handles conversion between time (ms) and beat indices based on BPM and offset."""

    def __init__(self, bpm: float, offset: float = 0.0):
        logger.info("Initializing BeatSystem with BPM=%s, offset=%s ms", bpm, offset)
        self.bpm: float = bpm
        self.offset: float = offset  # in milliseconds
        logger.debug("Beat length calculated: %s ms", self.beat_length)

    @property
    def beat_length(self) -> float:
        """Length of one beat in milliseconds."""
        return (60.0 / self.bpm) * 1000

    def time_to_beat(self, t: float) -> float:
        """Convert time in milliseconds to beat index."""
        beat = (t - self.offset) / self.beat_length
        logger.debug("Converting time %s ms to beat %s", t, beat)
        return beat

    def beat_to_time(self, beat: float) -> float:
        """Convert beat index to time in milliseconds."""
        time = self.offset + beat * self.beat_length
        logger.debug("Converting beat %s to time %s ms", beat, time)
        return time

    def snap_time_to_beat(self, t: float) -> float:
        """Snap a given time to the nearest beat time."""
        original_beat = self.time_to_beat(t)
        snapped_beat = round(original_beat)
        snapped_time = self.beat_to_time(snapped_beat)
        logger.debug(
            "Snapping time %s ms (beat %s) to nearest beat %s (time %s ms)",
            t,
            original_beat,
            snapped_beat,
            snapped_time,
        )
        return snapped_time


def altitude_at(
    beatmap: Union[CompressedBeatMap, IntermediateBeatMap, ExtendedBeatMap],
    beat: float,
    mode: AltitudeMode = AltitudeMode.CLAMP,
) -> float:
    """Get the interpolated altitude at a specific beat index.
    Args:
        beatmap (Union[CompressedBeatMap, ExpandedBeatMap]): The beatmap to query.
        beat (float): The beat index to query.
        mode (AltitudeMode): Behavior when beat is outside defined vertices.
    Returns:
        float: The interpolated altitude.
    """
    logger.debug(
        "Querying altitude at beat %s with mode %s (beatmap has %d vertices, range %s-%s)",
        beat,
        mode.value,
        len(beatmap.vertices),
        beatmap.beat_indices[0] if beatmap.vertices else "N/A",
        beatmap.beat_indices[-1] if beatmap.vertices else "N/A",
    )

    index = bisect.bisect_right(beatmap.beat_indices, beat) - 1
    logger.debug("Binary search result: index=%d for beat %s", index, beat)

    # Case: before first vertex
    if index < 0:
        logger.debug(
            "Beat %s is before first vertex (beat %s)", beat, beatmap.beat_indices[0]
        )
        if mode == AltitudeMode.CLAMP:
            altitude = beatmap.altitudes[0]
            logger.debug("Clamping to first vertex altitude: %s", altitude)
            return altitude
        if mode == AltitudeMode.EXTRAPOLATE and len(beatmap.vertices) > 1:
            v1, v2 = beatmap.vertices[0], beatmap.vertices[1]
            t = (beat - v1.beat_index) / (v2.beat_index - v1.beat_index)
            altitude = v1.altitude + t * (v2.altitude - v1.altitude)
            logger.debug(
                "Extrapolating before first vertex: t=%s, altitude=%s (using vertices at beats %d and %d)",
                t,
                altitude,
                v1.beat_index,
                v2.beat_index,
            )
            return altitude
        logger.error("Beat %s is before first vertex and mode is ERROR", beat)
        raise InvalidBeatIndexError("Beat index before first vertex.")

    # Case: after last vertex
    if index >= len(beatmap.vertices) - 1:
        logger.debug(
            "Beat %s is after last vertex (beat %s)", beat, beatmap.beat_indices[-1]
        )
        if mode == AltitudeMode.CLAMP:
            altitude = beatmap.altitudes[-1]
            logger.debug("Clamping to last vertex altitude: %s", altitude)
            return altitude
        if mode == AltitudeMode.EXTRAPOLATE and len(beatmap.vertices) > 1:
            v1, v2 = beatmap.vertices[-2], beatmap.vertices[-1]
            t = (beat - v1.beat_index) / (v2.beat_index - v1.beat_index)
            altitude = v1.altitude + t * (v2.altitude - v1.altitude)
            logger.debug(
                "Extrapolating after last vertex: t=%s, altitude=%s (using vertices at beats %d and %d)",
                t,
                altitude,
                v1.beat_index,
                v2.beat_index,
            )
            return altitude
        logger.error("Beat %s is after last vertex and mode is ERROR", beat)
        raise InvalidBeatIndexError("Beat index after last vertex.")

    # Interpolate between v1 and v2
    v1, v2 = beatmap.vertices[index], beatmap.vertices[index + 1]
    t = (beat - v1.beat_index) / (v2.beat_index - v1.beat_index)
    altitude = v1.altitude + t * (v2.altitude - v1.altitude)
    logger.debug(
        "Interpolating between vertices: beat %d (alt %s) and beat %d (alt %s), t=%s, result=%s",
        v1.beat_index,
        v1.altitude,
        v2.beat_index,
        v2.altitude,
        t,
        altitude,
    )
    return altitude
