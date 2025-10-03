# pylint: disable=too-many-instance-attributes,missing-class-docstring,missing-function-docstring
# harmonic_horizons/system/input_manager/definitions.py
"""Definitions for input devices, events, and bindings."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Dict, Optional, Set
import uuid
from enum import Enum, auto


class DeviceType(Enum):
    KEYBOARD = "Keyboard"
    CONTROLLER = "Controller"
    SENSOR = "Sensor"
    NETWORK = "Network"
    OTHER = "Other"


class DeviceUse(Enum):
    GAMEPLAY = "Gameplay"
    THERAPY = "Therapy"
    UI = "UI"
    OTHER = "Other"


class DeviceStatus(Enum):
    CONNECTED = "Connected"
    DISCONNECTED = "Disconnected"
    ERROR = "Error"
    UNKNOWN = "Unknown"


class GameButton(Enum):
    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()
    A = auto()
    B = auto()
    X = auto()
    Y = auto()
    L1 = auto()
    R1 = auto()
    START = auto()
    BACK = auto()


class GameAxis(Enum):
    # Left stick
    LX = auto()
    LY = auto()
    # Right stick (optional)
    RX = auto()
    RY = auto()
    # Triggers (optional)
    LT = auto()
    RT = auto()


@dataclass
class InputEvent:
    action: str  # e.g. "Key_W", "tilt_x", "gyro_y"
    source: DeviceInfo


@dataclass
class DigitalEvent(InputEvent):
    pressed: bool

    def __repr__(self):
        return f"<DigitalEvent {self.action}={self.pressed} from {self.source.hwid}>"


@dataclass
class AnalogEvent(InputEvent):
    value: float  # typically [-1.0, 1.0] or [0, 1]

    def __repr__(self):
        return f"<AnalogEvent {self.action}={self.value:.2f} from {self.source.hwid}>"


@dataclass
class DeviceInfo:
    hwid: str
    device_type: DeviceType
    use: Set[DeviceUse]
    custom_id: uuid.UUID = field(default_factory=uuid.uuid4)
    other_info: Optional[Dict[str, str]] = None


Transform = Callable[[InputEvent], float]


# Object-based binding types
@dataclass(frozen=True)
class ButtonBinding:
    button: GameButton
    transform: Optional[Transform] = None


@dataclass(frozen=True)
class AxisBinding:
    axis: GameAxis
    transform: Optional[Transform] = None
