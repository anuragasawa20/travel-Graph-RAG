"""
Terminal color and styling utilities
Uses ANSI escape codes for cross-platform color support
"""


class Colors:
    """ANSI color codes for terminal output"""

    # Reset
    RESET = "\033[0m"

    # Text styles
    BOLD = "\033[1m"
    DIM = "\033[2m"
    ITALIC = "\033[3m"
    UNDERLINE = "\033[4m"
    BLINK = "\033[5m"
    REVERSE = "\033[7m"

    # Foreground colors
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    # Bright foreground colors
    BRIGHT_BLACK = "\033[90m"
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"

    # Background colors
    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN = "\033[46m"
    BG_WHITE = "\033[47m"


class Style:
    """Predefined color combinations for different message types"""

    # Headers
    HEADER = Colors.BOLD + Colors.CYAN
    SUBHEADER = Colors.BOLD + Colors.BLUE

    # Status messages
    SUCCESS = Colors.BOLD + Colors.GREEN
    WARNING = Colors.BOLD + Colors.YELLOW
    ERROR = Colors.BOLD + Colors.RED
    INFO = Colors.BOLD + Colors.BLUE

    # Special elements
    EMOJI = Colors.BRIGHT_YELLOW
    HIGHLIGHT = Colors.BOLD + Colors.BRIGHT_CYAN
    DIM = Colors.DIM + Colors.WHITE

    # Data sections
    PINECONE = Colors.BOLD + Colors.MAGENTA
    NEO4J = Colors.BOLD + Colors.GREEN
    AI = Colors.BOLD + Colors.CYAN

    # Values
    ID = Colors.YELLOW
    SCORE = Colors.BRIGHT_GREEN
    NAME = Colors.BRIGHT_CYAN
    TAG = Colors.BRIGHT_MAGENTA


def colorize(text: str, color: str) -> str:
    """Wrap text with color codes"""
    return f"{color}{text}{Colors.RESET}"


def bold(text: str) -> str:
    """Make text bold"""
    return f"{Colors.BOLD}{text}{Colors.RESET}"


def success(text: str) -> str:
    """Green success message"""
    return colorize(text, Style.SUCCESS)


def warning(text: str) -> str:
    """Yellow warning message"""
    return colorize(text, Style.WARNING)


def error(text: str) -> str:
    """Red error message"""
    return colorize(text, Style.ERROR)


def info(text: str) -> str:
    """Blue info message"""
    return colorize(text, Style.INFO)


def header(text: str) -> str:
    """Cyan header"""
    return colorize(text, Style.HEADER)


def highlight(text: str) -> str:
    """Bright cyan highlight"""
    return colorize(text, Style.HIGHLIGHT)


def dim(text: str) -> str:
    """Dimmed text"""
    return colorize(text, Style.DIM)


# Separator styles
def separator(char="=", length=80, color=Colors.BRIGHT_BLUE) -> str:
    """Create a colored separator line"""
    return colorize(char * length, color)


def double_separator(length=80) -> str:
    """Create a double-line separator"""
    return colorize("═" * length, Colors.BRIGHT_CYAN)


def thin_separator(length=80) -> str:
    """Create a thin separator"""
    return colorize("─" * length, Colors.BRIGHT_BLACK)
