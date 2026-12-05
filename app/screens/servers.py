"""Server picker: the active provider's server files, with measured ping."""

import pygame

from .. import input as inp
from .. import theme
from ..widgets import draw_text, focus_ring, wrap
from .base import Screen

ROW_H, ROW_GAP, VISIBLE = 76, 10, 5


class ServersScreen(Screen):
    title = "Choose server"
    hints = [("A", "Connect to server"), ("B", "Back"), ("Y", "Refresh list")]

    def __init__(self, app):
        super().__init__(app)
        self.servers = None
        self.focus = 0
        self.scroll = 0

    def on_enter(self):
        self.load()

    def load(self):
        self.app.run("servers", self.app.backend.servers)
        self.app.run("servers_ping", self.app.backend.servers, True)

    def on_result(self, result):
        if result.name in ("servers", "servers_ping") and result.ok:
            if result.name == "servers" and self.servers is not None:
                return  # keep the list with pings if it arrived first
            self.servers = result.value
            if result.name == "servers":
                self.focus = next((i for i, s in enumerate(self.servers) if s.get("current")), 0)
                self._keep_visible()
        elif result.name in ("servers", "servers_ping"):
            self.app.flash(str(result.error))

    def handle(self, action):
        if action == inp.BACK:
            self.app.pop()
        elif action == inp.REFRESH:
            self.servers = None
            self.load()
        elif not self.servers:
            return
        elif action == inp.UP:
            self.focus = max(0, self.focus - 1)
        elif action == inp.DOWN:
            self.focus = min(len(self.servers) - 1, self.focus + 1)
        elif action == inp.SELECT:
            server = self.servers[self.focus]
            started = self.app.run("connect", self.app.backend.connect, server["id"])
            # Home shows the message: a connect already running wasn't replaced.
            self.app.flash(None if started else "Already connecting. Cancel it first to pick another server.",
                           level="info")
            self.app.pop()
        self._keep_visible()

    def _keep_visible(self):
        if self.focus < self.scroll:
            self.scroll = self.focus
        elif self.focus >= self.scroll + VISIBLE:
            self.scroll = self.focus - VISIBLE + 1

    def draw_body(self, surface):
        body = self.body_rect()
        list_w = body.width - 360 - 32
        if self.servers is None:
            draw_text(surface, "Looking for server files…", "regular", 20, theme.MUTED, (body.x, body.y))
        elif not self.servers:
            provider = (self.app.status or {}).get("provider", "<provider>")
            draw_text(surface, "No server files for this provider yet.", "semibold", 22, theme.TEXT, (body.x, body.y))
            draw_text(surface, f"Copy .ovpn files to system/batovpn/servers/{provider}/ and press Y.", "regular", 18,
                      theme.MUTED, (body.x, body.y + 34))
        else:
            for row, server in enumerate(self.servers[self.scroll:self.scroll + VISIBLE]):
                index = self.scroll + row
                rect = pygame.Rect(body.x, body.y + row * (ROW_H + ROW_GAP), list_w, ROW_H)
                self.draw_row(surface, rect, server, focused=index == self.focus)
            if len(self.servers) > VISIBLE:
                draw_text(surface, f"{self.focus + 1} / {len(self.servers)}", "regular", 16, theme.MUTED_2,
                          (body.x + list_w, body.bottom), anchor="bottomright")
        self.draw_panel(surface, pygame.Rect(body.right - 360, body.y, 360, 0))

    def draw_row(self, surface, rect, server, focused):
        pygame.draw.rect(surface, theme.SURFACE, rect, border_radius=theme.RADIUS)
        chip = pygame.Rect(rect.x + 24, rect.centery - 16, 48, 32)
        pygame.draw.rect(surface, theme.RAISED, chip, border_radius=6)
        draw_text(surface, server.get("cc") or "--", "bold", 16, theme.TEXT, chip.center, anchor="center")
        x = chip.right + 18
        draw_text(surface, server.get("label") or server["id"], "semibold", 22, theme.TEXT, (x, rect.centery - 1),
                  anchor="bottomleft", max_width=rect.width - 260)
        draw_text(surface, server["id"] + ".ovpn", "mono", 14, theme.MUTED, (x, rect.centery + 3),
                  max_width=rect.width - 260)
        ping = server.get("ping_ms")
        draw_text(surface, f"{ping} ms" if ping is not None else "…", "mono", 18, theme.TEXT_2,
                  (rect.right - 76, rect.centery), anchor="midright")
        if server.get("current"):
            pygame.draw.lines(surface, theme.OK, False,
                              [(rect.right - 50, rect.centery), (rect.right - 42, rect.centery + 8),
                               (rect.right - 28, rect.centery - 8)], 3)
        if focused:
            focus_ring(surface, rect)

    def draw_panel(self, surface, rect):
        provider = (self.app.status or {}).get("provider", "proton")
        lines = [
            ("semibold", 22, theme.TEXT, "Add more servers"),
            ("regular", 17, theme.TEXT_2, "Download OpenVPN files from your provider and copy them to:"),
            ("code", 14, theme.TEXT, f"system/batovpn/servers/{provider}/"),
            ("regular", 17, theme.TEXT_2, "They show up here after Refresh. Every server of a provider uses the "
                                          "same login."),
            ("regular", 15, theme.MUTED_2, "Ping is measured when this screen opens."),
        ]
        inner_w = rect.width - 56
        y = rect.y + 28
        drawn = []
        for kind, size, color, text in lines:
            if kind == "code":
                drawn.append(("code", y, text))
                y += 46 + 16
                continue
            for line in wrap(text, kind, size, inner_w):
                drawn.append((kind, size, color, y, line))
                y += int(size * 1.45)
            y += 16
        panel = pygame.Rect(rect.x, rect.y, rect.width, y - rect.y + 12)
        pygame.draw.rect(surface, theme.SURFACE, panel, border_radius=16)
        for item in drawn:
            if item[0] == "code":
                _, cy, text = item
                box = pygame.Rect(rect.x + 28, cy, inner_w, 46)
                pygame.draw.rect(surface, theme.BG, box, border_radius=8)
                draw_text(surface, text, "mono", 14, theme.TEXT, (box.x + 14, box.centery), anchor="midleft",
                          max_width=inner_w - 28)
            else:
                kind, size, color, cy, line = item
                draw_text(surface, line, kind, size, color, (rect.x + 28, cy))
