"""Home: connection status, the main button and the settings tiles."""

import pygame

from .. import input as inp
from .. import theme
from ..widgets import draw_button, draw_hints, draw_text, draw_tile, shield, wifi, wrap
from .base import Screen

MAIN, PROVIDER, SERVER, KILLSWITCH, AUTOCONNECT, LOGS = range(6)


def home_state(status, connecting):
    """What Home shows: loading | connecting | on | blocked | off.

    Pure, so the phone app can share the rule (docs/12): the cases live in
    tests/fixtures/home-state-cases.json, for both test suites.
    """
    if status is None:
        return "loading"
    if connecting or status["vpn"] == "connecting":
        return "connecting"
    if status["vpn"] == "on":
        return "on"
    return "blocked" if status["killswitch"]["enabled"] else "off"


def format_uptime(seconds):
    if seconds is None:
        return "--"
    h, rest = divmod(int(seconds), 3600)
    m, s = divmod(rest, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


class HomeScreen(Screen):
    hints = [("A", "Select"), ("B", "Exit to Batocera"), ("Y", "Refresh status")]

    def __init__(self, app):
        super().__init__(app)
        self.focus = MAIN

    # State ------------------------------------------------------------------
    def view(self):
        """Everything the status card needs, derived from the backend status."""
        status = self.app.status
        state = home_state(status, self.app.jobs.running("connect"))
        if state == "loading":
            return {"state": "loading", "label": "Checking…", "sub": "Reading the VPN status", "color": theme.TEXT,
                    "mark": "dash", "fg": theme.MUTED_2, "bg": theme.RAISED}
        meta = status.get("server_meta") or {}
        server = meta.get("label") or status.get("server") or "no server"
        if state == "connecting":
            return {"state": "connecting", "label": "Connecting…", "sub": server, "color": theme.ACCENT,
                    "mark": "dash", "fg": theme.ACCENT, "bg": (58, 46, 25)}
        if state == "on":
            return {"state": "on", "label": "Connected", "sub": f"{server} · OpenVPN", "color": theme.OK,
                    "mark": "check", "fg": theme.OK, "bg": (24, 56, 45)}
        if state == "blocked":
            return {"state": "blocked", "label": "Internet blocked", "sub": "Kill switch is on and the VPN is off",
                    "color": theme.WARN, "mark": "x", "fg": theme.WARN, "bg": (64, 40, 31),
                    "text": "Only your local network works. Connect, or turn off the kill switch to use your "
                            "normal internet."}
        return {"state": "off", "label": "Not protected", "sub": "VPN is off", "color": theme.TEXT,
                "mark": "dash", "fg": theme.MUTED_2, "bg": theme.RAISED,
                "text": f"Your traffic goes out through your normal internet. Press A to connect to {server}."}

    # Input ------------------------------------------------------------------
    def handle(self, action):
        if action == inp.BACK:
            self.app.quit()
        elif action == inp.UP:
            self.focus = max(MAIN, self.focus - 1)
        elif action == inp.DOWN:
            self.focus = min(LOGS, self.focus + 1)
        elif action == inp.LEFT:
            self.focus = MAIN
        elif action == inp.RIGHT and self.focus == MAIN:
            self.focus = PROVIDER
        elif action == inp.REFRESH:
            self.app.refresh_status(full=True)
        elif action == inp.SELECT:
            self.select()

    def select(self):
        app, status = self.app, self.app.status
        if self.focus == MAIN:
            state = self.view()["state"]
            if state in ("on", "connecting"):
                app.cancelled = state == "connecting"
                app.run("disconnect", app.backend.disconnect)
            elif state in ("off", "blocked"):
                app.flash(None)
                app.run("connect", app.backend.connect)
        elif self.focus == PROVIDER:
            from .provider import ProviderScreen
            app.push(ProviderScreen(app))
        elif self.focus == SERVER:
            from .servers import ServersScreen
            app.push(ServersScreen(app))
        elif self.focus == LOGS:
            from .logs import LogsScreen
            app.push(LogsScreen(app))
        elif self.focus == KILLSWITCH and status:
            on = not status["killswitch"]["enabled"]
            status["killswitch"]["enabled"] = on  # optimistic; the next status read confirms
            app.run("killswitch", app.backend.set_killswitch, on)
        elif self.focus == AUTOCONNECT and status:
            on = not status["autoconnect"]
            status["autoconnect"] = on
            app.run("autoconnect", app.backend.set_autoconnect, on)

    # Drawing ----------------------------------------------------------------
    def draw(self, surface):
        surface.fill(theme.BG)
        self.draw_top_bar(surface)
        body = self.body_rect()
        card = pygame.Rect(body.x, body.y, 640, body.height)
        self.draw_status_card(surface, card)
        tiles_x = card.right + 32
        self.draw_tiles(surface, pygame.Rect(tiles_x, body.y, body.right - tiles_x, body.height))
        draw_hints(surface, self.hints)

    def draw_top_bar(self, surface):
        shield(surface, (theme.MARGIN_X + 17, theme.TOP + 22), 32, theme.ACCENT, width=3)
        draw_text(surface, "BATOVPN", "display", 34, theme.TEXT, (theme.MARGIN_X + 48, theme.TOP + 22),
                  anchor="midleft")
        online = bool(self.app.status and self.app.status.get("network"))
        label = "Network connected" if online else ("No network" if self.app.status else "")
        if label:
            rect = draw_text(surface, label, "regular", 18, theme.MUTED, (theme.WIDTH - theme.MARGIN_X, theme.TOP + 22),
                             anchor="midright")
            wifi(surface, (rect.x - 22, theme.TOP + 18), theme.MUTED, size=18, connected=online)

    def draw_status_card(self, surface, card):
        v = self.view()
        status = self.app.status or {}
        pygame.draw.rect(surface, theme.SURFACE, card, border_radius=16)
        x, y = card.x + 32, card.y + 32
        pygame.draw.circle(surface, v["bg"], (x + 38, y + 38), 38)
        shield(surface, (x + 38, y + 38), 40, v["fg"], mark=v["mark"], width=3)
        draw_text(surface, v["label"], "display", 44, v["color"], (x + 96, y + 36), anchor="bottomleft")
        draw_text(surface, v["sub"], "regular", 20, theme.TEXT_2, (x + 96, y + 42), anchor="topleft",
                  max_width=card.right - x - 128)
        y += 76 + 28

        if v["state"] == "on":
            cells = [
                ("Public IP", status.get("public_ip") or "--"),
                ("Uptime", format_uptime(status.get("uptime_s"))),
                ("Ping", f"{status['ping_ms']} ms" if status.get("ping_ms") is not None else "--"),
                ("DNS", status.get("dns") or "--"),
            ]
            for i, (label, value) in enumerate(cells):
                cx = x + (i % 2) * 288
                cy = y + (i // 2) * 72
                draw_text(surface, label.upper(), "medium", 14, theme.MUTED_2, (cx, cy))
                draw_text(surface, value, "mono", 20, theme.TEXT, (cx, cy + 22), max_width=270)
        elif v.get("text"):
            for i, line in enumerate(wrap(v["text"], "regular", 20, card.width - 64)):
                draw_text(surface, line, "regular", 20, theme.TEXT_2, (x, y + i * 28))

        message = self.app.message
        if message and v["state"] != "on":
            lines = wrap(message, "medium", 18, card.width - 64)[:3]
            top = card.bottom - 32 - 72 - 20 - len(lines) * 24
            for i, line in enumerate(lines):
                draw_text(surface, line, "medium", 18, theme.WARN, (x, top + i * 24))

        button = pygame.Rect(card.x + 32, card.bottom - 32 - 72, card.width - 64, 72)
        labels = {"on": "Disconnect", "connecting": "Cancel", "off": "Connect", "blocked": "Connect",
                  "loading": "Connect"}
        draw_button(surface, button, labels[v["state"]], primary=v["state"] in ("off", "blocked"),
                    focused=self.focus == MAIN, enabled=v["state"] != "loading")

    def draw_tiles(self, surface, area):
        status = self.app.status or {}
        meta = status.get("server_meta") or {}
        ks = (status.get("killswitch") or {}).get("enabled", False)
        tiles = [
            (PROVIDER, dict(title="Provider", subtitle=status.get("provider_label") or "--", chip=_provider_chip)),
            (SERVER, dict(title="Server", subtitle=meta.get("label") or "No server files", chip=meta.get("cc") or "--")),
            (KILLSWITCH, dict(title="Kill switch", subtitle="Block internet unless the VPN is on", trailing="toggle",
                              toggle_on=ks)),
            (AUTOCONNECT, dict(title="Connect at boot", subtitle="Start the VPN when Batocera gets online",
                               trailing="toggle", toggle_on=status.get("autoconnect", False))),
            (LOGS, dict(title="Logs and troubleshooting", subtitle="Connection checks and vpn.log")),
        ]
        y = area.y
        for index, kwargs in tiles:
            draw_tile(surface, pygame.Rect(area.x, y, area.width, theme.TILE_H), focused=self.focus == index, **kwargs)
            y += theme.TILE_H + 12


def _provider_chip(surface, rect):
    shield(surface, rect.center, 18, theme.TEXT, width=2)
