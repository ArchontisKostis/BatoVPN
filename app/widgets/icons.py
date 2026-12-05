"""Small line icons drawn with pygame primitives (no image files to ship)."""

import pygame


def _shield_points(cx, cy, s):
    # Outline of a shield, s = half height.
    return [
        (cx, cy - s), (cx + s * 0.82, cy - s * 0.64), (cx + s * 0.82, cy - s * 0.05),
        (cx + s * 0.55, cy + s * 0.6), (cx, cy + s), (cx - s * 0.55, cy + s * 0.6),
        (cx - s * 0.82, cy - s * 0.05), (cx - s * 0.82, cy - s * 0.64),
    ]


def shield(surface, center, size, color, mark=None, width=3):
    """A shield outline; mark is "check", "x", "dash" or None."""
    cx, cy = center
    s = size / 2
    pygame.draw.lines(surface, color, True, _shield_points(cx, cy, s), width)
    m = s * 0.38
    if mark == "check":
        pygame.draw.lines(surface, color, False,
                          [(cx - m, cy), (cx - m * 0.25, cy + m * 0.75), (cx + m, cy - m * 0.6)], width)
    elif mark == "x":
        pygame.draw.line(surface, color, (cx - m * 0.8, cy - m * 0.8), (cx + m * 0.8, cy + m * 0.8), width)
        pygame.draw.line(surface, color, (cx + m * 0.8, cy - m * 0.8), (cx - m * 0.8, cy + m * 0.8), width)
    elif mark == "dash":
        pygame.draw.line(surface, color, (cx - m, cy), (cx + m, cy), width)


def chevron(surface, center, color, direction="right", size=10, width=3):
    cx, cy = center
    if direction == "right":
        points = [(cx - size / 2, cy - size), (cx + size / 2, cy), (cx - size / 2, cy + size)]
    else:
        points = [(cx + size / 2, cy - size), (cx - size / 2, cy), (cx + size / 2, cy + size)]
    pygame.draw.lines(surface, color, False, points, width)


def wifi(surface, center, color, size=22, connected=True):
    cx, cy = center
    for i, r in enumerate((size * 0.95, size * 0.62, size * 0.3)):
        rect = pygame.Rect(0, 0, r * 2, r * 2)
        rect.center = (cx, cy + size * 0.45)
        if connected or i == 2:
            pygame.draw.arc(surface, color, rect, 0.8, 2.35, 3)
    pygame.draw.circle(surface, color, (cx, int(cy + size * 0.42)), 3)
    if not connected:
        pygame.draw.line(surface, color, (cx - size * 0.6, cy - size * 0.4), (cx + size * 0.6, cy + size * 0.6), 3)
