# harmonic_horizons/system/exceptions.py
"""Custom exceptions for the Harmonic Horizons game."""


class HarmonicHorizonError(Exception):
    """Base exception for Harmonic Horizons."""


class AssetLoadError(HarmonicHorizonError):
    """Raised when an asset fails to load."""


class SceneError(HarmonicHorizonError):
    """Raised for scene management issues."""


class InputError(HarmonicHorizonError):
    """Raised for input handling issues."""


class SettingsError(HarmonicHorizonError):
    """Raised for settings-related issues."""


class TransitionError(HarmonicHorizonError):
    """Raised for scene transition issues."""


class SoundError(HarmonicHorizonError):
    """Raised for sound-related issues."""


class MixerAlreadyInitializedError(SoundError):
    """Raised when attempting to reinitialize an already initialized mixer."""


class MixerNotInitializedError(SoundError):
    """Raised when attempting to use the mixer before it is initialized."""


class MixerInitializationError(SoundError):
    """Raised when the mixer fails to initialize."""


class SoundNotFoundError(SoundError):
    """Raised when a requested sound effect is not found."""


class MusicNotLoadedError(SoundError):
    """Raised when attempting to play music that hasn't been loaded."""


class InvalidVolumeError(SoundError):
    """Raised when an invalid volume level is set."""


class UnknownSFXTypeError(SoundError):
    """Raised when an unknown sound type is referenced."""


class InvalidAltitudeError(HarmonicHorizonError):
    """Raised when an altitude value is out of the valid range (0.0 to 1.0)."""


class InvalidBeatIndexError(HarmonicHorizonError):
    """Raised when a beat index is negative."""


class NoneVerticesError(HarmonicHorizonError):
    """Raised when no vertices are defined in the pathing system."""


class InvalidBeatmapError(HarmonicHorizonError):
    """Raised when the beatmap configuration is invalid."""


class InvalidPathError(HarmonicHorizonError):
    """Raised when a path configuration is invalid."""


class DeviceNotFoundError(InputError):
    """Raised when a requested input device is not found."""


class DeviceAlreadyRegisteredError(InputError):
    """Raised when attempting to register a device that is already registered."""


class EventRetrievalError(InputError):
    """Raised when there is an error retrieving input events."""


class UnknownDeviceTypeError(InputError):
    """Raised when an unknown device type is referenced."""


class UnknownDeviceUseError(InputError):
    """Raised when an unknown device use is referenced."""


class UnsupportedDeviceError(InputError):
    """Raised when an unsupported device is used."""


class DeviceConnectionError(InputError):
    """Raised when there is a connection error with an input device."""


class DeviceDisconnectionError(InputError):
    """Raised when an input device is unexpectedly disconnected."""


class InvalidDeviceStateError(InputError):
    """Raised when an input device is in an invalid state."""


class EventProcessingError(InputError):
    """Raised when there is an error processing input events."""
