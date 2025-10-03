# pylint: disable=missing-class-docstring,missing-function-docstring
# harmonic_horizons/system/input_manager/input_manager.py
"""
Improved input management system with axis support:
- Keeps your device abstraction (InputDevice, DeviceInfo)
- Normalized game inputs: PlayerInput (buttons) and AxisInput (axes)
- Per-player routing and an event queue
- DeviceAdapter maps device actions -> GameButton or GameAxis
- Deadzone + optional transform functions for sensors to feel like joysticks
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import (
    Dict,
    Generator,
    List,
    Mapping,
    Optional,
    Union,
)
import uuid
from harmonic_horizons.system.input.definitions import (
    DeviceInfo,
    DeviceStatus,
    GameButton,
    GameAxis,
    InputEvent,
    DigitalEvent,
    AnalogEvent,
    ButtonBinding,
    AxisBinding,
)


# -------------------------------
# Base input device
# -------------------------------
class InputDevice(ABC):
    """Abstract base class for input devices."""

    def __init__(
        self, info: DeviceInfo, default_status: DeviceStatus = DeviceStatus.UNKNOWN
    ):
        self.info = info
        self.status = default_status

    def retrieve_status(self) -> DeviceStatus:
        return self.status

    def set_status(self, new_status: DeviceStatus) -> None:
        self.status = new_status

    @abstractmethod
    def poll_events(self) -> List[InputEvent]:
        """Return a list of InputEvents since the last poll."""


# -------------------------------
# Normalized game inputs: buttons and axes
# -------------------------------
@dataclass
class PlayerInput:
    button: GameButton
    value: float = 0.0
    previous_value: float = 0.0
    player: int = 0
    held_time: float = 0.0

    @property
    def pressed(self) -> bool:
        return self.previous_value == 0.0 and self.value != 0.0

    @property
    def released(self) -> bool:
        return self.previous_value != 0.0 and self.value == 0.0

    @property
    def held(self) -> bool:
        return self.value != 0.0

    def _advance_time(self, dt: float) -> None:
        self.held_time = (self.held_time + dt) if self.held else 0.0

    def apply(self, new_value: float, dt: float) -> None:
        self.previous_value = self.value
        self.value = float(new_value)
        self._advance_time(dt)


@dataclass
class AxisInput:
    axis: GameAxis
    value: float = 0.0
    previous_value: float = 0.0
    player: int = 0

    @property
    def changed(self) -> bool:
        return self.value != self.previous_value

    def apply(self, new_value: float) -> None:
        self.previous_value = self.value
        # clamp for safety
        v = float(new_value)
        self.value = max(-1.0, min(1.0, v))


# -------------------------------
# Input handler and event queue
# -------------------------------
class InputHandler(ABC):
    """
    Maintains normalized inputs for a player.
    Subclasses poll devices and update _buttons/_axes.
    """

    def __init__(self, player: int = 0) -> None:
        self.player = player
        self._buttons: Dict[GameButton, PlayerInput] = {}
        self._axes: Dict[GameAxis, AxisInput] = {}

    def _ensure_button(self, button: GameButton) -> PlayerInput:
        if button not in self._buttons:
            self._buttons[button] = PlayerInput(button=button, player=self.player)
        return self._buttons[button]

    def _ensure_axis(self, axis: GameAxis) -> AxisInput:
        if axis not in self._axes:
            self._axes[axis] = AxisInput(axis=axis, player=self.player)
        return self._axes[axis]

    @abstractmethod
    def poll_and_process(self, dt: float) -> None:
        """Poll device(s) and update normalized inputs."""

    def virtual_stop_events(self) -> Generator[PlayerInput, None, None]:
        """Synthesize releases for all currently held buttons."""
        for p in self._buttons.values():
            if p.held:
                yield PlayerInput(
                    button=p.button,
                    value=0.0,
                    previous_value=p.value,
                    player=p.player,
                    held_time=p.held_time,
                )

    def get_events(self) -> Generator[Union[PlayerInput, AxisInput], None, None]:
        """
        Yield inputs of interest:
        - All buttons that are pressed/released/held
        - Axes that changed since last frame
        """
        for p in self._buttons.values():
            if p.pressed or p.released or p.held:
                yield PlayerInput(
                    button=p.button,
                    value=p.value,
                    previous_value=p.previous_value,
                    player=p.player,
                    held_time=p.held_time,
                )
        for a in self._axes.values():
            if a.changed or abs(a.value) > 0.0:
                yield AxisInput(
                    axis=a.axis,
                    value=a.value,
                    previous_value=a.previous_value,
                    player=a.player,
                )


class InputEventQueue:
    def __init__(self) -> None:
        self._handlers: Dict[int, List[InputHandler]] = {}

    def add_handler(self, player: int, handler: InputHandler) -> None:
        handler.player = player
        self._handlers.setdefault(player, []).append(handler)

    def remove_handler(self, handler: InputHandler) -> None:
        for lst in self._handlers.values():
            if handler in lst:
                lst.remove(handler)
                break

    def release_controls(self) -> Generator[PlayerInput, None, None]:
        for lst in self._handlers.values():
            for h in lst:
                yield from h.virtual_stop_events()

    def process_events(
        self, dt: float
    ) -> Generator[Union[PlayerInput, AxisInput], None, None]:
        for lst in self._handlers.values():
            for h in lst:
                h.poll_and_process(dt)
        for lst in self._handlers.values():
            for h in lst:
                yield from h.get_events()


MappingSpec = Union[ButtonBinding, AxisBinding]


class DeviceAdapter(InputHandler):
    """
    Wraps an InputDevice and maps its InputEvent.action to:
      - ButtonBinding -> GameButton
      - AxisBinding   -> GameAxis
    mapping: action -> ButtonBinding(GameButton[, transform])
             action -> AxisBinding(GameAxis[, transform])
    """

    def __init__(
        self,
        device: InputDevice,
        mapping: Mapping[str, MappingSpec],
        analog_deadzone: float = 0.15,
        player: int = 0,
    ) -> None:
        super().__init__(player=player)
        self.device = device
        self.mapping = mapping
        self.analog_deadzone = max(0.0, min(1.0, analog_deadzone))

    def _default_transform(self, ev: InputEvent) -> float:
        if isinstance(ev, DigitalEvent):
            return 1.0 if ev.pressed else 0.0
        if isinstance(ev, AnalogEvent):
            v = float(ev.value)
            # deadzone and clamp
            if abs(v) < self.analog_deadzone:
                return 0.0
            return max(-1.0, min(1.0, v))
        return 0.0

    def poll_and_process(self, dt: float) -> None:
        for ev in self.device.poll_events():
            spec = self.mapping.get(ev.action)
            if spec is None:
                continue

            if isinstance(spec, AxisBinding):
                transform = spec.transform or self._default_transform
                value = float(transform(ev))
                self._ensure_axis(spec.axis).apply(value)

            elif isinstance(spec, ButtonBinding):
                transform = spec.transform or self._default_transform
                value = float(transform(ev))
                self._ensure_button(spec.button).apply(value, dt)


# -------------------------------
# Input Manager (registry + normalized queue)
# -------------------------------
class InputManager:
    def __init__(self):
        self.devices: Dict[uuid.UUID, InputDevice] = {}
        self._input_event_queue = InputEventQueue()

    # raw layer
    def register_device(self, device: InputDevice):
        self.devices[device.info.custom_id] = device

    def remove_device(self, custom_id: uuid.UUID):
        if custom_id in self.devices:
            del self.devices[custom_id]

    def list_devices(self) -> List[DeviceInfo]:
        return [d.info for d in self.devices.values()]

    def get_device(self, custom_id: uuid.UUID) -> Optional[InputDevice]:
        return self.devices.get(custom_id)

    def gather_events(self) -> List[InputEvent]:
        events: List[InputEvent] = []
        for dev in self.devices.values():
            events.extend(dev.poll_events())
        return events

    # normalized layer
    def add_mapped_device(
        self,
        device: InputDevice,
        mapping: Mapping[str, MappingSpec],
        player: int = 0,
        analog_deadzone: float = 0.15,
    ) -> DeviceAdapter:
        handler = DeviceAdapter(
            device=device,
            mapping=mapping,
            analog_deadzone=analog_deadzone,
            player=player,
        )
        self._input_event_queue.add_handler(player, handler)
        if device.info.custom_id not in self.devices:
            self.register_device(device)
        return handler

    def process_events(
        self, dt: float
    ) -> Generator[Union[PlayerInput, AxisInput], None, None]:
        yield from self._input_event_queue.process_events(dt)

    def release_controls(self) -> Generator[PlayerInput, None, None]:
        yield from self._input_event_queue.release_controls()
