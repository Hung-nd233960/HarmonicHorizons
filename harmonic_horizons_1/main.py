import pygame, sys
from multiprocessing import Manager, Process, Lock
from UI.TitleScreen import TitleScreen
from UI.LevelChooser import LevelChooserScreen
from UI.EndScreen import EndScreen
from UI.PauseScreen import PauseScreen
from DetectionSystems.hand_detection import run_hand_detection
from DetectionSystems.sound_detection import detect_clap_from_microphone
from Settings.AssesibilitySettings import AccessibilitySettingsScreen
from Settings.ImageSetting import ImageSettingsScreen
from Settings.SoundSettings import SoundSettingsScreen
from system.SceneManager import SceneManager
from system.settings import SettingsManager
from system.input_system import InputManager, MotionAdapter
from Settings.SettingsScreen import SettingsScreen


def game_init(settings_object, detection_results, lock):
    pygame.init()
    pygame.font.init()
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
    if settings_object.detection:
        scene_manager.input_manager.add_adapter(
            "motion", MotionAdapter(detection_result=detection_results)
        )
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
    setting = SettingsManager()

    if setting.detection:
        with Manager() as manager:
            # Create a shared dictionary correctly
            shared_dict = manager.dict(
                {
                    "detection_of_sensors": False,
                    "right_hand_up": False,
                    "left_hand_up": False,
                    "right_hand_down": False,
                    "left_hand_down": False,
                    "clapped": False,
                    "cross_arm": False,
                    "ended": False,
                }
            )
            lock = Lock()
            # Start multiple processes that modify the shared dictionary
            processes = []

            hand_detection_process = Process(
                target=run_hand_detection, args=(shared_dict, lock)
            )
            sound_detection_process = Process(
                target=detect_clap_from_microphone, args=(shared_dict, lock)
            )
            game_process = Process(target=game_init, args=(setting, shared_dict, lock))

            processes.append(game_process)
            processes.append(hand_detection_process)
            processes.append(sound_detection_process)

            game_process.start()
            sound_detection_process.start()
            hand_detection_process.start()

            # Wait for all processes to complete
            for p in processes:
                p.join()
    else:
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
        game_init(setting, detection_result, None)
