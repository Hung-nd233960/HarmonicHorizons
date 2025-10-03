import pygame
import time


class PlayerInput:
    def __init__(self, mode="pass-through", debounce_time=0.1):
        """
        Initialize the PlayerInput class.

        :param mode: The input mode, either "pass-through", "debounce", or "discontinuous".
        :param debounce_time: The time (in seconds) for which the input is considered active in "discontinuous" mode.
        """
        self.mode = mode
        self.debounce_time = debounce_time
        self.last_input = False
        self.last_output = False
        self.last_time = 0
        self.output_duration = debounce_time / 2

    def process_input(self, input_signal):
        """
        Process the input signal based on the current mode.

        :param input_signal: Boolean or custom signal representing the input.
        :return: Boolean representing the output.
        """
        current_time = time.time()

        if self.mode == "pass-through":
            # In pass-through mode, output is the same as input.
            self.last_output = input_signal

        elif self.mode == "debounce":
            # In debounce mode, limit the output duration.
            if input_signal:
                if not self.last_input:  # New press
                    self.last_output = True
                    self.last_time = current_time
                elif current_time - self.last_time <= self.debounce_time:
                    self.last_output = True
                else:
                    self.last_output = False
            else:  # Input is released
                self.last_output = False

        elif self.mode == "discontinuous":
            if input_signal:
                if (
                    current_time - self.last_time >= self.debounce_time
                ):  # Wait for debounce_time to pass
                    self.last_output = True  # Trigger output to True
                    self.last_time = current_time  # Update the last time
                else:
                    self.last_output = False
            else:
                self.last_output = False

        self.last_input = input_signal
        return self.last_output


class InputManager:
    def __init__(self, setting, detection_result=None):
        """
        Initialize the InputManager with input adapters and key modes.

        :param setting: Game settings object.
        :param detection_result: Gesture detection results (optional).
        :return: Initialized InputManager instance.
        """
        self.input_sources = (
            {}
        )  # Maps input IDs (keys, buttons, gestures) to PlayerInput objects
        self.device_adapters = {}  # List of input adapters (e.g., keyboard, controller)
        self.add_adapter("keyboard", KeyboardAdapter())
        self.add_adapter("controller", ControllerAdapter())
        self.controller_enabled = False
        self.rumble_enabled = setting.rumble
        self.current_command = None
        self.command_start_time = None
        self.command_queue = []
        self.motion_enabled = False
        self.hit_keys = [pygame.K_SPACE, "button_a", "clapped"]
        self.down_keys = [pygame.K_DOWN, "hat_down", "left_hand_down"]
        self.up_keys = [pygame.K_UP, "hat_up", "left_hand_up"]
        self.resume_keys = [pygame.K_ESCAPE, "button_back", "cross_arm", "menu_button"]

    def add_adapter(self, name, adapter):
        """
        Add a new input adapter (e.g., KeyboardAdapter, ControllerAdapter).
        """
        self.device_adapters[name] = adapter

    def map_input(self, input_id, mode="pass-through", debounce_time=0.1):
        """
        Map an input signal (from any device) to a PlayerInput object.
        :param input_id: Unique identifier for the input (e.g., key, button, gesture ID).
        :param mode: "pass-through" or "debounce".
        :param debounce_time: Time in seconds for debounce mode.
        """
        self.input_sources[input_id] = PlayerInput(mode, debounce_time)

    def unmap_input(self, input_id):
        """
        Remove an input mapping.
        """
        if input_id in self.input_sources:
            del self.input_sources[input_id]

    def change_input_mode(self, input_id, new_mode, new_debounce_time=0.1):
        """
        Change the mode of an existing input mapping (e.g., switch between "pass-through" and "debounce").
        :param input_id: The input ID to modify.
        :param new_mode: The new mode to set for the input (either "pass-through" or "debounce").
        :param new_debounce_time: The new debounce time to apply in debounce mode.
        """
        if input_id in self.input_sources.values():
            player_input = self.input_sources[input_id]
            player_input.mode = new_mode
            player_input.debounce_time = new_debounce_time
        else:
            print(f"Input ID {input_id} is not mapped yet.")

    def update_adapters(self):
        self.controller_enabled = bool(self.device_adapters["controller"].state_check())

    def rumble_controller(self, mode):
        """
        Add a rumble command to the queue.
        """
        if not self.rumble_enabled:
            return

        # duplicate command check
        if mode in self.command_queue:
            return

        if mode in ["light", "smooth", "stop"]:
            self.command_queue.append(mode)
            print(f"Command added to queue: {mode}")

    def update_rumble(self, current_time):
        """
        Process the rumble commands.
        Call this function in the main loop.
        """
        # If no current command, fetch from the queue
        if self.current_command is None and self.command_queue:
            self.current_command = self.command_queue.pop(0)
            self.command_start_time = current_time

            # Send the command to the controller
            controller = self.device_adapters.get("controller")
            if controller:
                controller.rumble(self.current_command)

        # Handle the duration of the "light" command
        if self.current_command == "light":
            if (
                current_time - self.command_start_time >= 0.2
            ):  # Light rumble lasts 0.2 seconds
                self.current_command = None  # Mark as done

        # Handle "stop" command
        elif self.current_command == "stop":
            if not self.command_queue:
                self.current_command = None  # Stop ends immediately

        # "Smooth" command continues until overridden
        elif self.current_command == "smooth":
            # Smooth remains active; only ends if overridden
            if self.command_queue and self.command_queue[0] != "smooth":
                self.current_command = None  # Allow override

    def process_inputs(self):
        """
        Process inputs from all adapters and return the output states.
        :return: A dictionary of input_id -> output signal.
        """

        outputs = {}

        # Collect signals from all adapters
        for adapter in self.device_adapters.values():
            signals = adapter.get_signals()  # Adapter-specific signal fetching
            for input_id, signal in signals.items():
                if input_id in self.input_sources:
                    outputs[input_id] = self.input_sources[input_id].process_input(
                        signal
                    )

        jump = any(outputs.get(input_id, False) for input_id in self.hit_keys)
        up = any(outputs.get(input_id, False) for input_id in self.up_keys)
        down = any(outputs.get(input_id, False) for input_id in self.down_keys)
        resume = any(outputs.get(input_id, False) for input_id in self.resume_keys)
        return {"jump": jump, "up": up, "down": down, "resume": resume}


class KeyboardAdapter:
    def get_signals(self):
        """
        Return a dictionary of key states for specific keys.
        :return: {key: boolean} (e.g., {pygame.K_SPACE: True})
        """
        keys = pygame.key.get_pressed()
        key_ids = [
            pygame.K_UP,
            pygame.K_DOWN,
            pygame.K_LEFT,
            pygame.K_RIGHT,
            pygame.K_SPACE,
            pygame.K_a,
            pygame.K_d,
            pygame.K_w,
            pygame.K_s,
            pygame.K_ESCAPE,
        ]  # List of key IDs you care about

        # Only include keys we care about
        return {key: keys[key] for key in key_ids}


class ControllerAdapter:
    def __init__(self):
        pygame.joystick.init()
        self.light_rumble = (0.1, 0.3, 200)
        self.combo_rumble = (0.3, 0.4, 400)
        self.smooth_rumble = (0.1, 0.1, 0)
        self.state_check()

    def state_check(self):
        self.joysticks = [
            pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())
        ]

        return pygame.joystick.get_count()

    def get_signals(self):
        signals = {}
        for joystick in self.joysticks:
            hat = joystick.get_hat(0)
            signals["hat_up"] = hat[1] == 1
            signals["hat_down"] = hat[1] == -1
            signals["button_a"] = joystick.get_button(0)
            signals["button_back"] = joystick.get_button(1)
            signals["menu_button"] = joystick.get_button(7)
        return signals

    def rumble(self, mode):
        if mode == "light":
            self.set_rumble(
                self.light_rumble[0], self.light_rumble[1], self.light_rumble[2]
            )
        elif mode == "combo":
            self.set_rumble(
                self.combo_rumble[0], self.combo_rumble[1], self.combo_rumble[2]
            )
        elif mode == "smooth":
            self.set_rumble(
                self.smooth_rumble[0], self.smooth_rumble[1], self.smooth_rumble[2]
            )
        elif mode == "stop":
            self.set_rumble(0, 0, -1)

    def set_rumble(self, lo, hi, duration_ms):
        if duration_ms == -1:
            for joystick in self.joysticks:
                try:
                    joystick.stop_rumble()
                except AttributeError:
                    print("Rumble not supported on this controller.")
        else:
            for joystick in self.joysticks:
                try:
                    joystick.rumble(lo, hi, duration_ms)
                except AttributeError:
                    print("Rumble not supported on this controller.")


class MotionAdapter:
    def __init__(self, detection_result):
        self.detection_result = detection_result  # Custom gesture recognition system

    def get_signals(self):
        """
        Return a dictionary of gesture states.
        :return: {gesture_id: boolean}
        """
        return self.detection_result  # API call


if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    pygame.display.set_caption("Rumble Test")

    class Settings:
        def __init__(self):
            self.detection = False

    input_manager = InputManager(Settings())
    input_manager.add_adapter(KeyboardAdapter())

    input_manager.map_input(pygame.K_SPACE, mode="discontinuous", debounce_time=0.5)

    clock = pygame.time.Clock()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()

        command = input_manager.process_inputs()
        screen.fill((0, 0, 0))

        if command["jump"]:
            pygame.draw.circle(screen, (255, 0, 0), (400, 300), 50)
            for adapter in input_manager.device_adapters:
                if isinstance(adapter, ControllerAdapter):
                    adapter.set_rumble(1.0, 1.0, 200)

        pygame.display.flip()
        clock.tick(60)
