import sys
import pygame
from Settings.AssesibilitySettings import AccessibilitySettingsScreen
from Settings.ImageSetting import ImageSettingsScreen
from Settings.SoundSettings import SoundSettingsScreen
from Settings.SettingsScreen import SettingsScreen
from UI.TitleScreen import TitleScreen
from UI.LevelChooser import LevelChooserScreen
from UI.EndScreen import EndScreen
from UI.PauseScreen import PauseScreen
from system.SceneManager import SceneManager
from system.settings import SettingsManager


def game_init(settings_object, detection_results):
    settings_object.detection = False
    icon = pygame.image.load("logo.png")
    pygame.display.set_icon(icon)
    screen = pygame.display.set_mode(
        (settings_object.screen_width, settings_object.screen_height),
        pygame.FULLSCREEN if settings_object.full_screen else 0,
        0,
        0,
        settings_object.vsync,
    )
    pygame.display.set_caption("Harmonic Horizons")
    clock = pygame.time.Clock()
    scene_manager = SceneManager(settings_object, screen, clock)
    scene_manager.add_scene("title", TitleScreen(settings_object, screen, clock))
    scene_manager.add_scene(
        "main_settings", SettingsScreen(settings_object, screen, clock)
    )
    scene_manager.add_scene(
        "image_settings", ImageSettingsScreen(settings_object, screen, clock)
    )
    scene_manager.add_scene(
        "sound_settings", SoundSettingsScreen(settings_object, screen, clock)
    )
    scene_manager.add_scene(
        "accessibility_settings",
        AccessibilitySettingsScreen(settings_object, screen, clock),
    )
    scene_manager.add_scene(
        "level_chooser", LevelChooserScreen(settings_object, screen, clock)
    )
    scene_manager.add_scene("pause_screen", PauseScreen(settings_object, screen, clock))
    scene_manager.add_scene("end_screen", EndScreen(settings_object, screen, clock))
    # Set the initial scene
    scene_manager.change_scene("title")
    running = True
    while running:
        running = scene_manager.handle_events(detection_results)
        scene_manager.update()
        scene_manager.draw()
        pygame.display.flip()
        clock.tick(settings_object.fps)  # Fixed here
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    pygame.init()
    setting = SettingsManager()

    detection_result = {
        "detection_of_sensors": False,
        "right_hand_up": False,
        "left_hand_up": False,
        "right_hand_down": False,
        "left_hand_down": False,
        "clapped": False,
        "cross_arm": False,
        "ended": False,
    }
    game_init(setting, detection_result)
