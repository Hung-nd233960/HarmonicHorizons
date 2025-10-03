from dataclasses import dataclass
from enum import Enum, auto
from typing import List
from harmonic_horizons.system.beatmap.vertices import (
    ExtendedVertex,
    VertexClassification,
)


@dataclass
class Segment:
    """A segment of a beatmap, defined by entry and exit points."""

    start_vertex: ExtendedVertex
    end_vertex: ExtendedVertex
    score_marked: bool = False
    sustained = False

    def contains_fully(self, beat: float) -> bool:
        """Check if the segment contains the given beat."""
        return self.start_vertex.beat_index <= beat <= self.end_vertex.beat_index

    def contains_partially(self, beat: float, tolerance: float) -> bool:
        """Check if the segment contains the given beat within a tolerance."""
        if self.start_vertex.classification in [
            VertexClassification.ENTRY,
            VertexClassification.EXIT,
        ]:
            left_reduction = tolerance
        else:
            left_reduction = 0
        if self.end_vertex.classification in [
            VertexClassification.ENTRY,
            VertexClassification.EXIT,
        ]:
            right_reduction = tolerance
        else:
            right_reduction = 0
        return (
            (self.start_vertex.beat_index + left_reduction)
            <= beat
            <= (self.end_vertex.beat_index - right_reduction)
        )


class SegmentRead(Enum):
    CONT_FLAT = auto()
    CONT_MID = auto()
    JUMP_POINT = auto()
    BEFORE_START = auto()
    AFTER_END = auto()


class SegmentSequence:
    """A sequence of segments forming a complete beatmap."""

    def __init__(self, segments: List[Segment]) -> None:
        self.segments = segments

    def __iter__(self):
        return iter(self.segments)

    def __getitem__(self, index: int) -> Segment:
        return self.segments[index]

    def __len__(self) -> int:
        return len(self.segments)
