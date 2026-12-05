#!/usr/bin/env python3
"""Regenerate the app screenshots used in docs/USAGE.md.

    python3 scripts/screenshots.py [OUT_DIR]     (default: docs/images/app)

Drives the real app with the fake backend, headless, and saves each screen.
"""

import os
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

from app import input as inp  # noqa: E402
from app import theme  # noqa: E402
from app.main import App  # noqa: E402
from app.screens import LogsScreen, ProviderScreen, ServersScreen  # noqa: E402
from app.screens import home  # noqa: E402
from common.fake_backend import FakeBackend  # noqa: E402


def settle(app):
    app.step([])
    deadline = time.time() + 5
    while app.jobs._running and time.time() < deadline:
        time.sleep(0.01)
        app.step([])
    app.step([])


def new_app(scenario):
    surface = pygame.display.set_mode((theme.WIDTH, theme.HEIGHT))
    app = App(FakeBackend(scenario, delay=0), surface)
    settle(app)
    return app


def shoot(app, out_dir, name):
    app.screen.draw(app.surface)
    path = os.path.join(out_dir, f"{name}.png")
    pygame.image.save(app.surface, path)
    print(path)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "images", "app")
    os.makedirs(out_dir, exist_ok=True)
    pygame.display.init()
    pygame.font.init()
    pygame.joystick.init()

    app = new_app("connected")
    shoot(app, out_dir, "home-connected")

    app = new_app("off")
    shoot(app, out_dir, "home-not-protected")

    app = new_app("blocked")
    shoot(app, out_dir, "home-internet-blocked")
    app.screen.focus = home.KILLSWITCH
    shoot(app, out_dir, "home-kill-switch-focused")

    app = new_app("auth_failed")
    app.screen.handle(inp.SELECT)
    settle(app)
    shoot(app, out_dir, "home-login-rejected")
    app.push(LogsScreen(app))
    settle(app)
    shoot(app, out_dir, "logs-login-rejected")

    app = new_app("connected")
    for cls, name in ((ServersScreen, "servers"), (ProviderScreen, "providers"), (LogsScreen, "logs")):
        app.push(cls(app))
        settle(app)
        shoot(app, out_dir, name)
        app.pop()
        settle(app)
    pygame.quit()


if __name__ == "__main__":
    main()
