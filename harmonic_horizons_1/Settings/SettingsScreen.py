import pygame, time, copy
import sys, os

parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(parent_dir)
from system.settings import SettingsManager
from resources.UIElements import Background
from system.scene import Scene

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
HIGHLIGHT = (0, 255, 0)
BOX_COLOR = (250, 202, 236)
SELECTED_BOX_COLOR = (240, 201, 255)

is_CE = getattr(pygame, "IS_CE", False)
python_version = (
    f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
)
pygame_version = pygame.version.ver
sdl_version = ".".join(
    map(str, pygame.version.SDL)
)  # Convert SDL version tuple to string


class SettingsScreen(Scene):
    def __init__(self, settings_object, screen, clock):
        super().__init__(settings_object, screen, clock)

        self.font = pygame.font.SysFont("Arial", 40)
        self.name = "main_settings"
        self.selected_index = 0
        self.loading_assets()
        self.settings_keys = [
            "Image Settings",
            "Sound Settings",
            "Accessibility Settings",
            "Back",
        ]
        self.background = Background(
            self.setting.screen_width, self.setting.screen_height, "night"
        )

        # Pygame-CE version check
        self.is_CE = getattr(pygame, "IS_CE", False)
        self.python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        self.pygame_version = pygame.version.ver
        self.sdl_version = ".".join(map(str, pygame.version.SDL))

    def _draw_version_info(self):
        # Define the starting Y position for the text lines at the bottom-left corner
        y_pos = (
            self.screen.get_height() - 10
        )  # Start from the bottom, with a 10px margin
        line_height = 50  # Height between each line

        # Check if 'is_CE' is True and render the first line accordingly
        if self.is_CE:
            ce_text = self.font.render("Pygame-CE", True, BLACK)
            self.screen.blit(ce_text, (10, y_pos - line_height))
            y_pos -= line_height

        # Render the rest of the version info
        python_text = self.font.render(f"Python: {self.python_version}", True, BLACK)
        self.screen.blit(python_text, (10, y_pos - line_height))
        y_pos -= line_height

        pygame_text = self.font.render(f"Pygame: {self.pygame_version}", True, BLACK)
        self.screen.blit(pygame_text, (10, y_pos - line_height))
        y_pos -= line_height

        sdl_text = self.font.render(f"SDL: {self.sdl_version}", True, BLACK)
        self.screen.blit(sdl_text, (10, y_pos - line_height))

    def on_enter(self):
        super().on_enter()
        self.setting_object = copy.deepcopy(self.setting)

    def loading_input_states(self):
        self.input_manager.map_input(
            pygame.K_UP, mode="discontinuous", debounce_time=0.2
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            pygame.K_DOWN, mode="discontinuous", debounce_time=0.2
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            pygame.K_SPACE, mode="debounce", debounce_time=0
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            "hat_up", mode="discontinuous", debounce_time=0.2
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            "hat_down", mode="discontinuous", debounce_time=0.2
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            "button_a", mode="debounce", debounce_time=0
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
            self.input_manager.map_input("clapped", mode="debounce", debounce_time=0)

    def loading_assets(self):
        self.title_font_path = os.path.join(self.fonts_dir, "DynaPuff-Bold.ttf")
        self.title_font = pygame.font.Font(self.title_font_path, 80)

    def draw_rounded_rect(self, surface, color, rect, radius=30):
        pygame.draw.rect(surface, color, rect, border_radius=radius)

    def update(self):
        # Update the current active screen or the main settings screen
        dt, current_time = self.update_time()
        self.background.update(dt)
        self.last_frame_time = current_time

    def draw(self):
        # Draw the main settings menu
        self.screen.fill(WHITE)
        self.background.draw(self.screen, 0)
        self._draw_title()
        self._draw_menu_options()
        self._draw_version_info()  # New method to draw the version info at the left corner

    def _draw_title(self):
        title_text = "Settings"
        title_surface = self.title_font.render(title_text, True, (238, 186, 255))
        title_width = title_surface.get_width()
        title_height = title_surface.get_height()
        title_rect_x = (self.screen.get_width() - title_width) // 2
        title_rect_y = self.screen.get_height() // 12
        self.screen.blit(title_surface, (title_rect_x, title_rect_y))

    def _draw_menu_options(self):
        y_pos = self.screen.get_height() // 4
        box_height = self.screen.get_height() // 14
        box_width = self.screen.get_width() // 2
        for i, setting in enumerate(self.settings_keys):
            text_surface = self.font.render(setting, True, BLACK)
            text_width = text_surface.get_width()
            x_pos = self.screen.get_width() // 2 - box_width // 2
            box_color = SELECTED_BOX_COLOR if i == self.selected_index else BOX_COLOR
            self.draw_rounded_rect(
                self.screen, box_color, (x_pos, y_pos, box_width, box_height)
            )
            self.screen.blit(
                text_surface, (x_pos + (box_width - text_width) // 2, y_pos + 10)
            )
            y_pos += box_height + 30

    def handle_events(self, event, input):
        if input["up"]:
            self.selected_index = (self.selected_index - 1) % len(self.settings_keys)
        elif input["down"]:
            self.selected_index = (self.selected_index + 1) % len(self.settings_keys)
        elif input["jump"]:
            setting = self.settings_keys[self.selected_index]
            if setting == "Image Settings":
                return {
                    "target": "image_settings",
                    "action": None,
                    "data": self.setting_object,
                }
            elif setting == "Sound Settings":
                return {
                    "target": "sound_settings",
                    "action": None,
                    "data": self.setting_object,
                }
            elif setting == "Accessibility Settings":
                return {
                    "target": "accessibility_settings",
                    "action": None,
                    "data": self.setting_object,
                }
            elif setting == "Back":
                self.initialized = True
                return {"target": "title", "action": None, "data": self.setting_object}
        elif input["resume"]:
            self.initialized = True
            return {"target": "title", "action": None, "data": self.setting_object}
        return {"target": None, "action": None, "data": None}


# Main loop
if __name__ == "__main__":
    detection_results = {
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

    # Initialize SettingsManager (mock object if needed)

    settings_manager = SettingsManager()

    # Set up the screen
    screen = pygame.display.set_mode(
        (settings_manager.screen_width, settings_manager.screen_height),
        pygame.FULLSCREEN if settings_manager.full_screen else 0,
    )
    pygame.display.set_caption("Settings Test")
    clock = pygame.time.Clock()
    # Create the SettingsScreen
    settings_screen = SettingsScreen(settings_manager, screen, clock)
    running = True
    lock = None
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            result = settings_screen.handle_events(event, detection_results, lock)
            if result == "title":
                print("Returning to title screen...")
                running = False

        # Update and render
        settings_screen.update()
        settings_screen.draw()
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()
    sys.exit()
