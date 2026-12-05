"""Controller and keyboard input, turned into a few actions.

Screens only ever see actions, never raw buttons, so supporting another
controller means changing the tables below and nothing else.
"""

import pygame

UP, DOWN, LEFT, RIGHT = "up", "down", "left", "right"
SELECT, BACK, REFRESH = "select", "back", "refresh"

KEYS = {
    pygame.K_UP: UP,
    pygame.K_DOWN: DOWN,
    pygame.K_LEFT: LEFT,
    pygame.K_RIGHT: RIGHT,
    pygame.K_RETURN: SELECT,
    pygame.K_SPACE: SELECT,
    pygame.K_KP_ENTER: SELECT,
    pygame.K_ESCAPE: BACK,
    pygame.K_BACKSPACE: BACK,
    pygame.K_r: REFRESH,
    pygame.K_F5: REFRESH,
}

# SDL GameController buttons: the same names for Xbox, PlayStation, 8BitDo…
CONTROLLER_BUTTONS = {
    pygame.CONTROLLER_BUTTON_A: SELECT,
    pygame.CONTROLLER_BUTTON_B: BACK,
    pygame.CONTROLLER_BUTTON_Y: REFRESH,
    pygame.CONTROLLER_BUTTON_DPAD_UP: UP,
    pygame.CONTROLLER_BUTTON_DPAD_DOWN: DOWN,
    pygame.CONTROLLER_BUTTON_DPAD_LEFT: LEFT,
    pygame.CONTROLLER_BUTTON_DPAD_RIGHT: RIGHT,
}

# Plain joysticks (not recognised as game controllers): Xbox-style numbering.
JOYSTICK_BUTTONS = {0: SELECT, 1: BACK, 3: REFRESH}

HATS = {(0, 1): UP, (0, -1): DOWN, (-1, 0): LEFT, (1, 0): RIGHT}

STICK_DEADZONE = 0.6
STICK_REPEAT_MS = 220


class Input:
    """Opens controllers and translates events into actions."""

    def __init__(self):
        self._controllers = []
        self._joysticks = []
        self._last_stick = 0
        try:
            from pygame._sdl2 import controller  # pygame 2

            self._controller_mod = controller
            controller.init()
        except Exception:  # pragma: no cover - depends on the SDL build
            self._controller_mod = None
        self.rescan()

    def rescan(self):
        """Open every connected controller (also called on hot-plug)."""
        self._controllers.clear()
        self._joysticks.clear()
        if not pygame.joystick.get_init():
            pygame.joystick.init()
        for i in range(pygame.joystick.get_count()):
            if self._controller_mod and self._controller_mod.is_controller(i):
                self._controllers.append(self._controller_mod.Controller(i))
            else:
                joystick = pygame.joystick.Joystick(i)
                joystick.init()
                self._joysticks.append(joystick)

    def translate(self, event):
        """The action for one pygame event, or None."""
        if event.type == pygame.KEYDOWN:
            return KEYS.get(event.key)
        if event.type == pygame.CONTROLLERBUTTONDOWN:
            return CONTROLLER_BUTTONS.get(event.button)
        if event.type == pygame.JOYBUTTONDOWN and not self._controllers:
            return JOYSTICK_BUTTONS.get(event.button)
        if event.type == pygame.JOYHATMOTION:
            return HATS.get(tuple(event.value))
        if event.type in (pygame.CONTROLLERAXISMOTION, pygame.JOYAXISMOTION):
            return self._stick(event)
        if event.type in (pygame.CONTROLLERDEVICEADDED, pygame.JOYDEVICEADDED,
                          pygame.CONTROLLERDEVICEREMOVED, pygame.JOYDEVICEREMOVED):
            self.rescan()
        return None

    def _stick(self, event):
        value = event.value
        if isinstance(value, int):  # controller axes are -32768..32767
            value = value / 32767
        if abs(value) < STICK_DEADZONE:
            return None
        now = pygame.time.get_ticks()
        if now - self._last_stick < STICK_REPEAT_MS:
            return None
        self._last_stick = now
        if event.axis == 1:
            return DOWN if value > 0 else UP
        if event.axis == 0:
            return RIGHT if value > 0 else LEFT
        return None
