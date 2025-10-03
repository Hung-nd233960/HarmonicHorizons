import time
import pygame
from system.input_system import InputManager
from levels import Level1, Level2, Level3


class SceneTransition:
    def __init__(self, target=None, action=None, data=None, transition_type="fade"):
        """
        Parameters:
        - target: The next scene to transition to (e.g., "game", "title").
        - action: The action to take (e.g., "resume", "restart").
        - data: Additional data related to the transition (e.g., settings, level name).
        - transition_type: The type of transition effect (e.g., "fade", "slide_up").
        """
        self.target = target
        self.action = action
        self.data = data
        self.transition_type = transition_type


class TransitionManager:
    def __init__(self, screen):
        self.screen = screen
        self.transitioning = False
        self.transition_phase = "none"  # "white_out", "transition", or "none"
        self.transition_progress = 0
        self.current_transition = None
        self.transition_duration = 1.0  # Default duration in seconds
        self.elapsed_time = 0.0

    def start_transition(self, transition, duration):
        """Initiate a transition with a specified duration."""
        self.transitioning = True
        self.transition_phase = "white_out"
        self.transition_progress = 0
        self.current_transition = transition
        self.transition_duration = duration
        self.elapsed_time = 0.0

    def update(self, dt):
        """Update the transition progress based on elapsed time."""
        if self.transitioning:
            self.elapsed_time += dt
            self.transition_progress = min(
                self.elapsed_time / self.transition_duration, 1.0
            )

            if self.transition_phase == "white_out" and self.transition_progress >= 1.0:
                self.transition_phase = "transition"
                self.elapsed_time = 0.0  # Reset time for next phase
                self.transition_progress = 0.0

            elif (
                self.transition_phase == "transition"
                and self.transition_progress >= 1.0
            ):
                self.transitioning = False
                self.transition_phase = "none"
                return self.current_transition

        return None

    def draw(self):
        """Draw the transition effect."""
        if not self.transitioning:
            return

        if self.transition_phase == "white_out":
            self.white_out_transition()
        elif self.transition_phase == "transition":
            if self.current_transition.transition_type == "fade":
                self.fade_transition()
            elif self.current_transition.transition_type == "slide_up":
                self.slide_transition("up")
            elif self.current_transition.transition_type == "slide_down":
                self.slide_transition("down")

    def white_out_transition(self):
        """White out the screen."""
        eased_progress = self.ease_in_out(self.transition_progress)
        white_surface = pygame.Surface(self.screen.get_size())
        white_surface.fill((255, 255, 255))
        alpha = int(eased_progress * 255)
        white_surface.set_alpha(alpha)
        self.screen.blit(white_surface, (0, 0))

    def fade_transition(self):
        """Apply a fade transition effect."""
        eased_progress = self.ease_in_out(self.transition_progress)
        fade_surface = pygame.Surface(self.screen.get_size())
        fade_surface.fill((255, 255, 255))
        alpha = int((1 - eased_progress) * 255)
        fade_surface.set_alpha(alpha)
        self.screen.blit(fade_surface, (0, 0))

    def slide_transition(self, direction):
        """Apply a slide transition effect."""
        eased_progress = self.ease_in_out(self.transition_progress)
        offset = int(eased_progress * self.screen.get_height())

        if direction == "up":
            self.screen.scroll(0, -offset)
        elif direction == "down":
            self.screen.scroll(0, offset)

    @staticmethod
    def ease_in_out(t):
        """Easing function for smooth acceleration and deceleration."""
        return t * t * (3 - 2 * t)


class SceneManager:
    level_classes = {
        "level_1": Level1.Gameplaylevel1,
        "level_2": Level2.Gameplaylevel2,
        "level_3": Level3.Gameplaylevel3,
    }

    def __init__(self, settings_object, screen, clock):
        self.screen = screen
        self.scenes = {}
        self.current_level = ""
        self.clock = clock
        self.settings = settings_object
        self.input_manager = InputManager(settings_object)
        self.current_scene = None
        self.transition_manager = TransitionManager(screen)

        self.last_frame_time = 0
        self.start_time = time.time()

    def add_scene(self, name, scene):
        """Add a new scene to the scene manager."""
        scene.input_manager = self.input_manager
        self.scenes[name] = scene
        scene.on_pause()

    def purge_scene(self, name):
        self.scenes.pop(name, None)

    def change_scene(self, name, transition_type="fade", duration=0.5):
        """Initiate a transition to the next scene."""
        if name not in self.scenes:
            raise ValueError(f"Scene '{name}' does not exist.")

        if self.current_scene:
            self.current_scene.on_pause()

        transition = SceneTransition(target=name, transition_type=transition_type)
        self.transition_manager.start_transition(transition, duration)

    def handle_events(self, detection_results):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                detection_results["ended"] = True
                return False
            elif (
                event.type == pygame.JOYDEVICEADDED
                or event.type == pygame.JOYDEVICEREMOVED
            ):
                self.input_manager.update_adapters()

        """Delegate event handling to the current scene."""
        if not self.transition_manager.transitioning and self.current_scene:
            input = self.input_manager.process_inputs()
            scene_response = self.current_scene.handle_events(None, input)

            next_scene = scene_response.get("target")
            if next_scene:
                self.process_scene_response(next_scene, scene_response)
            if scene_response.get("action") == "quit":
                pygame.event.post(pygame.event.Event(pygame.QUIT))

        return True

    def process_scene_response(self, next_scene, scene_response):
        """Process the response from the current scene."""
        if next_scene in SceneManager.level_classes:
            self.add_scene(
                "game",
                SceneManager.level_classes[next_scene](
                    self.settings, self.screen, self.clock
                ),
            )
            self.change_scene("game")
            self.current_level = next_scene

        elif next_scene == "game":
            if scene_response.get("action") == "resume":
                self.change_scene("game", transition_type="fade")
            elif scene_response.get("action") == "restart":
                self.purge_scene("game")
                if self.current_level in SceneManager.level_classes:
                    self.add_scene(
                        "game",
                        SceneManager.level_classes[self.current_level](
                            self.settings, self.screen, self.clock
                        ),
                    )
                    self.change_scene("game")

        elif next_scene == "main_settings":
            if "settings" in self.current_scene.name:
                self.settings_object = scene_response.get("data")
                self.handle_settings_response(scene_response)
            self.change_scene("main_settings")

        elif "setting" in next_scene and not "main_settings" in next_scene:
            self.settings_object = scene_response.get("data")
            self.change_scene(next_scene)
        else:
            self.change_scene(next_scene)

    def handle_settings_response(self, scene_response):
        """Apply settings changes when returning from the settings scene."""
        if (
            "settings" in self.current_scene.name
            and scene_response.get("action") == "apply"
        ):
            data = scene_response.get("data")
            self.setting = data
            if "image" in self.current_scene.name:
                new_screen = self.settings_object.apply_image_changes(self.screen)
                for scene in self.scenes.values():
                    scene.screen = new_screen
                self.screen = new_screen
            elif "sound" in self.current_scene.name:
                for scene in self.scenes.values():
                    scene.sound_manager.set_music_volume(
                        self.settings_object.music_volume
                    )
                    scene.sound_manager.set_sfx_volume(self.settings_object.sfx_volume)
            else:
                for scene in self.scenes.values():
                    scene.apply_settings()

    def update(self):
        current_time = time.time() - self.start_time
        dt = current_time - self.last_frame_time
        self.last_frame_time = current_time
        self.input_manager.update_rumble(current_time)
        """Update the current scene or handle transition effects."""
        transition_complete = self.transition_manager.update(dt)

        if transition_complete:
            self.current_scene = self.scenes[transition_complete.target]
            if self.current_scene.initialized:
                if (
                    "setting" in self.current_scene.name
                    and not "main_settings" in self.current_scene.name
                ):
                    self.current_scene.on_enter(self.settings_object)
                else:
                    self.current_scene.on_enter()
                self.current_scene.initialized = False
            self.current_scene.on_resume()

        if not self.transition_manager.transitioning and self.current_scene:
            self.current_scene.update()

    def draw(self):
        """Draw the current scene and apply transition effects."""
        if not self.transition_manager.transitioning and self.current_scene:
            self.current_scene.draw()
        self.transition_manager.draw()
