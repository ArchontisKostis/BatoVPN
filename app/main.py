#!/usr/bin/env python3
"""BatoVPN app: the game loop and the screen stack.

    python3 app/main.py                 on Batocera (fullscreen, real backend)
    python3 app/main.py --fake --windowed
                                        on a PC, with believable fake data
    python3 app/main.py --fake --scenario blocked --screen home --screenshot home.png
                                        render one screen to an image (docs)
"""

import argparse
import os
import sys
import time

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from app import theme  # noqa: E402
from common.backend import BackendError, RealBackend  # noqa: E402
from common.fake_backend import FakeBackend  # noqa: E402
from app.input import Input  # noqa: E402
from app.jobs import Jobs  # noqa: E402
from app.screens import HomeScreen, LogsScreen, ProviderScreen, ServersScreen  # noqa: E402

STATUS_EVERY = 3.0          # seconds between quick status reads
FULL_STATUS_EVERY = 15.0    # seconds between reads that include public IP and ping
BUSY_STATUS_EVERY = 1.0     # while connecting

ACTIONS = ("connect", "disconnect", "killswitch", "autoconnect", "provider")


class App:
    def __init__(self, backend, surface):
        theme.reset_fonts()
        self.backend = backend
        self.surface = surface
        self.jobs = Jobs()
        self.input = Input()
        self.status = None
        self.message = None
        self.message_level = "error"
        self.running = True
        self.cancelled = False
        self.stack = []
        self._last_status = 0.0
        self._last_full = 0.0
        self.push(HomeScreen(self))
        self.refresh_status(full=True)

    # Screen stack ---------------------------------------------------------
    @property
    def screen(self):
        return self.stack[-1]

    def push(self, screen):
        self.stack.append(screen)
        screen.on_enter()

    def pop(self):
        if len(self.stack) > 1:
            self.stack.pop()
            self.screen.on_enter()

    def quit(self):
        self.running = False

    # Work -----------------------------------------------------------------
    def run(self, name, fn, *args):
        return self.jobs.submit(name, fn, *args)

    def refresh_status(self, full=False):
        now = time.monotonic()
        self._last_status = now
        if full:
            self._last_full = now
        self.run("status", self.backend.status, not full)

    def flash(self, text, level="error"):
        self.message = text
        self.message_level = level

    def _poll(self):
        now = time.monotonic()
        every = BUSY_STATUS_EVERY if self.jobs.running("connect") else STATUS_EVERY
        if now - self._last_full >= FULL_STATUS_EVERY and (self.status or {}).get("vpn") == "on":
            self.refresh_status(full=True)
        elif now - self._last_status >= every:
            self.refresh_status(full=False)

    def _on_result(self, result):
        if result.name == "status":
            if result.ok:
                if self.status and self.status.get("public_ip") and not result.value.get("public_ip") \
                        and result.value.get("vpn") == "on":
                    result.value["public_ip"] = self.status["public_ip"]  # quick reads skip the IP lookup
                self.status = result.value
        elif result.name in ACTIONS:
            if result.name == "connect" and self.cancelled:
                self.cancelled = False  # the user pressed Cancel: its outcome is not an error
            elif not result.ok:
                error = result.error
                self.flash(error.message if isinstance(error, BackendError) else str(error))
            self.refresh_status(full=result.name in ("connect", "provider"))
        self.screen.on_result(result)

    # Loop -----------------------------------------------------------------
    def step(self, events):
        for event in events:
            if event.type == pygame.QUIT:
                self.quit()
                continue
            action = self.input.translate(event)
            if action:
                self.screen.handle(action)
        for result in self.jobs.drain():
            self._on_result(result)
        self._poll()
        self.screen.draw(self.surface)

    def loop(self):
        clock = pygame.time.Clock()
        while self.running:
            self.step(pygame.event.get())
            pygame.display.flip()
            clock.tick(theme.FPS)
        self.jobs.shutdown()


SCREENS = {"home": None, "servers": ServersScreen, "provider": ProviderScreen, "logs": LogsScreen}


def screenshot(app, screen_name, path, focus=None, frames=60):
    """Settle all background work, then save one frame."""
    if SCREENS.get(screen_name):
        app.push(SCREENS[screen_name](app))
    if focus is not None:
        app.screen.focus = focus
    for _ in range(frames):
        app.step([])
        if not app.jobs._running:
            app.step([])
            break
        time.sleep(0.02)
    pygame.image.save(app.surface, path)


def main(argv=None):
    parser = argparse.ArgumentParser(description="BatoVPN")
    parser.add_argument("--fake", action="store_true", help="use made-up data instead of the batovpn command")
    parser.add_argument("--scenario", default="connected",
                        choices=["connected", "off", "blocked", "auth_failed", "offline"])
    parser.add_argument("--windowed", action="store_true", help="run in a window (development)")
    parser.add_argument("--cli", help="path to the batovpn command")
    parser.add_argument("--screenshot", metavar="PNG", help="render one screen to a file and exit")
    parser.add_argument("--screen", default="home", choices=list(SCREENS))
    parser.add_argument("--focus", type=int)
    args = parser.parse_args(argv)

    if args.screenshot:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.display.init()
    pygame.font.init()
    pygame.joystick.init()

    if args.fake:
        backend = FakeBackend(args.scenario, delay=0 if args.screenshot else 0.6)
    else:
        backend = RealBackend(args.cli)

    flags = 0 if args.screenshot else pygame.SCALED | (0 if args.windowed else pygame.FULLSCREEN)
    surface = pygame.display.set_mode((theme.WIDTH, theme.HEIGHT), flags)
    pygame.display.set_caption("BatoVPN")
    pygame.mouse.set_visible(bool(args.windowed))

    app = App(backend, surface)
    if args.screenshot:
        screenshot(app, args.screen, args.screenshot, args.focus)
    else:
        app.loop()
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
