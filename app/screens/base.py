import pygame

from .. import input as inp
from .. import theme
from ..widgets import chevron, draw_hints, draw_text


class Screen:
    """A screen on the stack. Subclasses override what they need."""

    title = ""
    hints = [("A", "Select"), ("B", "Back"), ("Y", "Refresh")]

    def __init__(self, app):
        self.app = app

    # Lifecycle -----------------------------------------------------------
    def on_enter(self):
        """Called when the screen becomes the top of the stack."""

    def on_result(self, result):
        """A background job finished (see jobs.Result)."""

    def handle(self, action):
        """One input action. Default: B goes back."""
        if action == inp.BACK:
            self.app.pop()

    # Drawing --------------------------------------------------------------
    def draw(self, surface):
        surface.fill(theme.BG)
        self.draw_header(surface)
        self.draw_body(surface)
        draw_hints(surface, self.hints)

    def draw_header(self, surface):
        """Back button and title, as on the sub-screens of the design."""
        center = (theme.MARGIN_X + 22, theme.TOP + 22)
        pygame.draw.circle(surface, theme.SURFACE, center, 22)
        chevron(surface, (center[0] - 1, center[1]), theme.TEXT, direction="left", size=7)
        draw_text(surface, self.title.upper(), "display", 34, theme.TEXT,
                  (theme.MARGIN_X + 60, theme.TOP + 22), anchor="midleft")

    def draw_body(self, surface):
        pass

    # Layout helpers -------------------------------------------------------
    @staticmethod
    def body_rect():
        top = theme.TOP + 44 + 28
        bottom = theme.HEIGHT - theme.FOOTER_H - 24
        return pygame.Rect(theme.MARGIN_X, top, theme.WIDTH - 2 * theme.MARGIN_X, bottom - top)
