import pygame, os, sys, time
from harmonic_horizons_1.system.sfx_manager import SoundManager


class Scene:
    def __init__(self, setting, screen, clock):
        self.screen = screen
        self.setting = setting
        self.clock = clock
        self.sound_manager = SoundManager()
        self.sound_manager.set_music_volume(self.setting.music_volume)
        self.sound_manager.set_sfx_volume(self.setting.sfx_volume)
        self.input_manager = None
        self.is_rumble_active = False
        self.initialized = True
        self.loading_assets_path()
        self.reset_states()

    def apply_settings(self):
        pass

    def reset_states(self):
        """Reset game state variables."""
        self.start_time = time.time()
        self.last_frame_time = 0
        self.music_play_time = 0
        self.total_pause_time = 0
        self.pause = False
        self.pause_timestamp = 0
        self.on_resume_timestamp = 0
        self.end_game = False

    def loading_assets_path(self):
        """Set up paths for assets."""
        self.script_dir = os.path.dirname(os.path.abspath(__file__))
        self.assets_dir = os.path.join(self.script_dir, "..", "assets")
        self.tracks_dir = os.path.join(self.assets_dir, "tracks")
        self.fonts_dir = os.path.join(self.assets_dir, "fonts")

    def loading_assets(self):
        pass

    def on_enter(self):
        pass

    def prepare_transition_in(self):
        pass

    def prepare_transition_out(self):
        pass

    def on_pause(self):
        self.pause = True
        self.pause_timestamp = time.time()
        self.sound_manager.pause_music()
        self.input_manager.rumble_controller("stop")

    def on_resume(self):
        self.pause = False
        self.on_resume_timestamp = time.time()
        if self.sound_manager.music_loaded and not ("level" in self.name):
            self.sound_manager.play_music(loops=-1)
        self.total_pause_time += self.on_resume_timestamp - self.pause_timestamp
        self.loading_input_states()

    def draw(self):
        raise NotImplementedError("Subclasses must implement the draw method.")

    def update_time(self):
        current_time = time.time() - self.start_time - self.total_pause_time
        dt = current_time - self.last_frame_time
        return dt, current_time

    def update(self):
        raise NotImplementedError("Subclasses must implement the update method.")

    def handle_events(self, event):
        pass

    def on_out(self):
        """Cleanup method when leaving the scene."""
        pygame.mixer.music.stop()
