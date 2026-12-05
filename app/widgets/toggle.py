import pygame

from .. import theme


def draw_toggle(surface, rect, on):
    pygame.draw.rect(surface, theme.OK_TRACK if on else theme.OFF_TRACK, rect, border_radius=rect.height // 2)
    knob_r = rect.height // 2 - 4
    cx = rect.right - 4 - knob_r if on else rect.x + 4 + knob_r
    pygame.draw.circle(surface, (255, 255, 255), (cx, rect.centery), knob_r)
