"""Provider picker: every provider plugin found on disk."""

import pygame

from .. import input as inp
from .. import theme
from ..widgets import draw_text, focus_ring, shield, wrap
from .base import Screen

ROW_H, ROW_GAP = 96, 12


class ProviderScreen(Screen):
    title = "Choose provider"
    hints = [("A", "Use provider"), ("B", "Back"), ("Y", "Refresh list")]

    def __init__(self, app):
        super().__init__(app)
        self.providers = None
        self.focus = 0

    def on_enter(self):
        self.app.run("providers", self.app.backend.providers)

    def on_result(self, result):
        if result.name == "providers":
            if result.ok:
                self.providers = result.value
                self.focus = next((i for i, p in enumerate(self.providers) if p.get("active")), 0)
            else:
                self.app.flash(str(result.error))

    def handle(self, action):
        if action == inp.BACK:
            self.app.pop()
        elif action == inp.REFRESH:
            self.providers = None
            self.on_enter()
        elif not self.providers:
            return
        elif action == inp.UP:
            self.focus = max(0, self.focus - 1)
        elif action == inp.DOWN:
            self.focus = min(len(self.providers) - 1, self.focus + 1)
        elif action == inp.SELECT:
            chosen = self.providers[self.focus]
            if not chosen.get("active"):
                self.app.flash(None)
                self.app.run("provider", self.app.backend.set_provider, chosen["id"])
            self.app.pop()

    def draw_body(self, surface):
        body = self.body_rect()
        list_w = body.width - 360 - 32
        if self.providers is None:
            draw_text(surface, "Looking for providers…", "regular", 20, theme.MUTED, (body.x, body.y))
        else:
            for i, provider in enumerate(self.providers[:4]):
                rect = pygame.Rect(body.x, body.y + i * (ROW_H + ROW_GAP), list_w, ROW_H)
                self.draw_row(surface, rect, provider, focused=i == self.focus)
        self.draw_panel(surface, pygame.Rect(body.right - 360, body.y, 360, 0))

    def draw_row(self, surface, rect, provider, focused):
        pygame.draw.rect(surface, theme.SURFACE, rect, border_radius=theme.RADIUS)
        chip = pygame.Rect(rect.x + 24, rect.centery - 24, 48, 48)
        pygame.draw.rect(surface, theme.RAISED, chip, border_radius=10)
        shield(surface, chip.center, 24, theme.TEXT, width=2)
        x = chip.right + 18
        draw_text(surface, provider["label"], "semibold", 24, theme.TEXT, (x, rect.centery), anchor="bottomleft")
        draw_text(surface, provider.get("description", ""), "regular", 16, theme.MUTED, (x, rect.centery + 4),
                  max_width=rect.width - 280)
        count = provider.get("servers", 0)
        draw_text(surface, f"{count} server{'s' if count != 1 else ''}", "regular", 17, theme.TEXT_2,
                  (rect.right - 76, rect.centery), anchor="midright")
        if provider.get("active"):
            pygame.draw.lines(surface, theme.OK, False,
                              [(rect.right - 50, rect.centery), (rect.right - 42, rect.centery + 8),
                               (rect.right - 28, rect.centery - 8)], 3)
        if focused:
            focus_ring(surface, rect)

    def draw_panel(self, surface, rect):
        inner_w = rect.width - 56
        blocks = [
            ("semibold", 22, theme.TEXT, "Add a provider"),
            ("regular", 17, theme.TEXT_2, "Each provider is one file. Copy it to:"),
            ("code", 14, theme.TEXT, "system/batovpn/lib/providers/"),
            ("regular", 17, theme.TEXT_2, "Its servers go in their own folder, and its login stays separate from "
                                          "other providers."),
            ("regular", 15, theme.MUTED_2, "Switching provider disconnects first, then connects to that "
                                           "provider's last server."),
        ]
        y = rect.y + 28
        drawn = []
        for kind, size, color, text in blocks:
            if kind == "code":
                drawn.append(("code", y, text))
                y += 62
                continue
            for line in wrap(text, kind, size, inner_w):
                drawn.append((kind, size, color, y, line))
                y += int(size * 1.45)
            y += 16
        pygame.draw.rect(surface, theme.SURFACE, pygame.Rect(rect.x, rect.y, rect.width, y - rect.y + 12),
                         border_radius=16)
        for item in drawn:
            if item[0] == "code":
                box = pygame.Rect(rect.x + 28, item[1], inner_w, 46)
                pygame.draw.rect(surface, theme.BG, box, border_radius=8)
                draw_text(surface, item[2], "mono", 14, theme.TEXT, (box.x + 14, box.centery), anchor="midleft")
            else:
                kind, size, color, cy, line = item
                draw_text(surface, line, kind, size, color, (rect.x + 28, cy))
