"""Screens driven by actions against the fake backend, rendered headless."""

import time

import pygame
import pytest

from app import input as inp
from app import theme
from app.backend import FakeBackend
from app.main import App
from app.screens import HomeScreen, LogsScreen, ProviderScreen, ServersScreen
from app.screens import home as home_mod


@pytest.fixture
def make_app():
    apps = []

    def factory(scenario="connected"):
        pygame.display.init()
        pygame.font.init()
        pygame.joystick.init()
        surface = pygame.display.set_mode((theme.WIDTH, theme.HEIGHT))
        app = App(FakeBackend(scenario, delay=0), surface)
        settle(app)
        apps.append(app)
        return app

    yield factory
    for app in apps:
        app.jobs.shutdown()
    pygame.quit()


def settle(app, timeout=3):
    """Run frames until no background job is left."""
    deadline = time.time() + timeout
    app.step([])
    while app.jobs._running and time.time() < deadline:
        time.sleep(0.01)
        app.step([])
    app.step([])


def press(app, *actions):
    for action in actions:
        app.screen.handle(action)
        settle(app)


def test_home_shows_the_three_states(make_app):
    assert make_app("connected").screen.view()["label"] == "Connected"
    assert make_app("blocked").screen.view()["label"] == "Internet blocked"
    assert make_app("off").screen.view()["label"] == "Not protected"


def test_disconnect_with_kill_switch_on_shows_internet_blocked(make_app):
    app = make_app("connected")
    press(app, inp.SELECT)  # focus starts on Disconnect
    assert app.status["vpn"] == "off"
    assert app.screen.view()["state"] == "blocked"


def test_connect_from_blocked(make_app):
    app = make_app("blocked")
    press(app, inp.SELECT)
    assert app.screen.view()["state"] == "on"


def test_kill_switch_toggle_is_only_lifted_on_request(make_app):
    app = make_app("blocked")
    home = app.screen
    home.focus = home_mod.KILLSWITCH
    press(app, inp.SELECT)
    assert app.status["killswitch"]["enabled"] is False
    assert home.view()["state"] == "off"


def test_tiles_open_their_screens_and_back_returns(make_app):
    app = make_app()
    for focus, cls in ((home_mod.PROVIDER, ProviderScreen), (home_mod.SERVER, ServersScreen),
                       (home_mod.LOGS, LogsScreen)):
        app.screen.focus = focus
        press(app, inp.SELECT)
        assert isinstance(app.screen, cls)
        press(app, inp.BACK)
        assert isinstance(app.screen, HomeScreen)


def test_back_on_home_exits(make_app):
    app = make_app()
    press(app, inp.BACK)
    assert app.running is False


def test_picking_a_server_connects_to_it(make_app):
    app = make_app("off")
    app.push(ServersScreen(app))
    settle(app)
    assert app.screen.servers and app.screen.servers[0].get("ping_ms") is not None
    press(app, inp.DOWN, inp.DOWN, inp.SELECT)
    assert isinstance(app.screen, HomeScreen)
    assert app.status["vpn"] == "on"
    assert app.status["server"] == "bg-04.protonvpn.udp"


def test_picking_a_provider_switches(make_app):
    app = make_app("connected")
    app.push(ProviderScreen(app))
    settle(app)
    press(app, inp.DOWN, inp.SELECT)
    assert app.status["provider"] == "generic"
    assert app.status["vpn"] == "on"


def test_login_rejected_shows_a_plain_message(make_app):
    app = make_app("auth_failed")
    press(app, inp.SELECT)
    assert "OpenVPN / IKEv2 login" in (app.message or "")
    app.push(LogsScreen(app))
    settle(app)
    assert any(c["name"] == "Login" and c["ok"] is False for c in app.screen.checks)


def test_every_screen_renders_in_every_scenario(make_app):
    for scenario in ("connected", "off", "blocked", "auth_failed", "offline"):
        app = make_app(scenario)
        for cls in (ServersScreen, ProviderScreen, LogsScreen):
            app.push(cls(app))
            settle(app)
            app.screen.draw(app.surface)
            app.pop()
        app.screen.draw(app.surface)


def test_cancel_while_connecting_is_not_reported_as_an_error(make_app):
    app = make_app("off")
    app.backend.delay = 0.3  # connect takes ~1 s
    app.screen.handle(inp.SELECT)
    app.step([])
    assert app.screen.view()["state"] == "connecting"
    app.backend.scenario = "auth_failed"  # the pending connect will now fail
    app.backend.last_error = {"code": "AUTH_FAILED", "message": "rejected"}
    app.screen.handle(inp.SELECT)  # Cancel
    settle(app, timeout=5)
    assert app.message is None
