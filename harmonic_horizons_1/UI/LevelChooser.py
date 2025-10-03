import pygame, os, sys, time, json
from datetime import datetime

parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(parent_dir)
from resources.UIElements import Background, LevelBlock, Scoreboard

# Constants
from system.scene import Scene
from system.settings import SettingsManager
from resources.tools import Camera, load_frames_from_spritesheet

BUTTON_WIDTH = 200
BUTTON_HEIGHT = 60
BUTTON_MARGIN = 20
BORDER_RADIUS = 80  # Radius for rounded corners

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


def process_scores_from_file(file_path):
    try:
        # Load the JSON data from the file
        with open(file_path, "r") as file:
            scores = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        # If the file cannot be found or is not a valid JSON, do nothing and return None
        return None

    # Initialize output dictionary
    result = {}

    # Loop through each level in the JSON (excluding 'latest_level')
    for level, data in scores.items():
        if level == "latest_level":
            continue

        try:
            # Process high score and latest attempt times
            high_score_time = datetime.strptime(
                data["High Score"]["time"], "%Y-%m-%d %H:%M:%S"
            ).date()
            latest_attempt_time = datetime.strptime(
                data["Latest Attempt"]["time"], "%Y-%m-%d %H:%M:%S"
            ).date()

            # Add data to result
            result[level] = {
                "High Score": {"date": str(high_score_time), **data["High Score"]},
                "Latest Attempt": {
                    "date": str(latest_attempt_time),
                    **data["Latest Attempt"],
                },
            }
            # Remove hours and minutes from the nested dicts
            result[level]["High Score"].pop("time", None)
            result[level]["Latest Attempt"].pop("time", None)
        except (KeyError, ValueError):
            # Skip processing if required keys or time formatting is incorrect
            continue

    return result


class LevelChooserScreen(Scene):
    def __init__(self, setting, screen, clock):
        super().__init__(setting, screen, clock)
        self.name = "level_chooser"

        self.loading_assets()
        self.set_fonts()
        # Adjust button alignment
        start_x = -BUTTON_WIDTH  # Buttons aligned to the left with some margin
        start_y = (
            self.setting.screen_height // 2
            - (3.5 * BUTTON_HEIGHT + 2 * BUTTON_MARGIN) // 2
        )

        self.zoomed_view = pygame.Surface(
            (self.setting.screen_width, self.setting.screen_height)
        )
        self.map, self.map_width, self.map_height = load_frames_from_spritesheet(
            self.map_path, 1, 1
        )
        self.map = self.map[0]
        print(
            self.map_width,
            self.map_height,
            self.setting.screen_width,
            self.setting.screen_height,
        )
        self.camera = Camera(
            self.setting.screen_width,
            self.setting.screen_height,
            self.map_width,
            self.map_height,
            zoom=1.0,
        )
        # Buttons with updated start_x
        self.buttons = [
            LevelBlock(
                "Level 1",
                start_x,
                start_y,
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                round(BUTTON_WIDTH),
                round(BUTTON_HEIGHT * 1.2),
                BUTTON_WIDTH * 1.1,
                BORDER_RADIUS,
            ),
            LevelBlock(
                "Level 2",
                start_x,
                start_y,
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                round(BUTTON_WIDTH),
                round(BUTTON_HEIGHT * 1.2),
                BUTTON_WIDTH * 1.1,
                BORDER_RADIUS,
            ),
            LevelBlock(
                "Level 3",
                start_x,
                start_y,
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                round(BUTTON_WIDTH),
                round(BUTTON_HEIGHT * 1.2),
                BUTTON_WIDTH * 1.1,
                BORDER_RADIUS,
            ),
            LevelBlock(
                "Level 4",
                start_x,
                start_y,
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                round(BUTTON_WIDTH),
                round(BUTTON_HEIGHT * 1.2),
                BUTTON_WIDTH * 1.1,
                BORDER_RADIUS,
            ),
            LevelBlock(
                "Back to Title",
                start_x * 2,
                start_y + 6.5 * (BUTTON_HEIGHT + BUTTON_MARGIN),
                BUTTON_WIDTH * 1.5,
                BUTTON_HEIGHT * 1.2,
                round(BUTTON_WIDTH * 2),
                round(BUTTON_HEIGHT * 1.2),
                BUTTON_WIDTH * 6,
                BORDER_RADIUS,
            ),
        ]
        self.coordinate_list = [(2000, 1721), (3041, 2623), (3795, 3102), (6715, 2249)]
        self.selected_index = 0
        self.entered = False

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
            self.input_manager.map_input("clapped", mode="debounce", debounce_time=0.5)

    def on_enter(self):
        super().on_enter()
        self.level_scores = process_scores_from_file("level_score.json")
        self.scoreboards = self.create_all_scoreboards()
        self.current_scoreboard = None
        self.selected_index = 0

    def loading_assets(self):
        self.bold_font_path = os.path.join(self.fonts_dir, "DynaPuff-Bold.ttf")
        self.regular_font_path = os.path.join(self.fonts_dir, "DynaPuff-Regular.ttf")
        self.map_path = os.path.join(self.assets_dir, "map.png")

    def set_fonts(self):
        self.font = pygame.font.Font(self.regular_font_path, 42)
        self.stat_font = pygame.font.Font(self.regular_font_path, 32)
        self.title_font = pygame.font.Font(
            self.bold_font_path, 90
        )  # Larger font for the title

    def on_resume(self):
        super().on_resume()
        self.level_scores = process_scores_from_file("level_score.json")
        self.scoreboards = self.create_all_scoreboards()
        self.current_scoreboard = None

    def on_pause(self):
        super().on_pause()
        self.entered = False

    def create_scoreboard(self, level_name):
        """Create a scoreboard for a single level."""
        if level_name in self.level_scores:
            level_data = self.level_scores[level_name]
            high_score = level_data["High Score"]
            latest_attempt = level_data["Latest Attempt"]
        else:
            # Default data for non-existent levels
            high_score = {
                "is_first_star": False,
                "is_second_star": False,
                "is_third_star": False,
                "perfect": 0,
                "missed": 0,
                "date": "No Data",
            }
            latest_attempt = {
                "is_first_star": False,
                "is_second_star": False,
                "is_third_star": False,
                "perfect": 0,
                "missed": 0,
                "date": "No Data",
            }

        scoreboard = Scoreboard(
            width=self.setting.screen_width // 4.7,
            height=self.setting.screen_height // 1.7,
            font=self.font,
            stat_font=self.stat_font,
        )
        scoreboard.high_score_data = {
            "stars": high_score["is_first_star"]
            + high_score["is_second_star"]
            + high_score["is_third_star"],
            "perfect": high_score["perfect"],
            "misses": high_score["missed"],
            "timestamp": high_score["date"],
        }
        scoreboard.latest_attempt_data = {
            "stars": latest_attempt["is_first_star"]
            + latest_attempt["is_second_star"]
            + latest_attempt["is_third_star"],
            "perfect": latest_attempt["perfect"],
            "misses": latest_attempt["missed"],
            "timestamp": latest_attempt["date"],
        }
        return scoreboard

    def create_all_scoreboards(self):
        """Create a scoreboard for each level."""
        level_names = [
            "level_1",
            "level_2",
            "level_3",
            "level_4",
            "level_5",
        ]  # Corresponding to button names
        scoreboards = []

        for level_name in level_names:
            scoreboard = self.create_scoreboard(level_name)
            scoreboards.append(scoreboard)

        return scoreboards

    def update_hover_states(self):
        """Update which button is hovered based on the selected index."""
        for i, button in enumerate(self.buttons):
            if i == self.selected_index:
                button.select()
                # Use the pre-created scoreboard for the hovered level (except for "Back to Title")
                if button.text != "Back to Title":
                    self.camera.set_zoom(2, self.coordinate_list[i])
                    self.current_scoreboard = self.scoreboards[i]  # Fetch from the list
                else:
                    self.camera.set_zoom(
                        self.camera.min_zoom + 0.1,
                        (self.map_width // 2, self.map_height // 2),
                    )
                    self.current_scoreboard = None
            else:
                button.unselect()

    def handle_events(self, event, input):
        if not self.entered:
            self.camera.set_zoom(
                self.camera.min_zoom + 0.1, (self.map_width // 2, self.map_height // 2)
            )
            self.entered = True
        if input["jump"]:
            if self.selected_index == 0:
                print("Level 1")
                return {"target": "level_1", "action": None, "data": None}
            elif self.selected_index == 1:
                print("Level 2")
                return {"target": "level_2", "action": None, "data": None}
            elif self.selected_index == 2:
                print("Level 3")
                return {"target": "level_3", "action": None, "data": None}
            elif self.selected_index == 3:
                print("Level 4")
                return {"target": "level_4", "action": None, "data": None}
            elif self.selected_index == 4:
                return {"target": "title", "action": None, "data": None}

        elif input["up"]:
            self.selected_index = (self.selected_index - 1) % len(self.buttons)
            self.update_hover_states()

        elif input["down"]:
            self.selected_index = (self.selected_index + 1) % len(self.buttons)
            self.update_hover_states()

        elif input["resume"]:
            return {"target": "title", "action": None, "data": None}

        return {"target": None, "action": None, "data": None}

    def update(self):
        dt, current_time = self.update_time()
        self.camera.update(dt)
        for button in self.buttons:
            button.update(dt)
        self.last_frame_time = current_time

    def draw(self):
        """Draw the level chooser screen."""
        self.screen.fill(WHITE)
        pygame.transform.scale(
            self.camera.apply(self.map),
            (self.setting.screen_width, self.setting.screen_height),
            self.zoomed_view,
        )
        self.screen.blit(self.zoomed_view, (0, 0))

        # Draw buttons
        for button in self.buttons:
            button.draw(self.screen, self.font)

        # Draw the current scoreboard if applicable
        if self.current_scoreboard:
            scoreboard_surface = self.current_scoreboard.draw()
            scoreboard_rect = scoreboard_surface.get_rect(
                center=(
                    self.setting.screen_width // 1.1,
                    self.setting.screen_height // 2,
                )
            )
            self.screen.blit(scoreboard_surface, scoreboard_rect)


if __name__ == "__main__":
    # Initialize Pygame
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
    pygame.init()
    setting = SettingsManager()
    screen = pygame.display.set_mode((setting.screen_width, setting.screen_height))
    pygame.display.set_caption("Title Screen")
    clock = pygame.time.Clock()
    # Initialize the title screen
    level_screen = LevelChooserScreen(setting, screen, clock)
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            level_screen.handle_events(event, detection_result, None)
        level_screen.update()
        level_screen.draw()
        pygame.display.flip()
        clock.tick(90)

    pygame.quit()
