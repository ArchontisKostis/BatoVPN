"""Colors, fonts and sizes from the design (docs/05-ui-design.md).

Everything visual that more than one screen uses lives here, so a restyle is
a change to this file only.
"""

import os

import pygame

# Screens are drawn on a 1280x720 canvas; SDL scales it to the display.
WIDTH, HEIGHT = 1280, 720
MARGIN_X = 48
TOP = 32
FOOTER_H = 64

BG = (16, 18, 21)            # #101215
SURFACE = (26, 29, 34)       # #1A1D22
RAISED = (42, 47, 55)        # #2A2F37
LINE = (38, 42, 49)          # #262A31
TEXT = (242, 243, 245)       # #F2F3F5
TEXT_2 = (196, 200, 207)     # #C4C8CF
MUTED = (169, 174, 183)      # #A9AEB7
MUTED_2 = (142, 148, 160)    # #8E94A0
ACCENT = (245, 165, 36)      # #F5A524  focus and primary button
OK = (61, 220, 160)          # #3DDCA0  connected, passed
OK_TRACK = (46, 158, 116)    # #2E9E74  toggle on
OFF_TRACK = (58, 63, 72)     # #3A3F48  toggle off
WARN = (255, 138, 91)        # #FF8A5B  blocked, failed
LOG_BG = (11, 12, 14)        # #0B0C0E

RADIUS = 12
TILE_H = 84
FPS = 30

_FONT_DIR = os.path.join(os.path.dirname(__file__), "assets", "fonts")
_FONT_FILES = {
    "regular": "barlow-latin-400-normal.ttf",
    "medium": "barlow-latin-500-normal.ttf",
    "semibold": "barlow-latin-600-normal.ttf",
    "bold": "barlow-latin-700-normal.ttf",
    "display": "barlow-condensed-latin-700-normal.ttf",
    "mono": "jetbrains-mono-latin-500-normal.ttf",
}
_cache = {}


def reset_fonts():
    """Forget cached fonts. Needed after pygame.quit(): fonts from an earlier
    pygame session must never be used again (they crash on render)."""
    _cache.clear()


def font(kind, size):
    """A cached font; falls back to pygame's default if a file is missing."""
    key = (kind, size)
    if key not in _cache:
        path = os.path.join(_FONT_DIR, _FONT_FILES.get(kind, _FONT_FILES["regular"]))
        try:
            _cache[key] = pygame.font.Font(path, size)
        except (FileNotFoundError, OSError):
            _cache[key] = pygame.font.Font(None, int(size * 1.25))
    return _cache[key]
