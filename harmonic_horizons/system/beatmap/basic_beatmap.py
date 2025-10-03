from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from typing import Tuple, Union, Generic, TypeVar, Self, List
from harmonic_horizons.system.beatmap.vertices import InitialVertex, ExtendedVertex

VertexType = Union[InitialVertex, ExtendedVertex]
T = TypeVar("T", bound=VertexType)


@dataclass(frozen=True)
class BasicBeatmap(ABC, Generic[T]):
    """Basic Beatmap blueprint
    Attributes:
        vertices (Tuple[T, ...]): A tuple of vertex instances.
        beat_indices (Tuple[int, ...]): A tuple of beat indices extracted from vertices.
        altitudes (Tuple[float, ...]): A tuple of altitudes extracted from vertices.
        validate (bool): Whether to validate the beatmap upon initialization.
    """

    vertices: Tuple[T, ...]
    beat_indices: Tuple[int, ...] = field(init=False)
    altitudes: Tuple[float, ...] = field(init=False)
    validate: bool = field(default=False, compare=False)

    @abstractmethod
    def __post_init__(self) -> None:
        """Post-initialization processing to sort vertices and extract attributes."""

    def __iter__(self):
        return iter(self.vertices)

    def __getitem__(self, index: Union[int, slice]) -> Union[T, Tuple[T, ...]]:
        return self.vertices[index]

    def __len__(self) -> int:
        return len(self.vertices)

    @classmethod
    def from_list(cls, vertices_list: List[T]) -> Self:
        """Create a BasicBeatmap instance from a list of vertices."""
        return cls(vertices=tuple(vertices_list))
