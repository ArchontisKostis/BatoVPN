import pygame

from .. import theme
from .icons import chevron
from .text import draw_text
from .toggle import draw_toggle


def focus_ring(surface, rect, radius=theme.RADIUS):
    """The orange focus highlight: a 3px border plus a soft outer glow."""
    glow = pygame.Surface((rect.width + 16, rect.height + 16), pygame.SRCALPHA)
    pygame.draw.rect(glow, (*theme.ACCENT, 70), glow.get_rect(), width=6, border_radius=radius + 8)
    surface.blit(glow, (rect.x - 8, rect.y - 8))
    pygame.draw.rect(surface, theme.ACCENT, rect, width=3, border_radius=radius)


def draw_tile(surface, rect, title, subtitle="", focused=False, chip=None, trailing="chevron", toggle_on=False,
              title_size=22):
    """A settings tile: optional chip on the left, title and subtitle, and a
    chevron or a toggle on the right."""
    pygame.draw.rect(surface, theme.SURFACE, rect, border_radius=theme.RADIUS)
    x = rect.x + 24
    if chip:
        chip_rect = pygame.Rect(x, rect.centery - 16, 48, 32)
        pygame.draw.rect(surface, theme.RAISED, chip_rect, border_radius=6)
        if callable(chip):
            chip(surface, chip_rect)
        else:
            draw_text(surface, chip, "bold", 16, theme.TEXT, chip_rect.center, anchor="center")
        x = chip_rect.right + 16
    right_space = 110 if trailing == "toggle" else 60
    text_w = rect.right - right_space - x
    if subtitle:
        draw_text(surface, title, "semibold", title_size, theme.TEXT, (x, rect.centery - 2), anchor="bottomleft",
                  max_width=text_w)
        draw_text(surface, subtitle, "regular", 16, theme.MUTED, (x, rect.centery + 2), anchor="topleft",
                  max_width=text_w)
    else:
        draw_text(surface, title, "semibold", title_size, theme.TEXT, (x, rect.centery), anchor="midleft",
                  max_width=text_w)
    if trailing == "chevron":
        chevron(surface, (rect.right - 32, rect.centery), theme.MUTED, size=8)
    elif trailing == "toggle":
        draw_toggle(surface, pygame.Rect(rect.right - 24 - 64, rect.centery - 17, 64, 34), toggle_on)
    if focused:
        focus_ring(surface, rect)
