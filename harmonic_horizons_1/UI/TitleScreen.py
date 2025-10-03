import pygame
import sys, os
import math, random

parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(parent_dir)
from resources.UIElements import Button, Stars
from system.settings import SettingsManager
from system.scene import Scene
from resources.tools import load_frames_from_spritesheet
from resources.environment import MusicStaff, generate_bird_positions

# Constants

BUTTON_WIDTH = 350
BUTTON_HEIGHT = 85
BUTTON_MARGIN = 25
BORDER_RADIUS = 50  # Radius for rounded corners

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


class Ship(pygame.sprite.Sprite):
    def __init__(self, center_x, center_y, image_path, frame_count):
        super().__init__()
        self.current_frame = 0
        self.frame_delay = 200 / 1000
        normal_frames, frame_width, frame_height = load_frames_from_spritesheet(
            image_path, frame_count, 1
        )
        grayscale_frames = [
            pygame.transform.grayscale(frame) for frame in normal_frames
        ]
        inverted_frames = [pygame.transform.invert(frame) for frame in normal_frames]
        self.frames = normal_frames + grayscale_frames + inverted_frames
        self.image = self.frames[self.current_frame]
        self.rect = self.image.get_rect()
        self.rect.center = (center_x, center_y)
        self.accumulated_time = 0

    def update(self, dt):
        self.accumulated_time += dt  # Accumulate the delta time
        # If accumulated time exceeds the threshold, shift to the next frame
        if self.accumulated_time >= self.frame_delay:
            self.current_frame = (self.current_frame + 1) % len(self.frames)
            self.image = self.frames[self.current_frame]
            self.accumulated_time = 0  # Reset accumulated time after switching frame


class Stars(pygame.sprite.Sprite):
    def __init__(self, x, y, move_direction, radius=1):
        super().__init__()
        self.image = pygame.Surface(
            (radius * 2, radius * 2), pygame.SRCALPHA
        )  # Surface with transparency
        self.image.fill((0, 0, 0, 0))  # Transparent fill
        pygame.draw.circle(
            self.image, (255, 255, 255), (radius, radius), radius
        )  # Draw a white circle (star)
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)  # Position the star at the specified coordinates
        self.speed = random.randint(1, 3)
        self.move_direction = move_direction

    def update(self, screen_width, dt):
        self.rect.x += self.move_direction * math.ceil(self.speed * dt)

        # Keep stars within bounds (reset to the other side)
        if self.rect.x < 0:
            self.rect.x = screen_width  # Reset to the right side
        elif self.rect.x > screen_width:
            self.rect.x = 0  # Reset to the left side


class Bird(pygame.sprite.Sprite):
    def __init__(self, x, y, move_direction, speed, radius=1):
        super().__init__()
        self.image = pygame.Surface(
            (radius * 2, radius * 2), pygame.SRCALPHA
        )  # Surface with transparency
        # self.image.fill((0, 0, 0, 0))  # Transparent fill
        # pygame.draw.circle(self.image, (255, 255, 255), (radius, radius), radius)  # Draw a white circle (star)
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)  # Position the star at the specified coordinates
        self.speed = speed
        self.move_direction = move_direction

    def update(self, frame, screen_width, dt):
        self.image = frame
        self.rect.x += self.move_direction * math.ceil(self.speed * dt)

        # Keep stars within bounds (reset to the other side)
        if self.rect.x < 0:
            self.rect.x = screen_width  # Reset to the right side
        elif self.rect.x > screen_width:
            self.rect.x = 0  # Reset to the left side


class BirdGroup(pygame.sprite.Group):
    def __init__(self, bird_frames, *sprites):
        super().__init__(*sprites)
        self.bird_frames = bird_frames
        self.frame_delay_static = 50 / 1000
        self.frame_delay_collision = 1 / 2000
        self.accumulated_time = 0
        self.frame_delay = self.frame_delay_static
        self.current_frame = 0
        self.image = pygame.Surface((1, 1), pygame.SRCALPHA)

    def update(self, screen_width, dt):
        self.accumulated_time += dt
        if self.accumulated_time >= self.frame_delay:
            self.current_frame = (self.current_frame + 1) % 18
            self.accumulated_time = 0
            self.image = self.bird_frames[self.current_frame]
        super().update(self.image, screen_width, dt)


class TitleBackground:
    def __init__(
        self,
        screen_width,
        screen_height,
        image_path,
        bird_path,
        ship_path,
        fish_path="",
    ):
        self.width = screen_width
        self.height = screen_height  # Half the screen height
        self.background_surface = pygame.Surface(
            (self.width, self.height), pygame.SRCALPHA
        )
        self.image = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self.assets, self.frame_width, self.frame_height = load_frames_from_spritesheet(
            image_path, 25, 2
        )
        self.base_speed = 50
        self.length = len(self.assets)  # equals 50
        self.background_frames = self.assets[: int(self.length / 2)]
        self.sea_frames = self.assets[int(self.length / 2) :]
        # Define speeds and offsets
        self.accumulated_time = 0
        self.frame_delay_static = 160 / 1000
        self.frame_delay = self.frame_delay_static
        self.current_frame = 0

        self.ship = Ship(self.width * 3 // 4, self.height * 15 // 16, ship_path, 11)
        self.bird_path = bird_path
        self.background_frame = self.image
        self.sea_frame = self.image
        # Load frames from the spritesheet (parallax layers)

        # Pre-render snowflake images
        self.create_birds(50)
        # Re-create snow with optimized snowflakes
        self.stars_group = pygame.sprite.Group()
        self.create_stars(200)

    def create_birds(self, num_birds=100):
        self.bird_frames, bird_width, bird_height = load_frames_from_spritesheet(
            self.bird_path, 24, 1
        )
        self.birds_group = BirdGroup(self.bird_frames)
        bird_positions = generate_bird_positions(
            num_birds, self.width, self.height // 3
        )
        for position in bird_positions:
            bird = Bird(round(position[0]), round(position[1]), 1, position[2])
            self.birds_group.add(bird)

    def create_stars(self, num_drops=500):
        for _ in range(num_drops):
            x = random.randint(0, self.width)
            y = random.randint(-self.height, self.height // 3)
            speed = random.uniform(500, 550)
            star = Stars(x, y, 1, 2)
            self.stars_group.add(star)

    def update(self, dt):
        self.accumulated_time += dt
        if self.accumulated_time >= self.frame_delay:
            self.current_frame = (self.current_frame + 1) % len(self.background_frames)
            self.accumulated_time = 0
            self.background_frame = self.background_frames[self.current_frame]
            self.sea_frame = self.sea_frames[self.current_frame]
        self.ship.update(dt)
        self.stars_group.update(self.width, dt)
        self.birds_group.update(self.width, dt)

    def draw(self, surface, y_pos):
        self.image.fill("white")
        self.background_surface.blit(self.background_frame, (0, 0))
        self.stars_group.draw(self.background_surface)

        self.background_surface.blit(self.sea_frame, (0, 0))
        self.background_surface.blit(self.ship.image, self.ship.rect)
        for bird in self.birds_group:
            self.background_surface.blit(bird.image, bird.rect)
        surface.blit(self.background_surface, (0, y_pos))


class TitleScreen(Scene):
    def __init__(self, setting, screen, clock):
        super().__init__(setting, screen, clock)
        # Larger font for the title
        self.title_text = "HARMONIC HORIZONS"  # Game title
        self.choosen_state = ""
        self.name = "title"
        self.loading_assets()
        self.set_fonts()
        self.background_init()
        # Load the title image
        self.title_surface_list, title_width, title_height = (
            load_frames_from_spritesheet(self.title_path, 2, 1)
        )
        self.title_surface = pygame.Surface(
            (title_width, title_height), pygame.SRCALPHA
        )
        self.title_surface.blit(self.title_surface_list[1])
        self.title_width = title_width
        self.title_height = title_height
        # Button setup
        start_x = self.setting.screen_width // 2 - BUTTON_WIDTH // 2
        start_y = (
            self.setting.screen_height // 2
            - (3 * BUTTON_HEIGHT + 2 * BUTTON_MARGIN) // 2
            + 100
        )
        self.buttons = [
            Button(
                start_x, start_y, BUTTON_WIDTH, BUTTON_HEIGHT, "Play", BORDER_RADIUS
            ),
            Button(
                start_x,
                start_y + BUTTON_HEIGHT + BUTTON_MARGIN,
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                "Settings",
                BORDER_RADIUS,
            ),
            Button(
                start_x,
                start_y + 2 * (BUTTON_HEIGHT + BUTTON_MARGIN),
                BUTTON_WIDTH,
                BUTTON_HEIGHT,
                "Quit Game",
                BORDER_RADIUS,
            ),
        ]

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
        self.clef_path = os.path.join(self.assets_dir, "sol_clef.png")
        self.title_path = os.path.join(self.assets_dir, "bigger logo complete.png")
        self.background_path = os.path.join(self.assets_dir, "wallpaper.png")
        self.bird_path = os.path.join(self.assets_dir, "bird.png")
        self.font_path = os.path.join(self.fonts_dir, "DynaPuff-Regular.ttf")
        self.ship_path = os.path.join(self.assets_dir, "sink boat.png")

    def set_fonts(self):
        self.font = pygame.font.Font(self.font_path, 42)

    def background_init(self):
        wave_params = [
            {
                "amplitude": 50,
                "frequency": 0.001,
                "speed": 1.2,
                "offset": -math.pi / 2,
                "y_offset": self.setting.screen_height * 0.15 + 75 * i,
            }
            for i in range(5)
        ]
        separator_positions = [20, self.setting.screen_width - 100]
        self.music_staff = MusicStaff(
            self.setting.screen_width,
            self.setting.screen_height,
            wave_params,
            self.clef_path,
            separator_positions,
        )
        self.background = TitleBackground(
            self.setting.screen_width,
            self.setting.screen_height,
            self.background_path,
            self.bird_path,
            self.ship_path,
        )

    def update_hover_states(self):
        """Update which button is hovered based on the selected index."""
        for i, button in enumerate(self.buttons):
            button.is_hovered = i == self.selected_index

    def handle_events(self, event, input):
        """Handle events for the title screen."""
        if input["jump"]:
            if self.selected_index == 0:
                print("Starting game...")  # Placeholder for starting the game
                return {"target": "level_chooser", "action": None, "data": None}
            elif self.selected_index == 1:
                print("Opening settings...")  # Placeholder for settings
                return {"target": "main_settings", "action": None, "data": None}
            elif self.selected_index == 2:
                print("Quitting game...")
                return {"target": None, "action": "quit", "data": None}
        elif input["up"]:
            self.selected_index = (self.selected_index - 1) % len(self.buttons)
            self.update_hover_states()

        elif input["down"]:
            self.selected_index = (self.selected_index + 1) % len(self.buttons)
            self.update_hover_states()

        return {"target": None, "action": None, "data": None}

    def update(self):
        dt, current_time = self.update_time()
        for button in self.buttons:
            button.update(dt)
        self.background.update(dt)
        self.music_staff.update(dt)
        self.last_frame_time = current_time

    def draw(self):
        """Draw the title screen."""
        self.screen.fill("white")
        self.background.draw(self.screen, 0)
        self.music_staff.draw(self.screen)

        self.screen.blit(
            self.title_surface,
            (
                self.setting.screen_width / 2 - self.title_width / 2,
                self.setting.screen_height / 4 - self.title_height / 2,
            ),
        )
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
    pygame.display.set_caption("Title Screen")
    clock = pygame.time.Clock()
    # Initialize the title screen
    title_screen = TitleScreen(setting, screen, clock)
    running = True
    lock = None
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            title_screen.handle_events(event, detection_result, lock)
        title_screen.update()
        title_screen.draw()
        pygame.display.flip()
        clock.tick(setting.fps)

    pygame.quit()
    sys.exit()
