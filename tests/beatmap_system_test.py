# pylint: disable=missing-class-docstring,missing-function-docstring, missing-module-docstring
# tests/beatmap_system_test.py
"""
Comprehensive tests for the beatmap system including:
- BeatSystem (time/beat conversions)
- CompressedBeatMap (initial beatmap with validation)
- IntermediateBeatMap (classified beatmap)
- ExtendedBeatMap (fully expanded beatmap)
- altitude_at function (interpolation)
"""
from typing import List
import random
import pytest

from harmonic_horizons.system.exceptions import (
    InvalidAltitudeError,
    InvalidBeatIndexError,
    NoneVerticesError,
    InvalidBeatmapError,
)
from harmonic_horizons.system.beatmap.vertices import (
    InitialVertex,
    ExtendedVertex,
    VertexClassification,
)

from harmonic_horizons.system.beatmap.compressed_beatmap import (
    CompressedBeatMap,
)
from harmonic_horizons.system.beatmap.intermediate_beatmap import (
    compressed_to_intermediate_beatmap,
    IntermediateBeatMap,
)
from harmonic_horizons.system.beatmap.extended_beatmap import (
    extend_beatmap,
)
from harmonic_horizons.system.beatmap.beat_system import (
    BeatSystem,
    AltitudeMode,
    BeatType,
    altitude_at,
)


# =============================================================================
# Fixtures and Helpers
# =============================================================================


@pytest.fixture
def basic_beat_system():
    """Standard beat system with 120 BPM, no offset."""
    return BeatSystem(bpm=120.0, offset=0.0)


@pytest.fixture
def offset_beat_system():
    """Beat system with offset for testing."""
    return BeatSystem(bpm=100.0, offset=500.0)


@pytest.fixture
def valid_initial_vertices():
    """Valid set of initial vertices for testing."""
    return [
        InitialVertex(0, 0.5),  # START - flat
        InitialVertex(2, 0.5),  # ENTRY - flat
        InitialVertex(4, 0.8),  # EXIT - peak
        InitialVertex(6, 0.8),  # ENTRY - flat
        InitialVertex(8, 0.7),  # EXIT - low
        InitialVertex(10, 0.7),  # END - flat
    ]


@pytest.fixture
def compressed_beatmap(valid_initial_vertices):
    """Valid compressed beatmap for testing."""
    return CompressedBeatMap.from_list(valid_initial_vertices)


@pytest.fixture
def intermediate_beatmap(compressed_beatmap):
    """Intermediate beatmap converted from compressed."""
    return compressed_to_intermediate_beatmap(compressed_beatmap)


@pytest.fixture
def extended_beatmap(intermediate_beatmap):
    """Extended beatmap with all beats filled in."""
    return extend_beatmap(intermediate_beatmap)


def create_simple_vertices() -> List[InitialVertex]:
    """Helper to create minimal valid vertices."""
    return [
        InitialVertex(0, 0.5),
        InitialVertex(1, 0.5),
        InitialVertex(3, 0.8),
        InitialVertex(5, 0.8),
    ]


# =============================================================================
# BeatSystem Tests
# =============================================================================


class TestBeatSystem:
    """Test the BeatSystem class for time/beat conversions."""

    def test_initialization(self):
        """Test BeatSystem initialization with various parameters."""
        bs = BeatSystem(bpm=120.0)
        assert bs.bpm == 120.0
        assert bs.offset == 0.0
        assert bs.beat_length == 500.0  # (60/120) * 1000

        bs_offset = BeatSystem(bpm=60.0, offset=1000.0)
        assert bs_offset.bpm == 60.0
        assert bs_offset.offset == 1000.0
        assert bs_offset.beat_length == 1000.0  # (60/60) * 1000

    def test_beat_length_calculation(self):
        """Test beat length calculation for various BPMs."""
        test_cases = [
            (60.0, 1000.0),  # 1 beat per second
            (120.0, 500.0),  # 2 beats per second
            (90.0, 666.6666666666666),  # 1.5 beats per second
            (200.0, 300.0),  # Fast tempo
        ]

        for bpm, expected_length in test_cases:
            bs = BeatSystem(bpm=bpm)
            assert abs(bs.beat_length - expected_length) < 1e-10

    def test_time_to_beat_conversion(self, basic_beat_system):
        """Test conversion from time to beat index."""
        bs = basic_beat_system

        # Time 0 -> Beat 0
        assert bs.time_to_beat(0.0) == 0.0

        # Time 500ms -> Beat 1 (at 120 BPM)
        assert bs.time_to_beat(500.0) == 1.0

        # Time 1000ms -> Beat 2
        assert bs.time_to_beat(1000.0) == 2.0

        # Fractional beats
        assert bs.time_to_beat(250.0) == 0.5
        assert bs.time_to_beat(750.0) == 1.5

    def test_beat_to_time_conversion(self, basic_beat_system):
        """Test conversion from beat index to time."""
        bs = basic_beat_system

        # Beat 0 -> Time 0
        assert bs.beat_to_time(0.0) == 0.0

        # Beat 1 -> Time 500ms (at 120 BPM)
        assert bs.beat_to_time(1.0) == 500.0

        # Beat 2 -> Time 1000ms
        assert bs.beat_to_time(2.0) == 1000.0

        # Fractional beats
        assert bs.beat_to_time(0.5) == 250.0
        assert bs.beat_to_time(1.5) == 750.0

    def test_time_to_beat_with_offset(self, offset_beat_system):
        """Test time to beat conversion with offset."""
        bs = offset_beat_system  # BPM=100, offset=500ms

        # Beat length = 600ms at 100 BPM
        assert bs.beat_length == 600.0

        # Time 500ms (offset) -> Beat 0
        assert bs.time_to_beat(500.0) == 0.0

        # Time 1100ms (offset + 600ms) -> Beat 1
        assert bs.time_to_beat(1100.0) == 1.0

        # Time before offset should give negative beat
        assert bs.time_to_beat(200.0) == -0.5

    def test_beat_to_time_with_offset(self, offset_beat_system):
        """Test beat to time conversion with offset."""
        bs = offset_beat_system  # BPM=100, offset=500ms

        # Beat 0 -> Time 500ms (offset)
        assert bs.beat_to_time(0.0) == 500.0

        # Beat 1 -> Time 1100ms (offset + 600ms)
        assert bs.beat_to_time(1.0) == 1100.0

        # Negative beat -> Time before offset
        assert bs.beat_to_time(-1.0) == -100.0

    def test_snap_time_to_beat(self, basic_beat_system):
        """Test snapping time to nearest beat."""
        bs = basic_beat_system

        # Exact beat times should remain unchanged
        assert bs.snap_time_to_beat(0.0) == 0.0
        assert bs.snap_time_to_beat(500.0) == 500.0
        assert bs.snap_time_to_beat(1000.0) == 1000.0

        # Times should snap to nearest beat
        assert bs.snap_time_to_beat(249.0) == 0.0  # Closer to beat 0
        assert bs.snap_time_to_beat(251.0) == 500.0  # Closer to beat 1
        assert (
            bs.snap_time_to_beat(750.0) == 1000.0
        )  # Closer to beat 2 (750 is exactly midway, rounds up)
        assert bs.snap_time_to_beat(751.0) == 1000.0  # Closer to beat 2

    def test_round_trip_conversions(self, basic_beat_system, offset_beat_system):
        """Test that conversions are reversible."""
        test_times = [0.0, 250.5, 500.0, 1234.5, 2000.0]
        test_beats = [0.0, 0.5, 1.0, 2.468, 4.0]

        for bs in [basic_beat_system, offset_beat_system]:
            # Time -> Beat -> Time
            for time in test_times:
                beat = bs.time_to_beat(time)
                converted_time = bs.beat_to_time(beat)
                assert abs(converted_time - time) < 1e-10

            # Beat -> Time -> Beat
            for beat in test_beats:
                time = bs.beat_to_time(beat)
                converted_beat = bs.time_to_beat(time)
                assert abs(converted_beat - beat) < 1e-10


# =============================================================================
# InitialVertex Tests
# =============================================================================


class TestInitialVertex:
    """Test the InitialVertex class."""

    def test_valid_vertex_creation(self):
        """Test creating valid vertices."""
        vertex = InitialVertex(0, 0.0)
        assert vertex.beat_index == 0
        assert vertex.altitude == 0.0

        vertex = InitialVertex(10, 1.0)
        assert vertex.beat_index == 10
        assert vertex.altitude == 1.0

        vertex = InitialVertex(5, 0.5)
        assert vertex.beat_index == 5
        assert vertex.altitude == 0.5

    def test_invalid_altitude_raises_error(self):
        """Test that invalid altitudes raise errors."""
        with pytest.raises(InvalidAltitudeError):
            InitialVertex(0, -0.1)

        with pytest.raises(InvalidAltitudeError):
            InitialVertex(0, 1.1)

        with pytest.raises(InvalidAltitudeError):
            InitialVertex(0, -1.0)

        with pytest.raises(InvalidAltitudeError):
            InitialVertex(0, 2.0)

    def test_invalid_beat_index_raises_error(self):
        """Test that negative beat indices raise errors."""
        with pytest.raises(InvalidBeatIndexError):
            InitialVertex(-1, 0.5)

        with pytest.raises(InvalidBeatIndexError):
            InitialVertex(-10, 0.0)

    def test_edge_case_altitudes(self):
        """Test edge case altitudes (exactly 0.0 and 1.0)."""
        # These should be valid
        vertex_min = InitialVertex(0, 0.0)
        assert vertex_min.altitude == 0.0

        vertex_max = InitialVertex(0, 1.0)
        assert vertex_max.altitude == 1.0


# =============================================================================
# CompressedBeatMap Tests
# =============================================================================


class TestCompressedBeatMap:
    """Test the CompressedBeatMap class and its validation."""

    def test_valid_beatmap_creation(self, valid_initial_vertices):
        """Test creating a valid compressed beatmap."""
        beatmap = CompressedBeatMap.from_list(valid_initial_vertices)
        assert len(beatmap) == 6
        assert beatmap.beat_indices == (0, 2, 4, 6, 8, 10)
        assert beatmap.altitudes == (0.5, 0.5, 0.8, 0.8, 0.7, 0.7)

    def test_vertices_are_sorted(self):
        """Test that vertices are sorted by beat index."""
        vertices = [
            InitialVertex(6, 0.8),
            InitialVertex(8, 0.5),
            InitialVertex(2, 0.5),
            InitialVertex(0, 0.5),
            InitialVertex(4, 0.8),
            InitialVertex(10, 0.5),
        ]
        beatmap = CompressedBeatMap.from_list(vertices)
        assert beatmap.beat_indices == (0, 2, 4, 6, 8, 10)

    def test_empty_vertices_raises_error(self):
        """Test that empty vertex list raises error."""
        with pytest.raises(NoneVerticesError):
            CompressedBeatMap(tuple())

    def test_insufficient_vertices_raises_error(self):
        """Test that less than 4 vertices raises error."""
        insufficient_vertices = [
            InitialVertex(0, 0.5),
            InitialVertex(2, 0.5),
            InitialVertex(4, 0.8),
        ]
        with pytest.raises(InvalidBeatIndexError):
            CompressedBeatMap.from_list(insufficient_vertices)

    def test_duplicate_beat_indices_raises_error(self):
        """Test that duplicate beat indices raise error."""
        duplicate_vertices = [
            InitialVertex(0, 0.5),
            InitialVertex(2, 0.5),
            InitialVertex(2, 0.8),  # Duplicate beat index
            InitialVertex(4, 0.8),
        ]
        with pytest.raises(InvalidBeatIndexError):
            CompressedBeatMap.from_list(duplicate_vertices)

    def test_odd_vertex_count_raises_error(self):
        """Test that odd number of vertices raises error."""
        odd_vertices = [
            InitialVertex(0, 0.5),
            InitialVertex(2, 0.5),
            InitialVertex(4, 0.8),
            InitialVertex(6, 0.2),
            InitialVertex(8, 0.7),  # 5 vertices (odd)
        ]
        with pytest.raises(InvalidBeatIndexError):
            CompressedBeatMap.from_list(odd_vertices)

    def test_initial_vertices_slope_raises_error(self):
        """Test that initial vertices forming a slope raise error."""
        slope_vertices = [
            InitialVertex(0, 0.3),  # Different from next
            InitialVertex(2, 0.5),  # Creates slope
            InitialVertex(4, 0.8),
            InitialVertex(6, 0.8),
        ]
        with pytest.raises(InvalidBeatIndexError):
            CompressedBeatMap.from_list(slope_vertices)

    def test_final_vertices_slope_raises_error(self):
        """Test that final vertices forming a slope raise error."""
        slope_vertices = [
            InitialVertex(0, 0.5),
            InitialVertex(2, 0.5),
            InitialVertex(4, 0.8),
            InitialVertex(6, 0.2),  # Different from previous - creates slope
        ]
        with pytest.raises(InvalidBeatIndexError):
            CompressedBeatMap.from_list(slope_vertices)

    def test_redundant_vertices_same_altitude_raises_error(self):
        """Test that three consecutive vertices with same altitude raise error."""
        redundant_vertices = [
            InitialVertex(0, 0.5),
            InitialVertex(2, 0.5),
            InitialVertex(4, 0.8),
            InitialVertex(6, 0.8),
            InitialVertex(8, 0.8),  # Three consecutive with same altitude
            InitialVertex(10, 0.8),
        ]
        with pytest.raises(InvalidBeatmapError):
            CompressedBeatMap.from_list(redundant_vertices)

    def test_valid_complex_beatmap(self):
        """Test a more complex but valid beatmap."""
        vertices = [
            InitialVertex(0, 0.5),  # START - flat
            InitialVertex(4, 0.5),  # ENTRY - flat
            InitialVertex(8, 0.9),  # EXIT - high
            InitialVertex(12, 0.9),  # ENTRY - low
            InitialVertex(16, 0.3),  # EXIT - mid-low
            InitialVertex(20, 0.7),  # ENTRY - mid-high
            InitialVertex(24, 0.8),  # EXIT - high
            InitialVertex(28, 0.8),  # END - flat
        ]
        beatmap = CompressedBeatMap.from_list(vertices)
        assert len(beatmap) == 8
        assert all(0.0 <= alt <= 1.0 for alt in beatmap.altitudes)


# =============================================================================
# IntermediateBeatMap Tests
# =============================================================================


class TestIntermediateBeatMap:
    """Test the IntermediateBeatMap class and conversions."""

    def test_intermediate_beatmap_creation(self, intermediate_beatmap):
        """Test creating intermediate beatmap."""
        assert len(intermediate_beatmap) == 6
        expected_classifications = [
            VertexClassification.START,
            VertexClassification.ENTRY,
            VertexClassification.EXIT,
            VertexClassification.ENTRY,
            VertexClassification.EXIT,
            VertexClassification.END,
        ]
        assert list(intermediate_beatmap.classifications) == expected_classifications

    def test_conversion_from_compressed(self, compressed_beatmap):
        """Test conversion from compressed to intermediate beatmap."""
        intermediate = compressed_to_intermediate_beatmap(compressed_beatmap)

        # Should have same number of vertices
        assert len(intermediate) == len(compressed_beatmap)

        # Should preserve beat indices and altitudes
        assert intermediate.beat_indices == compressed_beatmap.beat_indices
        assert intermediate.altitudes == compressed_beatmap.altitudes

        # First should be START, last should be END
        assert intermediate.classifications[0] == VertexClassification.START
        assert intermediate.classifications[-1] == VertexClassification.END

    def test_classification_pattern(self):
        """Test that classification follows expected pattern."""
        vertices = create_simple_vertices()
        compressed = CompressedBeatMap.from_list(vertices)
        intermediate = compressed_to_intermediate_beatmap(compressed)

        expected_pattern = [
            VertexClassification.START,  # Index 0
            VertexClassification.ENTRY,  # Index 1 (odd)
            VertexClassification.EXIT,  # Index 2 (even)
            VertexClassification.END,  # Index 3 (last)
        ]
        assert list(intermediate.classifications) == expected_pattern

    def test_invalid_start_classification_raises_error(self):
        """Test that non-START first vertex raises error."""
        vertices = [
            ExtendedVertex(0, 0.5, VertexClassification.ENTRY),  # Wrong start
            ExtendedVertex(2, 0.8, VertexClassification.EXIT),
            ExtendedVertex(4, 0.2, VertexClassification.END),
        ]
        with pytest.raises(InvalidBeatmapError):
            IntermediateBeatMap(tuple(vertices))

    def test_invalid_end_classification_raises_error(self):
        """Test that non-END last vertex raises error."""
        vertices = [
            ExtendedVertex(0, 0.5, VertexClassification.START),
            ExtendedVertex(2, 0.8, VertexClassification.ENTRY),
            ExtendedVertex(4, 0.2, VertexClassification.ENTRY),  # Wrong end
        ]
        with pytest.raises(InvalidBeatmapError):
            IntermediateBeatMap(tuple(vertices))

    def test_multiple_start_vertices_raises_error(self):
        """Test that multiple START vertices raise error."""
        vertices = [
            ExtendedVertex(0, 0.5, VertexClassification.START),
            ExtendedVertex(2, 0.8, VertexClassification.START),  # Second START
            ExtendedVertex(4, 0.2, VertexClassification.END),
        ]
        with pytest.raises(InvalidBeatmapError):
            IntermediateBeatMap(tuple(vertices))

    def test_multiple_end_vertices_raises_error(self):
        """Test that multiple END vertices raise error."""
        vertices = [
            ExtendedVertex(0, 0.5, VertexClassification.START),
            ExtendedVertex(2, 0.8, VertexClassification.END),  # First END
            ExtendedVertex(4, 0.2, VertexClassification.END),  # Second END
        ]
        with pytest.raises(InvalidBeatmapError):
            IntermediateBeatMap(tuple(vertices))

    def test_invalid_transition_raises_error(self):
        """Test that invalid transitions raise error."""
        # START can only go to ENTRY, not directly to EXIT
        vertices = [
            ExtendedVertex(0, 0.5, VertexClassification.START),
            ExtendedVertex(2, 0.8, VertexClassification.EXIT),  # Invalid transition
            ExtendedVertex(4, 0.2, VertexClassification.END),
        ]
        with pytest.raises(InvalidBeatmapError):
            IntermediateBeatMap(tuple(vertices))

    def test_validation_can_be_skipped(self):
        """Test that validation can be skipped during creation."""
        # This would normally be invalid, but validation is skipped
        vertices = [
            ExtendedVertex(0, 0.5, VertexClassification.ENTRY),  # Wrong start
            ExtendedVertex(2, 0.8, VertexClassification.START),  # Wrong order
        ]
        # Should not raise error when validate=False
        beatmap = IntermediateBeatMap(tuple(vertices), validate=False)
        assert len(beatmap) == 2


# =============================================================================
# ExtendedBeatMap Tests
# =============================================================================


class TestExtendedBeatMap:
    """Test the ExtendedBeatMap class and expansion."""

    def test_extended_beatmap_creation(self, extended_beatmap):
        """Test creating extended beatmap from intermediate."""
        # Should have more vertices than the intermediate (filled gaps)
        assert len(extended_beatmap) >= 6  # At least original vertices

        # Should start with START and end with END
        assert extended_beatmap.classifications[0] == VertexClassification.START
        assert extended_beatmap.classifications[-1] == VertexClassification.END

    def test_flat_vertices_added_correctly(self):
        """Test that FLAT vertices are added in appropriate transitions."""
        vertices = [
            ExtendedVertex(0, 0.5, VertexClassification.START),
            ExtendedVertex(4, 0.8, VertexClassification.ENTRY),  # Gap of 3 beats
            ExtendedVertex(6, 0.8, VertexClassification.END),
        ]
        intermediate = IntermediateBeatMap(tuple(vertices), validate=False)
        extended = extend_beatmap(intermediate)

        # Should have added FLAT vertices at beats 1, 2, 3 with altitude 0.5
        flat_vertices = [
            v
            for v in extended.vertices
            if v.classification == VertexClassification.FLAT
        ]
        assert len(flat_vertices) == 3
        assert all(v.altitude == 0.5 for v in flat_vertices)
        assert [v.beat_index for v in flat_vertices] == [1, 2, 3]

    def test_mid_vertices_added_correctly(self):
        """Test that MID vertices are added with interpolated altitudes."""
        vertices = [
            ExtendedVertex(0, 0.0, VertexClassification.START),
            ExtendedVertex(1, 0.0, VertexClassification.ENTRY),
            ExtendedVertex(5, 1.0, VertexClassification.EXIT),  # Gap of 3 beats
            ExtendedVertex(6, 1.0, VertexClassification.END),
        ]
        intermediate = IntermediateBeatMap(tuple(vertices), validate=False)
        extended = extend_beatmap(intermediate)

        # Should have added MID vertices at beats 2, 3, 4 with interpolated altitudes
        mid_vertices = [
            v for v in extended.vertices if v.classification == VertexClassification.MID
        ]
        assert len(mid_vertices) == 3

        # Check interpolation: from (1, 0.0) to (5, 1.0)
        expected_altitudes = [0.25, 0.5, 0.75]  # Linear interpolation
        actual_altitudes = [v.altitude for v in mid_vertices]
        assert actual_altitudes == expected_altitudes

    def test_no_vertices_added_for_adjacent_beats(self):
        """Test that no intermediate vertices are added for adjacent beats."""
        vertices = [
            ExtendedVertex(0, 0.5, VertexClassification.START),
            ExtendedVertex(1, 0.8, VertexClassification.ENTRY),  # Adjacent to previous
            ExtendedVertex(2, 0.2, VertexClassification.EXIT),  # Adjacent to previous
            ExtendedVertex(3, 0.2, VertexClassification.END),  # Adjacent to previous
        ]
        intermediate = IntermediateBeatMap(tuple(vertices), validate=False)
        extended = extend_beatmap(intermediate)

        # Should have same number of vertices (no gaps to fill)
        assert len(extended) == len(intermediate)

    def test_complex_extension_scenario(self):
        """Test a complex extension scenario with multiple gaps."""

        vertices = [
            ExtendedVertex(0, 0.5, VertexClassification.START),
            ExtendedVertex(3, 0.5, VertexClassification.ENTRY),
            ExtendedVertex(7, 0.8, VertexClassification.EXIT),  # Gap of 1 beat
            ExtendedVertex(10, 0.8, VertexClassification.ENTRY),  # Gap of 3 beats
            ExtendedVertex(12, 0.7, VertexClassification.EXIT),  # Gap of 1 beat
            ExtendedVertex(20, 0.7, VertexClassification.END),
        ]
        intermediate = IntermediateBeatMap(vertices=tuple(vertices), validate=True)
        print(intermediate.vertices)
        extended = extend_beatmap(intermediate)

        # Count different vertex types
        flat_count = sum(
            1
            for v in extended.vertices
            if v.classification == VertexClassification.FLAT
        )
        mid_count = sum(
            1 for v in extended.vertices if v.classification == VertexClassification.MID
        )

        # flat: 1, 2, 8, 9, 13, 14, 15, 16, 17, 18, 19 (11 total)
        # mid: 4, 5, 6 (3 total),  11 (1 total)
        assert flat_count == 11
        assert mid_count == 4


# =============================================================================
# altitude_at Function Tests
# =============================================================================


class TestAltitudeAt:
    """Test the altitude_at interpolation function."""

    def test_exact_vertex_altitude(self, compressed_beatmap):
        """Test that exact vertex positions return correct altitudes."""
        # Test exact matches
        assert altitude_at(compressed_beatmap, 0) == 0.5
        assert altitude_at(compressed_beatmap, 2) == 0.5
        assert altitude_at(compressed_beatmap, 4) == 0.8
        assert altitude_at(compressed_beatmap, 6) == 0.8
        assert altitude_at(compressed_beatmap, 8) == 0.7
        assert altitude_at(compressed_beatmap, 10) == 0.7

    def test_interpolation_between_vertices(self, compressed_beatmap):
        """Test linear interpolation between vertices with both BeatType modes."""
        # The compressed_beatmap fixture has vertices at: (0,0.5), (2,0.5), (4,0.8), (6,0.8), (8,0.7), (10,0.7)

        # Test interpolation between beats 4 (alt=0.8) and 6 (alt=0.8) - should be flat
        result_float = altitude_at(
            compressed_beatmap, 5.0, beat_type=BeatType.FLOAT_BEAT
        )
        result_int = altitude_at(compressed_beatmap, 5.0, beat_type=BeatType.INT_BEAT)
        assert result_float == 0.8
        assert result_int == 0.8

        # Test interpolation between beats 6 (alt=0.8) and 8 (alt=0.7)
        # At beat 7 (midpoint): (0.8 + 0.7) / 2 = 0.75
        result_float = altitude_at(
            compressed_beatmap, 7.0, beat_type=BeatType.FLOAT_BEAT
        )
        result_int = altitude_at(compressed_beatmap, 7.0, beat_type=BeatType.INT_BEAT)
        assert result_float == 0.75
        assert result_int == 0.75

        # Test fractional interpolation between beats 6 (alt=0.8) and 8 (alt=0.7)
        # At beat 6.25: Linear interpolation from (6,0.8) to (8,0.7)
        # t = (6.25 - 6) / (8 - 6) = 0.25 / 2 = 0.125
        # altitude = 0.8 + 0.125 * (0.7 - 0.8) = 0.8 + 0.125 * (-0.1) = 0.8 - 0.0125 = 0.7875
        result_float = altitude_at(
            compressed_beatmap, 6.25, beat_type=BeatType.FLOAT_BEAT
        )
        result_int = altitude_at(compressed_beatmap, 6.25, beat_type=BeatType.INT_BEAT)
        expected_float = 0.7875
        assert abs(result_float - expected_float) < 1e-10
        assert result_int == 0.79  # Should round 0.7875 to 0.79

        # Test interpolation that requires rounding for INT_BEAT mode
        # At beat 6.333...: Linear interpolation from (6,0.8) to (8,0.7)
        # t = (6.333... - 6) / (8 - 6) = (1/3) / 2 = 1/6
        # altitude = 0.8 + (1/6) * (0.7 - 0.8) = 0.8 + (1/6) * (-0.1) = 0.8 - 0.1/6 ≈ 0.76666...
        beat_pos = 6 + 1 / 3  # 6.333...
        result_float = altitude_at(
            compressed_beatmap, beat_pos, beat_type=BeatType.FLOAT_BEAT
        )
        result_int = altitude_at(
            compressed_beatmap, beat_pos, beat_type=BeatType.INT_BEAT
        )

        # Calculate expected value with proper interpolation formula
        t = (beat_pos - 6) / (8 - 6)  # t = (1/3) / 2 = 1/6
        expected_float = 0.8 + t * (0.7 - 0.8)  # 0.8 - 0.1/6 ≈ 0.76666...
        assert (
            abs(result_float - expected_float) < 1e-14
        )  # More appropriate tolerance for float precision
        assert result_int == round(expected_float, 2)  # Should be 0.77

    def test_clamp_mode_before_first_vertex(self, compressed_beatmap):
        """Test CLAMP mode for beats before first vertex."""
        result = altitude_at(compressed_beatmap, -1.0, AltitudeMode.CLAMP)
        assert result == 0.5  # Should clamp to first altitude

        result = altitude_at(compressed_beatmap, -10.0, AltitudeMode.CLAMP)
        assert result == 0.5

    def test_clamp_mode_after_last_vertex(self, compressed_beatmap):
        """Test CLAMP mode for beats after last vertex."""
        result = altitude_at(compressed_beatmap, 15.0, AltitudeMode.CLAMP)
        assert result == 0.7  # Should clamp to last altitude

        result = altitude_at(compressed_beatmap, 100.0, AltitudeMode.CLAMP)
        assert result == 0.7

    def test_error_mode_before_first_vertex(self, compressed_beatmap):
        """Test ERROR mode for beats before first vertex."""
        with pytest.raises(InvalidBeatIndexError):
            altitude_at(compressed_beatmap, -1.0, AltitudeMode.ERROR)

    def test_error_mode_after_last_vertex(self, compressed_beatmap):
        """Test ERROR mode for beats after last vertex."""
        with pytest.raises(InvalidBeatIndexError):
            altitude_at(compressed_beatmap, 15.0, AltitudeMode.ERROR)

    def test_extrapolate_mode_before_first_vertex(self, compressed_beatmap):
        """Test EXTRAPOLATE mode for beats before first vertex."""
        # Extrapolate using first two vertices: (0, 0.5) and (2, 0.5)
        # Since they have same altitude, extrapolation should give same altitude
        result_float = altitude_at(
            compressed_beatmap, -2.0, AltitudeMode.EXTRAPOLATE, BeatType.FLOAT_BEAT
        )
        result_int = altitude_at(
            compressed_beatmap, -2.0, AltitudeMode.EXTRAPOLATE, BeatType.INT_BEAT
        )
        assert result_float == 0.5
        assert result_int == 0.5

    def test_extrapolate_mode_after_last_vertex(self, compressed_beatmap):
        """Test EXTRAPOLATE mode for beats after last vertex."""
        # Extrapolate using last two vertices: (8, 0.7) and (10, 0.7)
        # Since they have same altitude, extrapolation should give same altitude
        result_float = altitude_at(
            compressed_beatmap, 12.0, AltitudeMode.EXTRAPOLATE, BeatType.FLOAT_BEAT
        )
        result_int = altitude_at(
            compressed_beatmap, 12.0, AltitudeMode.EXTRAPOLATE, BeatType.INT_BEAT
        )
        assert result_float == 0.7
        assert result_int == 0.7

    def test_extrapolate_with_slope(self):
        """Test extrapolation with actual slope."""
        vertices = [
            InitialVertex(0, 0.0),
            InitialVertex(2, 0.0),
            InitialVertex(4, 1.0),
            InitialVertex(6, 1.0),
        ]
        beatmap = CompressedBeatMap.from_list(vertices)

        # Extrapolate before: using (0, 0.0) and (2, 0.0) -> should be 0.0
        result = altitude_at(beatmap, -2.0, AltitudeMode.EXTRAPOLATE)
        assert result == 0.0

        # Extrapolate after: using (4, 1.0) and (6, 1.0) -> should be 1.0
        result = altitude_at(beatmap, 8.0, AltitudeMode.EXTRAPOLATE)
        assert result == 1.0

    def test_altitude_at_with_different_beatmap_types(
        self, intermediate_beatmap, extended_beatmap
    ):
        """Test altitude_at works with different beatmap types and both BeatType modes."""
        beat = 5.0

        # Should work with intermediate beatmap
        alt_intermediate_float = altitude_at(
            intermediate_beatmap, beat, beat_type=BeatType.FLOAT_BEAT
        )
        alt_intermediate_int = altitude_at(
            intermediate_beatmap, beat, beat_type=BeatType.INT_BEAT
        )
        assert isinstance(alt_intermediate_float, float)
        assert isinstance(alt_intermediate_int, float)

        # Should work with extended beatmap
        alt_extended_float = altitude_at(
            extended_beatmap, beat, beat_type=BeatType.FLOAT_BEAT
        )
        alt_extended_int = altitude_at(
            extended_beatmap, beat, beat_type=BeatType.INT_BEAT
        )
        assert isinstance(alt_extended_float, float)
        assert isinstance(alt_extended_int, float)

        # Both modes should give reasonable results (within rounding precision)
        assert abs(alt_intermediate_float - alt_intermediate_int) <= 0.01
        assert abs(alt_extended_float - alt_extended_int) <= 0.01

    def test_edge_case_single_gap_interpolation(self):
        """Test interpolation in the smallest possible gap."""
        vertices = create_simple_vertices()  # Beats 0, 1, 3, 5
        beatmap = CompressedBeatMap.from_list(vertices)

        # Between beats 1 (alt=0.5) and 3 (alt=0.8)
        # At beat 2 (midpoint): should be (0.5 + 0.8) / 2 = 0.65
        result_float = altitude_at(beatmap, 2.0, beat_type=BeatType.FLOAT_BEAT)
        result_int = altitude_at(beatmap, 2.0, beat_type=BeatType.INT_BEAT)
        assert result_float == 0.65
        assert result_int == 0.65  # 0.65 rounds to 0.65 (no change)

    def test_beat_type_rounding_behavior(self):
        """Test that BeatType.INT_BEAT properly rounds to 2 decimal places."""
        # Create a beatmap where interpolation will give non-rounded results
        vertices = [
            InitialVertex(0, 0.0),
            InitialVertex(1, 0.0),
            InitialVertex(3, 1.0),
            InitialVertex(4, 1.0),
        ]
        beatmap = CompressedBeatMap.from_list(vertices)

        # At beat 1.333..., should interpolate to 0.333...
        beat_pos = 1.3333333333
        result_float = altitude_at(beatmap, beat_pos, beat_type=BeatType.FLOAT_BEAT)
        result_int = altitude_at(beatmap, beat_pos, beat_type=BeatType.INT_BEAT)

        # Float should give precise result
        expected_float = 1.0 * (beat_pos - 1) / (3 - 1)  # Linear interpolation
        assert abs(result_float - expected_float) < 1e-10

        # Int should be rounded to 2 decimal places
        expected_rounded = round(expected_float, 2)
        assert result_int == expected_rounded

        # Test extrapolation rounding too
        result_float_extrap = altitude_at(
            beatmap, 5.0, AltitudeMode.EXTRAPOLATE, BeatType.FLOAT_BEAT
        )
        result_int_extrap = altitude_at(
            beatmap, 5.0, AltitudeMode.EXTRAPOLATE, BeatType.INT_BEAT
        )

        assert result_float_extrap == 1.0  # Should be exactly 1.0
        assert result_int_extrap == 1.0  # Should also be 1.0 (no rounding needed)


# =============================================================================
# Integration Tests
# =============================================================================


class TestBeatmapSystemIntegration:
    """Integration tests for the complete beatmap system."""

    def test_full_pipeline_compressed_to_extended(self, valid_initial_vertices):
        """Test the complete pipeline from compressed to extended beatmap."""
        # Create compressed beatmap
        compressed = CompressedBeatMap.from_list(valid_initial_vertices)
        assert len(compressed) == 6

        # Convert to intermediate
        intermediate = compressed_to_intermediate_beatmap(compressed)
        assert len(intermediate) == 6

        # Convert to extended
        extended = extend_beatmap(intermediate)
        assert len(extended) >= 6  # Should have filled gaps

        # Verify consistency
        assert extended.beat_indices[0] == compressed.beat_indices[0]
        assert extended.beat_indices[-1] == compressed.beat_indices[-1]

    def test_altitude_consistency_across_formats(
        self, compressed_beatmap, intermediate_beatmap, extended_beatmap
    ):
        """Test that altitude_at gives consistent results across beatmap formats."""
        test_beats = [0, 2, 4, 6, 8, 10, 1, 3, 5, 7, 9]

        for beat in test_beats:
            alt_compressed = altitude_at(compressed_beatmap, beat)
            alt_intermediate = altitude_at(intermediate_beatmap, beat)
            alt_extended = altitude_at(extended_beatmap, beat)

            # All should give same result (within floating point precision)
            assert abs(alt_compressed - alt_intermediate) < 1e-10
            assert abs(alt_compressed - alt_extended) < 1e-10

    def test_beat_system_integration_with_beatmaps(
        self, basic_beat_system, compressed_beatmap
    ):
        """Test integration between BeatSystem and beatmap altitude queries."""
        bs = basic_beat_system

        # Convert some times to beats and query altitudes
        times = [0, 500, 1000, 1500, 2000, 2500]  # ms
        for time in times:
            beat = bs.time_to_beat(time)
            # This should not raise an error
            altitude = altitude_at(compressed_beatmap, beat, AltitudeMode.CLAMP)
            assert 0.0 <= altitude <= 1.0

    def test_large_beatmap_performance(self):
        """Test system performance with larger beatmaps."""
        random.seed(42)  # For reproducible tests

        # Create a larger beatmap with random (entry, exit) pairs
        vertices = []
        current_beat = 0
        num_pairs = 25  # Will create 50 vertices + START + END = 52 total

        # Generate random altitudes for entry points
        entry_altitudes = [random.uniform(0.0, 1.0) for _ in range(num_pairs)]

        # Create START vertex (same altitude as first entry)
        vertices.append(InitialVertex(current_beat, entry_altitudes[0]))
        current_beat += random.randint(1, 3)  # Random gap after START

        # Add first ENTRY vertex
        vertices.append(InitialVertex(current_beat, entry_altitudes[0]))

        # Create (entry, exit) pairs with non-overlapping intervals
        for i in range(num_pairs):
            # Create EXIT vertex for current pair
            exit_beat = current_beat + random.randint(2, 6)  # Random interval length
            exit_altitude = random.uniform(0.0, 1.0)
            vertices.append(InitialVertex(exit_beat, exit_altitude))
            current_beat = exit_beat

            # Create next ENTRY vertex (if not the last pair)
            if i < num_pairs - 1:
                current_beat += random.randint(1, 4)  # Random gap between pairs
                # Next entry altitude = current exit altitude (continuity)
                vertices.append(InitialVertex(current_beat, exit_altitude))

        # Add END vertex (same altitude as last exit)
        current_beat += random.randint(1, 3)  # Random gap before END
        vertices.append(InitialVertex(current_beat, vertices[-1].altitude))

        compressed = CompressedBeatMap.from_list(vertices)
        intermediate = compressed_to_intermediate_beatmap(compressed)
        extended = extend_beatmap(intermediate)

        # Verify the system works with larger data
        assert len(compressed) == len(vertices)
        assert len(intermediate) == len(vertices)
        assert len(extended) >= len(vertices)

        # Test altitude queries across the range
        for beat in range(0, 200, 10):
            alt = altitude_at(extended, beat)
            assert 0.0 <= alt <= 1.0

    def test_error_propagation(self):
        """Test that errors propagate correctly through the system."""
        # Create invalid vertex that should cause errors in pipeline
        invalid_vertices = [
            InitialVertex(0, 0.5),
            InitialVertex(2, 0.5),
            InitialVertex(4, 0.8),
            # Missing final vertex - should cause error
        ]

        with pytest.raises((InvalidBeatIndexError, NoneVerticesError)):
            CompressedBeatMap.from_list(invalid_vertices)

    def test_beatmap_immutability(self, compressed_beatmap):
        """Test that beatmaps are properly immutable."""
        original_vertices = compressed_beatmap.vertices
        original_indices = compressed_beatmap.beat_indices

        # These should be immutable - attempting to modify should fail
        with pytest.raises(AttributeError):
            compressed_beatmap.vertices = ()

        with pytest.raises(AttributeError):
            compressed_beatmap.beat_indices = ()

        # Original data should remain unchanged
        assert compressed_beatmap.vertices == original_vertices
        assert compressed_beatmap.beat_indices == original_indices


if __name__ == "__main__":
    pytest.main([__file__])
