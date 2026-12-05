import pygame

from .. import theme
from .text import draw_text


def draw_hints(surface, hints):
    """The button hints along the bottom: [("A", "Select"), ("B", "Back"), …]."""
    top = theme.HEIGHT - theme.FOOTER_H
    pygame.draw.line(surface, theme.LINE, (theme.MARGIN_X, top), (theme.WIDTH - theme.MARGIN_X, top), 1)
    x = theme.MARGIN_X
    cy = top + theme.FOOTER_H // 2
    for button, label in hints:
        pygame.draw.circle(surface, theme.RAISED, (x + 14, cy), 14)
        draw_text(surface, button, "bold", 16, theme.TEXT, (x + 14, cy), anchor="center")
        rect = draw_text(surface, label, "regular", 18, theme.MUTED, (x + 36, cy), anchor="midleft")
        x = rect.right + 28
