import pygame, time
from system.scene import Scene
from resources.UIElements import Background

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
HIGHLIGHT = (0, 255, 0)
BOX_COLOR = (250, 202, 236)
SELECTED_BOX_COLOR = (240, 201, 255)


class SoundSettingsScreen(Scene):
    def __init__(self, settings_manager, screen, clock):
        super().__init__(settings_manager, screen, clock)
        self.font = pygame.font.SysFont("Arial", 40)
        self.title_font = pygame.font.SysFont("Arial", 80)
        self.name = "sound_settings"
        self.screen = screen
        self.selected_index = 0
        self.settings_keys = ["Music Volume", "SFX Volume", "Back"]
        self.screen_width, self.screen_height = screen.get_size()
        self.background = Background(self.screen_width, self.screen_height, "night")
        self.loading_assets()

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
        self.input_manager.map_input(
            "button_back", mode="debounce", debounce_time=0.2
        )  # Pulse every 0.2 seconds
        self.input_manager.map_input(
            "menu_button", mode="debounce", debounce_time=0.2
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

    def on_enter(self, settings_object):
        super().on_enter()
        self.settings_manager = settings_object

    def draw_rounded_rect(self, surface, color, rect, radius=30):
        pygame.draw.rect(surface, color, rect, border_radius=radius)

    def draw(self):
        self.screen.fill(WHITE)
        self.background.draw(self.screen, 0)
        # Draw title
        title_text = "Sound Settings"
        title_surface = self.title_font.render(title_text, True, BLACK)
        title_width = title_surface.get_width()
        title_height = title_surface.get_height()

        title_rect_width = title_width + 40
        title_rect_height = title_height + 20
        title_rect_x = (self.screen_width - title_rect_width) // 2
        title_rect_y = self.screen_height // 12

        self.draw_rounded_rect(
            self.screen,
            BOX_COLOR,
            (title_rect_x, title_rect_y, title_rect_width, title_rect_height),
        )

        title_text_x = title_rect_x + (title_rect_width - title_width) // 2
        title_text_y = title_rect_y + (title_rect_height - title_height) // 2
        self.screen.blit(title_surface, (title_text_x, title_text_y))

        # Draw settings options
        y_pos = self.screen_height // 4
        box_height = self.screen_height // 14
        box_width = self.screen_width // 2

        for i, setting in enumerate(self.settings_keys):
            # Get setting value based on the setting key
            if setting == "Music Volume":
                setting_text = (
                    f"{setting}: {int(self.settings_manager.music_volume * 100)}%"
                )
            elif setting == "SFX Volume":
                setting_text = (
                    f"{setting}: {int(self.settings_manager.sfx_volume * 100)}%"
                )
            else:
                setting_text = setting

            text_surface = self.font.render(setting_text, True, BLACK)
            text_width = text_surface.get_width()
            text_height = text_surface.get_height()

            x_pos = self.screen_width // 2 - box_width // 2
            y_pos_offset = y_pos + (box_height - text_height) // 2

            box_color = SELECTED_BOX_COLOR if i == self.selected_index else BOX_COLOR
            self.draw_rounded_rect(
                self.screen, box_color, (x_pos, y_pos, box_width, box_height)
            )

            self.screen.blit(
                text_surface, (x_pos + (box_width - text_width) // 2, y_pos_offset)
            )

            y_pos += box_height + 30

    def update(self):
        dt, current_time = self.update_time()
        self.background.update(dt)
        self.last_frame_time = current_time

    def handle_events(self, event, input):
        if input["up"]:
            self.selected_index = (self.selected_index - 1) % len(self.settings_keys)
        elif input["down"]:
            self.selected_index = (self.selected_index + 1) % len(self.settings_keys)
        elif input["jump"]:
            setting = self.settings_keys[self.selected_index]

            if setting == "Music Volume":
                current_volume = self.settings_manager.music_volume
                self.settings_manager.music_volume = round(
                    (current_volume + 0.1) % 1.1, 1
                )

            elif setting == "SFX Volume":
                current_volume = self.settings_manager.sfx_volume
                self.settings_manager.sfx_volume = round(
                    (current_volume + 0.1) % 1.1, 1
                )

            elif setting == "Back":
                self.initialized = True
                # Save the current settings
                if (
                    self.settings_manager.music_volume != self.setting.music_volume
                    or self.settings_manager.sfx_volume != self.setting.sfx_volume
                ):
                    return {
                        "target": "main_settings",
                        "action": "apply",
                        "data": self.settings_manager,
                    }
                return {"target": "main_settings", "action": None, "data": None}

        elif input["resume"]:
            self.initialized = True
            # Save the current settings
            if (
                self.settings_manager.music_volume != self.setting.music_volume
                or self.settings_manager.sfx_volume != self.setting.sfx_volume
            ):
                return {
                    "target": "main_settings",
                    "action": "apply",
                    "data": self.settings_manager,
                }
            return {"target": "main_settings", "action": None, "data": None}

        return {"target": None, "action": None, "data": None}
