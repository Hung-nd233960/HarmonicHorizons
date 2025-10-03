# harmonic_horizons/system/errors.py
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

class 