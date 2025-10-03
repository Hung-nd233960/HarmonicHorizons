# harmonic_horizons/system/sfx_manager.py
# pylint: disable=missing-function-docstring
"""Handle sound effects and music playback using pygame's mixer module.
Compares current settings with loaded settings to identify changes."""

from enum import Enum
from pathlib import Path
from typing import Dict, Optional
import pygame
from harmonic_horizons.system.exceptions import (
    MixerAlreadyInitializedError,
    MixerNotInitializedError,
    MixerInitializationError,
    SoundNotFoundError,
    InvalidVolumeError,
    UnknownSFXTypeError,
)


class SFXType(Enum):
    """Enumeration of sound effect types."""

    STOP_SOUND = "stop_sound"
    PLAY_SOUND = "play_sound"
    POP_SOUND = "pop_sound"
    TRANSITION_SOUND = "transition_sound"
    FINISH_LEVEL_SOUND = "finish_sound"
    START_LEVEL_SOUND = "start_level_sound"


class ProfileType(Enum):
    """Enumeration of sound effect profiles."""

    DEFAULT = "default"
    BOSS = "boss"
    HOLIDAY = "holiday"
    SPECIAL_LEVEL = "special_level"


class SFXManager:
    """Manages sound effects playback using pygame's mixer module with profile support."""

    def __init__(self, sfx_volume: float = 1.0):
        if pygame.mixer.get_init():
            raise MixerAlreadyInitializedError("Pygame mixer is already initialized.")

        if sfx_volume is None or not 0.0 <= sfx_volume <= 1.0:
            raise InvalidVolumeError("SFX volume must be between 0.0 and 1.0.")

        try:
            pygame.mixer.init()
        except pygame.error as e:
            raise MixerInitializationError(f"Failed to initialize mixer: {e}") from e

        # Profiles: Dict[ProfileType, Dict[SFXType, Sound]]
        self.sound_profiles: Dict[ProfileType, Dict[SFXType, pygame.mixer.Sound]] = {
            ProfileType.DEFAULT: {}
        }
        self.active_profile: ProfileType = ProfileType.DEFAULT
        self.sfx_volume = sfx_volume

    def _ensure_mixer_ready(self):
        if not pygame.mixer.get_init():
            raise MixerNotInitializedError("Mixer is not initialized.")

    # --------------------
    # Profile Management
    # --------------------
    def switch_profile(self, profile: ProfileType):
        """Switch to a different sound profile."""
        if profile not in self.sound_profiles:
            raise UnknownSFXTypeError(f"Profile not found: {profile}")
        self.active_profile = profile

    def ensure_profile(self, profile: ProfileType):
        """Create profile if it doesn't exist yet."""
        if profile not in self.sound_profiles:
            self.sound_profiles[profile] = {}

    def list_profiles(self) -> Dict[str, int]:
        """List profiles and number of sounds in each."""
        return {p.value: len(sounds) for p, sounds in self.sound_profiles.items()}

    # --------------------
    # Sound Management
    # --------------------
    def load_sound(
        self,
        name: SFXType,
        path: Path,
        profile: Optional[ProfileType] = None,
        force: bool = False,
    ):
        """Load a sound into a profile (default is active)."""
        self._ensure_mixer_ready()
        profile = profile or self.active_profile
        self.ensure_profile(profile)

        if not path.is_file():
            raise SoundNotFoundError(f"Sound file not found: {path}")
        if not isinstance(name, SFXType):
            raise UnknownSFXTypeError(f"Invalid sound type: {name}")
        if name in self.sound_profiles[profile] and not force:
            raise UnknownSFXTypeError(
                f"Sound type {name} already loaded in profile {profile}. Use force=True to replace."
            )

        self.sound_profiles[profile][name] = pygame.mixer.Sound(file=path)

    def play_sound(self, name: SFXType, volume: Optional[float] = None):
        """Play a sound effect from the active profile."""
        self._ensure_mixer_ready()
        sounds = self.sound_profiles.get(self.active_profile, {})
        if name not in sounds:
            raise SoundNotFoundError(
                f"Sound not found in profile {self.active_profile.value}: {name}"
            )
        if volume is not None and not 0.0 <= volume <= 1.0:
            raise InvalidVolumeError("Volume must be between 0.0 and 1.0.")

        sound = sounds[name]
        sound.set_volume(volume if volume is not None else self.sfx_volume)
        sound.play()

    def stop_sound(self, name: SFXType):
        """Stop a specific sound effect from the active profile."""
        self._ensure_mixer_ready()
        sounds = self.sound_profiles.get(self.active_profile, {})
        if name not in sounds:
            raise SoundNotFoundError(
                f"Sound not found in profile {self.active_profile.value}: {name}"
            )
        sounds[name].stop()

    def set_sfx_volume(self, volume: float):
        """Set the global SFX volume (applied to all profiles)."""
        self._ensure_mixer_ready()
        if volume is None or not 0.0 <= volume <= 1.0:
            raise InvalidVolumeError("SFX volume must be between 0.0 and 1.0.")
        self.sfx_volume = volume
        for sounds in self.sound_profiles.values():
            for sound in sounds.values():
                sound.set_volume(self.sfx_volume)

    def stop_all_sounds(self):
        """Stop all sounds across all profiles."""
        self._ensure_mixer_ready()
        pygame.mixer.stop()
