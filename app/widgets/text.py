from .. import theme


def draw_text(surface, text, kind, size, color, pos, anchor="topleft", max_width=None):
    """Draw one line; returns its rect. Long text is cut with an ellipsis."""
    f = theme.font(kind, size)
    if max_width:
        text = ellipsize(text, kind, size, max_width)
    image = f.render(text, True, color)
    rect = image.get_rect(**{anchor: pos})
    surface.blit(image, rect)
    return rect


def ellipsize(text, kind, size, max_width):
    f = theme.font(kind, size)
    if f.size(text)[0] <= max_width:
        return text
    while text and f.size(text + "…")[0] > max_width:
        text = text[:-1]
    return text + "…"


def wrap(text, kind, size, max_width):
    """Split text into lines that fit max_width."""
    f = theme.font(kind, size)
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if f.size(candidate)[0] <= max_width or not line:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines
