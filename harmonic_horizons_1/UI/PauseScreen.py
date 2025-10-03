import pygame
import time, sys, os

parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(parent_dir)
from resources.UIElements import Button, Background
from system.settings import SettingsManager
from system.scene import Scene

# Constants

BUTTON_WIDTH = 350
BUTTON_HEIGHT = 85
BUTTON_MARGIN = 25
BORDER_RADIUS = 80  # Radius for rounded corners

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


class PauseScreen(Scene):
    def __init__(self, setting, screen, clock):
        super().__init__(setting, screen, clock)
        self.name = "pause"
        # Larger font for the title
        self.title_text = "why stop dreaming?"  # Game title
        # Button setup
        self.loading_assets()
        self.set_fonts()
        start_x = self.setting.screen_width // 2 - BUTTON_WIDTH // 2
        start_y = (
            self.setting.screen_height // 2
            - (3 * BUTTON_HEIGHT + 2 * BUTTON_MARGIN) // 2
            + 100
        )

        self.buttons = [
            Button(
                start_x,
                start_y,
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                "continue ",
                BORDER_RADIUS,
            ),
            Button(
                start_x,
                start_y + BUTTON_HEIGHT + BUTTON_MARGIN,
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                "play again",
                BORDER_RADIUS,
            ),
            Button(
                start_x,
                start_y + 2 * (BUTTON_HEIGHT + BUTTON_MARGIN),
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                "other level",
                BORDER_RADIUS,
            ),
            Button(
                start_x,
                start_y + 3 * (BUTTON_HEIGHT + BUTTON_MARGIN),
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                "return to title",
                BORDER_RADIUS,
            ),
        ]
        self.background_dark = Background(
            self.setting.screen_width, self.setting.screen_height, "night"
        )
        self.selected_index = 0
        self.update_hover_states()

    def loading_input_states(self):
        self.input_manager.map_input(
            pygame.K_UP, mode="discontinuous", debounce_time=0.2
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            pygame.K_DOWN, mode="discontinuous", debounce_time=0.2
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            pygame.K_SPACE, mode="debounce", debounce_time=0.2
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            "hat_up", mode="discontinuous", debounce_time=0.2
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            "hat_down", mode="discontinuous", debounce_time=0.2
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            "button_a", mode="debounce", debounce_time=0.2
        )  # Pulse every 0.2 seconds

        if self.setting.detection:
            self.input_manager.map_input(
                "right_hand_up", mode="discontinuous", debounce_time=1
            )
            self.input_manager.map_input(
                "right_hand_down", mode="discontinuous", debounce_time=1
            )
            self.input_manager.map_input(
                "left_hand_up", mode="discontinuous", debounce_time=1
            )
            self.input_manager.map_input(
                "left_hand_down", mode="discontinuous", debounce_time=1
            )
            self.input_manager.map_input("clapped", mode="debounce", debounce_time=0.5)

    def loading_assets(self):
        self.bold_font_path = os.path.join(self.fonts_dir, "DynaPuff-Bold.ttf")
        self.regular_font_path = os.path.join(self.fonts_dir, "DynaPuff-Regular.ttf")

    def set_fonts(self):
        self.font = pygame.font.Font(self.regular_font_path, 42)
        self.title_font = pygame.font.Font(self.bold_font_path, 100)

    def update_hover_states(self):
        """Update which button is hovered based on the selected index."""
        for i, button in enumerate(self.buttons):
            button.is_hovered = i == self.selected_index

    def on_resume(self):
        self.pause = False
        self.on_resume_timestamp = time.time()
        self.total_pause_time += self.on_resume_timestamp - self.pause_timestamp
        self.loading_input_states()

    def handle_events(self, event, input):
        """Handle events for the pause screen."""

        if input["jump"]:
            if self.selected_index == 0:
                print("Starting game...")  # Placeholder for starting the game
                return {"target": "game", "action": "resume", "data": None}
            elif self.selected_index == 1:
                print("Restarting...")  # Placeholder for settings
                return {"target": "game", "action": "restart", "data": None}
            elif self.selected_index == 2:
                return {"target": "level_chooser", "action": None, "data": None}
            elif self.selected_index == 3:
                return {"target": "title", "action": None, "data": None}

        elif input["up"]:
            self.selected_index = (self.selected_index - 1) % len(self.buttons)
            self.update_hover_states()

        elif input["down"]:
            self.selected_index = (self.selected_index + 1) % len(self.buttons)
            self.update_hover_states()

        elif input["resume"]:
            return {"target": "game", "action": "resume", "data": None}

        return {"target": None, "action": None, "data": None}

    def update(self):
        dt, current_time = self.update_time()
        for button in self.buttons:
            button.update(dt)
        self.background_dark.update(dt)
        self.last_frame_time = current_time

    def draw(self):
        """Draw the title screen."""
        self.screen.fill(WHITE)
        self.background_dark.draw(self.screen, 0)
        title_surface = self.title_font.render(self.title_text, True, (238, 186, 255))
        title_rect = title_surface.get_rect(
            center=(
                self.setting.screen_width // 2,
                self.setting.screen_height // 2 - 300,
            )
        )
        self.screen.blit(title_surface, title_rect)
        for button in self.buttons:
            button.draw(self.screen, self.font)


if __name__ == "__main__":
    detection_result = {
        "right_hand_up": False,
        "left_hand_up": False,
        "right_hand_down": False,
        "left_hand_down": False,
        "clapped": False,
        "cross_arm": False,
        "ended": False,
    }
    # Initialize Pygame
    pygame.init()
    setting = SettingsManager()
    screen = pygame.display.set_mode((setting.screen_width, setting.screen_height))
    clock = pygame.time.Clock()
    # Initialize the title screen
    end_screen = PauseScreen(setting, screen, clock)

    running = True
    lock = None
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            end_screen.handle_events(event, detection_result, lock)

        end_screen.update()
        end_screen.draw()
        pygame.display.flip()
        clock.tick(setting.fps)

    pygame.quit()
