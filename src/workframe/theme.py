RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
UNDERLINE = "\033[4m"

FG_SLATE = "\033[38;5;245m"
FG_BLUE = "\033[38;5;75m"
FG_CYAN = "\033[38;5;81m"
FG_GREEN = "\033[38;5;114m"
FG_AMBER = "\033[38;5;179m"
FG_ORANGE = "\033[38;5;208m"
FG_RED = "\033[38;5;203m"
FG_WHITE = "\033[38;5;255m"
FG_BLACK = "\033[38;5;232m"
FG_PURPLE = "\033[38;5;141m"
FG_TEAL = "\033[38;5;44m"

BG_NAVY = "\033[48;5;236m"
BG_PANEL = "\033[48;5;234m"
BG_HIGHLIGHT = "\033[48;5;220m"
BG_HIGHLIGHT_SOFT = "\033[48;5;238m"
BG_STATUS = "\033[48;5;237m"


def paint(text: str, *codes: str) -> str:
    if not codes:
        return text
    return "{0}{1}{2}".format("".join(codes), text, RESET)
