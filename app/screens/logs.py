"""Logs and troubleshooting: checks in order, the end of vpn.log, plain-language errors."""

import pygame

from .. import input as inp
from .. import theme
from ..widgets import draw_button, draw_text, ellipsize, wrap
from .base import Screen

RESTART, SAVE = 0, 1


def _plain(line):
    # The bundled fonts have no arrow glyph.
    return line.replace("→", "->")


class LogsScreen(Screen):
    title = "Logs and troubleshooting"
    hints = [("A", "Select"), ("B", "Back"), ("Y", "Run checks again")]

    def __init__(self, app):
        super().__init__(app)
        self.checks = None
        self.lines = None
        self.focus = RESTART

    def on_enter(self):
        self.load()

    def load(self):
        self.checks = None
        self.app.run("checks", self.app.backend.checks)
        self.app.run("log", self.app.backend.log, 12)

    def on_result(self, result):
        if result.name == "checks":
            self.checks = result.value if result.ok else []
        elif result.name == "log":
            self.lines = result.value if result.ok else [str(result.error)]
        elif result.name == "save_log" and result.ok:
            self.app.flash(f"Log saved to {result.value}", level="info")
        elif result.name == "connect":
            self.load()

    def handle(self, action):
        if action == inp.BACK:
            self.app.pop()
        elif action == inp.REFRESH:
            self.load()
        elif action in (inp.LEFT, inp.UP):
            self.focus = RESTART
        elif action in (inp.RIGHT, inp.DOWN):
            self.focus = SAVE
        elif action == inp.SELECT:
            if self.focus == RESTART:
                self.app.flash(None)
                self.app.run("connect", self.app.backend.connect)
            else:
                self.app.run("save_log", self.app.backend.save_log)

    def draw_body(self, surface):
        body = self.body_rect()
        left = pygame.Rect(body.x, body.y, 440, body.height)
        right = pygame.Rect(left.right + 32, body.y, body.right - left.right - 32, body.height)
        self.draw_checks(surface, left)
        self.draw_log(surface, right)

    def draw_checks(self, surface, area):
        y = area.y
        rows = self.checks if self.checks is not None else [{"name": n, "ok": "pending", "detail": "Checking…"} for n in
                                                            ("Network", "Provider server", "Login", "Tunnel", "DNS",
                                                             "Kill switch")]
        for check in rows[:6]:
            rect = pygame.Rect(area.x, y, area.width, 60)
            pygame.draw.rect(surface, theme.SURFACE, rect, border_radius=theme.RADIUS)
            self.draw_mark(surface, (rect.x + 32, rect.centery), check["ok"])
            draw_text(surface, check["name"], "semibold", 20, theme.TEXT, (rect.x + 56, rect.centery), anchor="midleft")
            draw_text(surface, check.get("detail", ""), "regular", 16, theme.MUTED, (rect.right - 20, rect.centery),
                      anchor="midright", max_width=200)
            y += 70
        busy = self.app.jobs.running("connect")
        half = (area.width - 10) // 2
        draw_button(surface, pygame.Rect(area.x, y + 6, half, 60), "Restarting…" if busy else "Restart VPN",
                    primary=True, focused=self.focus == RESTART, size=24, enabled=not busy)
        draw_button(surface, pygame.Rect(area.x + half + 10, y + 6, half, 60), "Save log", primary=False,
                    focused=self.focus == SAVE, size=24)

    @staticmethod
    def draw_mark(surface, center, ok):
        x, y = center
        if ok is True:
            pygame.draw.lines(surface, theme.OK, False, [(x - 9, y), (x - 3, y + 7), (x + 10, y - 7)], 3)
        elif ok is False:
            pygame.draw.line(surface, theme.WARN, (x - 7, y - 7), (x + 7, y + 7), 3)
            pygame.draw.line(surface, theme.WARN, (x + 7, y - 7), (x - 7, y + 7), 3)
        elif ok == "pending":
            pygame.draw.circle(surface, theme.MUTED_2, center, 7, 2)
        else:
            pygame.draw.line(surface, theme.MUTED_2, (x - 7, y), (x + 7, y), 3)

    def draw_log(self, surface, area):
        pygame.draw.rect(surface, theme.LOG_BG, area, border_radius=16)
        pygame.draw.rect(surface, theme.LINE, area, width=1, border_radius=16)
        x, y, w = area.x + 24, area.y + 22, area.width - 48
        draw_text(surface, "vpn.log", "semibold", 20, theme.TEXT, (x, y))
        draw_text(surface, "Last 12 lines", "regular", 15, theme.MUTED_2, (area.right - 24, y + 4), anchor="topright")
        y += 40
        for line in (self.lines or ["Reading the log…"])[-12:]:
            line = _plain(line)
            color = theme.TEXT_2
            if "Initialization Sequence Completed" in line:
                color = theme.OK
            elif line.strip().startswith("->") or "AUTH_FAILED" in line:
                color = theme.WARN
            draw_text(surface, ellipsize(line, "mono", 13, w), "mono", 13, color, (x, y))
            y += 21

        message = self.explanation()
        lines = wrap(message, "regular", 16, w - 32)[:3]
        box_h = 28 + len(lines) * 23
        box = pygame.Rect(x, area.bottom - 24 - box_h, w, box_h)
        pygame.draw.rect(surface, theme.SURFACE, box, border_radius=10)
        for i, line in enumerate(lines):
            draw_text(surface, line, "regular", 16, theme.TEXT_2, (box.x + 16, box.y + 14 + i * 23))

    def explanation(self):
        if self.app.message:
            return self.app.message
        error = (self.app.status or {}).get("last_error")
        if error:
            return error["message"]
        if self.checks and all(c["ok"] is not False for c in self.checks):
            return "No problems found."
        return "Known errors are explained here in plain words."
