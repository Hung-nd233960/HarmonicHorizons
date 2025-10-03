# pylint: disable=missing-class-docstring,missing-function-docstring, missing-module-docstring
# tests/input_manager_test.py
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Dict, Iterable, List, Union

import pytest

from harmonic_horizons.system.input.definitions import (
    DeviceInfo,
    DeviceStatus,
    DeviceType,
    DeviceUse,
    GameButton,
    GameAxis,
    InputEvent,
    DigitalEvent,
    AnalogEvent,
    ButtonBinding,
    AxisBinding,
)
from harmonic_horizons.system.input.input_manager import (
    InputManager,
    InputDevice,
    PlayerInput,
    AxisInput,
)


# -----------------------------
# Test helpers: scripted device
# -----------------------------
@dataclass
class _FrameEvents:
    """Events scheduled for a specific frame index."""

    frame: int
    events: List[InputEvent]


class ScriptedDevice(InputDevice):
    """
    Mock device that emits a predefined list of events per frame.
    Increments an internal frame counter on each poll.
    """

    def __init__(
        self,
        info: DeviceInfo,
        script: Iterable[_FrameEvents],
        default_status: DeviceStatus = DeviceStatus.CONNECTED,
    ) -> None:
        super().__init__(info, default_status)
        self._frames: Dict[int, List[InputEvent]] = {
            s.frame: list(s.events) for s in script
        }
        self._counter = 0

    def poll_events(self) -> List[InputEvent]:
        events = self._frames.get(self._counter, [])
        self._counter += 1
        return events


# -----------------------------
# Fixtures
# -----------------------------
@pytest.fixture
def dt() -> float:
    # A stable frame delta time
    return 0.016  # ~60 FPS


@pytest.fixture
def make_device_info():
    def _make(hwid: str, device_type: DeviceType) -> DeviceInfo:
        return DeviceInfo(
            hwid=hwid,
            device_type=device_type,
            use={DeviceUse.GAMEPLAY},
            custom_id=uuid.uuid4(),
            other_info={"desc": f"Mock {device_type.value}"},
        )

    return _make


# -----------------------------
# Tests
# -----------------------------
def test_button_press_hold_release(dt, make_device_info):
    """
    Verify digital button semantics:
      - pressed (edge up)
      - held (value stays non-zero, held_time accumulates)
      - released (edge down to zero)
    """
    info = make_device_info("keyboard-0", DeviceType.KEYBOARD)
    script = [
        _FrameEvents(0, [DigitalEvent(action="Key_W", pressed=True, source=info)]),
        _FrameEvents(1, [DigitalEvent(action="Key_W", pressed=True, source=info)]),
        _FrameEvents(2, [DigitalEvent(action="Key_W", pressed=False, source=info)]),
    ]
    keyboard = ScriptedDevice(info, script)

    im = InputManager()
    mapping = {"Key_W": ButtonBinding(button=GameButton.UP)}
    im.add_mapped_device(keyboard, mapping, player=0)

    # Frame 0: press
    ev0 = list(im.process_events(dt))
    btn0 = _get_button(ev0, GameButton.UP)
    assert btn0 is not None
    assert isinstance(btn0, PlayerInput)
    assert btn0.button is GameButton.UP
    assert btn0.pressed is True
    assert btn0.held is True
    assert btn0.released is False
    assert pytest.approx(btn0.value, rel=0, abs=1e-6) == 1.0
    assert btn0.held_time >= 0.0

    # Frame 1: still pressed -> should be held, not pressed edge
    ev1 = list(im.process_events(dt))
    btn1 = _get_button(ev1, GameButton.UP)
    assert btn1 is not None
    assert btn1.pressed is False
    assert btn1.held is True
    assert btn1.released is False
    # held_time should accumulate
    assert btn1.held_time >= dt

    # Frame 2: release
    ev2 = list(im.process_events(dt))
    btn2 = _get_button(ev2, GameButton.UP)
    assert btn2 is not None
    assert btn2.pressed is False
    assert btn2.held is False
    assert btn2.released is True
    assert pytest.approx(btn2.value, rel=0, abs=1e-6) == 0.0


def test_axis_deadzone_and_changes(dt, make_device_info):
    """
    Verify analog axis mapping with default deadzone in DeviceAdapter:
      - below deadzone -> 0.0 (no change => may not emit)
      - above deadzone -> non-zero value
    """
    info = make_device_info("sensor-imu-0", DeviceType.SENSOR)
    # Values traverse: 0.0 (no change), 0.10 (below dz), 0.20 (above dz)
    script = [
        _FrameEvents(0, [AnalogEvent(action="tilt_x", value=0.0, source=info)]),
        _FrameEvents(1, [AnalogEvent(action="tilt_x", value=0.10, source=info)]),
        _FrameEvents(2, [AnalogEvent(action="tilt_x", value=0.20, source=info)]),
    ]
    sensor = ScriptedDevice(info, script)

    im = InputManager()
    # Use default transform with analog_deadzone=0.15
    mapping = {"tilt_x": AxisBinding(axis=GameAxis.LX)}
    im.add_mapped_device(sensor, mapping, player=0, analog_deadzone=0.15)

    # Frame 0: axis value is 0.0 -> no change from default 0.0 => may not emit
    ev0 = list(im.process_events(dt))
    ax0 = _get_axis(ev0, GameAxis.LX)
    # Depending on implementation, unchanged zero might not be emitted; accept None or 0.0
    if ax0 is not None:
        assert isinstance(ax0, AxisInput)
        assert pytest.approx(ax0.value, rel=0, abs=1e-6) == 0.0

    # Frame 1: value below deadzone -> coerced to 0.0 -> unchanged => may not emit
    ev1 = list(im.process_events(dt))
    ax1 = _get_axis(ev1, GameAxis.LX)
    if ax1 is not None:
        assert pytest.approx(ax1.value, rel=0, abs=1e-6) == 0.0

    # Frame 2: value above deadzone -> expect emission with ~0.20
    ev2 = list(im.process_events(dt))
    ax2 = _get_axis(ev2, GameAxis.LX)
    assert ax2 is not None
    assert isinstance(ax2, AxisInput)
    assert ax2.axis is GameAxis.LX
    assert ax2.value >= 0.19 and ax2.value <= 1.0  # clamped to [-1,1]
    assert ax2.previous_value == 0.0


def test_release_controls_synthesizes_releases(dt, make_device_info):
    """
    Verify that release_controls generates synthetic PlayerInput events to
    release any held buttons (useful on state transitions).
    """
    info = make_device_info("keyboard-1", DeviceType.KEYBOARD)
    script = [
        _FrameEvents(0, [DigitalEvent(action="Key_SPACE", pressed=True, source=info)]),
        _FrameEvents(1, [DigitalEvent(action="Key_SPACE", pressed=True, source=info)]),
        # No explicit release in script; we'll synthesize it
    ]
    keyboard = ScriptedDevice(info, script)

    im = InputManager()
    mapping = {"Key_SPACE": ButtonBinding(button=GameButton.A)}
    im.add_mapped_device(keyboard, mapping, player=0)

    # Frames 0-1: hold the key
    _ = list(im.process_events(dt))
    _ = list(im.process_events(dt))

    # Now synthesize releases
    releases = list(im.release_controls())
    # At least one release event (the A button)
    assert any(
        isinstance(e, PlayerInput) and e.button is GameButton.A and e.value == 0.0
        for e in releases
    )
    # The synthetic event should report a previous_value > 0 (held)
    a_release = next(
        e for e in releases if isinstance(e, PlayerInput) and e.button is GameButton.A
    )
    assert a_release.previous_value > 0.0


def test_per_player_routing(dt, make_device_info):
    """
    Verify that two devices mapped to different players produce events
    annotated with the correct player indices.
    """
    info0 = make_device_info("keyboard-p0", DeviceType.KEYBOARD)
    info1 = make_device_info("keyboard-p1", DeviceType.KEYBOARD)

    script0 = [
        _FrameEvents(0, [DigitalEvent(action="Key_W", pressed=True, source=info0)])
    ]
    script1 = [
        _FrameEvents(0, [DigitalEvent(action="Key_W", pressed=True, source=info1)])
    ]

    kb0 = ScriptedDevice(info0, script0)
    kb1 = ScriptedDevice(info1, script1)

    im = InputManager()
    mapping = {"Key_W": ButtonBinding(button=GameButton.UP)}
    im.add_mapped_device(kb0, mapping, player=0)
    im.add_mapped_device(kb1, mapping, player=1)

    evs = list(im.process_events(dt))
    # Collect by player
    p0 = [
        e
        for e in evs
        if isinstance(e, PlayerInput) and e.player == 0 and e.button is GameButton.UP
    ]
    p1 = [
        e
        for e in evs
        if isinstance(e, PlayerInput) and e.player == 1 and e.button is GameButton.UP
    ]
    assert len(p0) == 1
    assert len(p1) == 1
    assert p0[0].pressed is True and p1[0].pressed is True


# -----------------------------
# Small utilities for tests
# -----------------------------
def _get_button(
    events: List[Union[PlayerInput, AxisInput]], btn: GameButton
) -> PlayerInput | None:
    for e in events:
        if isinstance(e, PlayerInput) and e.button is btn:
            return e
    return None


def _get_axis(
    events: List[Union[PlayerInput, AxisInput]], axis: GameAxis
) -> AxisInput | None:
    for e in events:
        if isinstance(e, AxisInput) and e.axis is axis:
            return e
    return None
