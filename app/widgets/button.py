import pygame

from .. import theme
from .text import draw_text
from .tile import focus_ring


def draw_button(surface, rect, label, primary=True, focused=False, size=30, enabled=True):
    """Primary: orange fill, dark text. Secondary: dark fill, orange text."""
    if primary:
        fill, fg, border = theme.ACCENT, theme.BG, theme.ACCENT
    else:
        fill, fg, border = theme.SURFACE, theme.ACCENT, theme.OFF_TRACK
    if not enabled:
        fill, fg, border = theme.SURFACE, theme.MUTED_2, theme.OFF_TRACK
    pygame.draw.rect(surface, fill, rect, border_radius=theme.RADIUS)
    pygame.draw.rect(surface, border, rect, width=3, border_radius=theme.RADIUS)
    draw_text(surface, label.upper(), "display", size, fg, rect.center, anchor="center")
    if focused:
        focus_ring(surface, rect)
