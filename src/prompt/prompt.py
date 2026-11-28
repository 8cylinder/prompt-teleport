import csv
import datetime
import getpass
import hashlib
import os
import random
import re
import socket
import subprocess
import sys
import json
from dataclasses import dataclass, fields
from enum import Enum, auto
from pathlib import Path
from typing import Any
from pprint import pprint as pp  # noqa: F401
import colorsys
from typing import Tuple


class Segment(Enum):
    POETRY = auto()
    PIPENV = auto()
    SINK = auto()
    BRANCH = auto()
    USER = auto()
    TIME = auto()
    VIRTUAL = auto()
    VENV = auto()
    NIX = auto()
    FLOX_DEFAULT = auto()
    FLOX_LOCAL = auto()
    SSH = auto()
    PATH = auto()
    FILLER = auto()
    DOLLAR = auto()
    DDEV = auto()
    INVISIBLE = auto()
    ORB = auto()
    TTY = auto()


class Enviroment(Enum):
    LOCAL = auto()
    SSH = auto()
    ORB = auto()
    MULTIPASS = auto()
    DOCKER = auto()


def get_theme() -> dict[Any, Any]:
    remote = "Remote"
    local = "Local"
    environment = get_environment()
    if environment == Enviroment.SSH:
        return themes[remote]
    elif environment == Enviroment.ORB:
        return themes[remote]
    else:
        return themes[local]


def get_environment() -> Enviroment:
    location = Enviroment.LOCAL

    if os.environ.get("SSH_CLIENT"):
        location = Enviroment.SSH
    elif is_orb():
        location = Enviroment.ORB
    return location


def is_orb() -> bool:
    home = os.getenv("HOME", "")
    orb_path = Path("/Users")
    if orb_path.exists() and "/home/sm" in home:
        return True
    return False


@dataclass
class Ellipses:
    unicode_ellipsis: str = "…"  # "\u2026"
    ascii_ellipsis: str = "..."
    bar: str = "|"
    bars: str = "|||"
    large_square: str = "▉"  # "\u2589"
    small_square: str = "▮"  # "\u25ae"  ◼
    upper_left_square: str = "▘"
    xlarge_dot = "●"
    large_dot: str = "⏺"  # "\u25cf"
    medium_dot: str = "•"
    small_dot: str = "·"
    three_square: str = "▮▮▮"  # "\u25ae\u25ae\u25ae"
    three_dots: str = "●●●"  # "\u25cf\u25cf\u25cf"
    triple_bar: str = "⦀"
    ex: str = "╳"
    diagonal: str = "⧄"
    hr: str = "─"
    diamond = "♦"  # ◆♦♦︎♢
    green_dot = "🟢"
    red_dot = "🔴"
    blue_dot = "🔵"
    white_dot = "⚪️"

    @staticmethod
    def list_fields() -> list[str]:
        return [f.name for f in fields(Ellipses)]

    @staticmethod
    def list_values() -> list[str]:
        return [str(field.default) for field in fields(Ellipses)]

    @staticmethod
    def random() -> str:
        return random.choice(Ellipses.list_values())


def hsl(h: float, s: float, light: float) -> tuple[int, int, int]:
    """Return RGB tuple from HSL color values.

    :param h: Hue (0.0-1.0, where 0=red, 0.33=green, 0.67=blue, 1.0=red)
    :param s: Saturation (0.0-1.0, where 0=gray, 1=full color)
    :param light: Lightness (0.0-1.0, where 0=black, 0.5=normal, 1=white)
    :return: RGB tuple with values 0-255
    """
    r, g, b = colorsys.hls_to_rgb(h, light, s)
    return (int(r * 255), int(g * 255), int(b * 255))


# "segment-name": {
#     "fg": (R, G, B) | int | str,
#     "bg": (R, G, B) | int | str,
#     "bold": Bool,
#     "italic": Bool,
#     "underline": Bool,
# },
themes: dict[str, dict[Segment | str, dict[str, Any]]] = {
    "Local": {
        Segment.SINK: {"fg": (29, 135, 165), "bg": (13, 58, 101)},
        Segment.SSH: {"fg": "white", "bg": "red"},
        Segment.USER: {"fg": (136, 183, 108)},
        Segment.PATH: {"fg": (93, 159, 222)},
        Segment.TIME: {"fg": (52, 90, 125)},
        Segment.TTY: {"fg": (52, 90, 125)},
        Segment.PIPENV: {"fg": (70, 204, 64), "bg": (36, 135, 75)},
        Segment.BRANCH: {"fg": (236, 199, 0)},
        Segment.VIRTUAL: {"fg": (70, 204, 64), "bg": (25, 94, 52)},
        Segment.ORB: {"fg": (204, 0, 0), "bg": (66, 12, 5), "bold": True},
        Segment.POETRY: {"fg": (70, 204, 64), "bg": (25, 94, 52)},
        Segment.NIX: {"fg": "white", "bg": "green"},
        Segment.FLOX_DEFAULT: {"fg": hsl(0.1, 0.0, 0.3), "bg": hsl(0.1, 0.0, 0.1)},
        Segment.FLOX_LOCAL: {"fg": hsl(0.1, 0.5, 0.7), "bg": hsl(0.1, 0.6, 0.3)},
        Segment.VENV: {"fg": (239, 255, 0), "bg": (90, 95, 2)},
        Segment.DDEV: {"fg": (208, 127, 255)},
        Segment.FILLER: {"fg": (25, 61, 85)},
        # dollar styles are ignored for now.
        Segment.DOLLAR: {"fg": (239, 41, 41)},
        "snip_char": {"char": Ellipses.bar, "fg": "white"},
        "filler_char": {"char": Ellipses.small_dot},
    },
    "Remote": {
        Segment.SINK: {"fg": (252, 175, 62), "bg": (74, 70, 0)},
        Segment.USER: {"fg": (204, 0, 0), "bg": "", "italic": True},
        Segment.PATH: {"fg": (252, 175, 62), "bg": ""},
        Segment.SSH: {"fg": (204, 0, 0), "bg": (66, 12, 5)},
        Segment.TIME: {"fg": "red", "bg": ""},
        Segment.TTY: {"fg": "red", "bg": ""},
        Segment.PIPENV: {"fg": (70, 204, 64), "bg": (36, 135, 75)},
        Segment.BRANCH: {"fg": (252, 175, 62)},
        Segment.VIRTUAL: {"fg": (70, 204, 64), "bg": (25, 94, 52)},
        Segment.ORB: {"fg": (204, 0, 0), "bg": (66, 12, 5), "bold": True},
        Segment.POETRY: {"fg": (70, 204, 64), "bg": (25, 94, 52)},
        Segment.NIX: {"fg": "white", "bg": "green"},
        Segment.FLOX_DEFAULT: {"fg": hsl(0.1, 0.6, 0.5), "bg": hsl(0.1, 0.6, 0.15)},
        Segment.FLOX_LOCAL: {"fg": "white", "bg": hsl(0.1, 0.6, 0.15)},
        Segment.VENV: {"fg": (239, 255, 0), "bg": (90, 95, 2)},
        Segment.FILLER: {"fg": (65, 65, 65)},
        Segment.DOLLAR: {"fg": (204, 0, 0), "bg": (0, 0, 0)},
        "snip_char": {"char": Ellipses.large_square},
        "filler_char": {"char": Ellipses.small_dot},
    },
}


_ANSI_COLORS = {
    "black": 30,
    "red": 31,
    "green": 32,
    "yellow": 33,
    "blue": 34,
    "magenta": 35,
    "cyan": 36,
    "white": 37,
    "bright_black": 90,
    "bright_red": 91,
    "bright_green": 92,
    "bright_yellow": 93,
    "bright_blue": 94,
    "bright_magenta": 95,
    "bright_cyan": 96,
    "bright_white": 97,
    "reset": 0,
}


def _ansi_color(
    color: str | int | tuple[int, int, int] | None, background: bool
) -> str | None:
    """Return the ANSI SGR color code for ``color``, or None if none applies."""
    if color is None or color == "":
        return None
    if isinstance(color, (list, tuple)):
        r, g, b = color
        prefix = "48" if background else "38"
        return f"{prefix};2;{r};{g};{b}"
    if isinstance(color, int):
        prefix = "48" if background else "38"
        return f"{prefix};5;{color}"
    code = _ANSI_COLORS.get(color)
    if code is None:
        return None
    if background:
        code += 10
    return str(code)


def style(
    text: str,
    *,
    fg: str | int | tuple[int, int, int] | None = None,
    bg: str | int | tuple[int, int, int] | None = None,
    bold: bool | None = None,
    underline: bool | None = None,
    italic: bool | None = None,
) -> str:
    """Minimal replacement for click.style, so this module need not import click.

    Emits SGR codes in the same order as click 8.x: fg, bg, bold, underline,
    italic, followed by a reset.
    """
    codes: list[str] = []
    fg_code = _ansi_color(fg, background=False)
    if fg_code:
        codes.append(fg_code)
    bg_code = _ansi_color(bg, background=True)
    if bg_code:
        codes.append(bg_code)
    if bold:
        codes.append("1")
    if underline:
        codes.append("4")
    if italic:
        codes.append("3")
    prefix = "".join(f"\033[{code}m" for code in codes)
    return f"{prefix}{text}\033[0m"


def error(message: str | Exception, exit: bool = True) -> None:
    print(style(f"\n\nError: {message}", fg="red"))
    if exit:
        print("> ")
        sys.exit(1)


def find_dir_upwards(
    start_path: Path,
    target_dir: str,
    stop_at: str = "~",
    ftype: str = "dir",
) -> Path | None:
    """
    Walk up the directory tree from start_path looking for target_dir.

    If stop_at is reached, return None.  Generally this is used to prevent
    scanning the home dir.
    """
    current_path = start_path.resolve()

    while current_path != current_path.parent:
        if stop_at and current_path == Path(stop_at).expanduser():
            return None
        potential_target = current_path / target_dir
        if ftype == "dir" and potential_target.is_dir():
            return potential_target
        elif ftype == "file" and potential_target.is_file():
            return potential_target
        current_path = current_path.parent

    return None


def clamp(val: int | float, minimum: int = 0, maximum: int = 255) -> int | float:
    """Clamp a value between a minimum and maximum value"""
    if val < minimum:
        return minimum
    if val > maximum:
        return maximum
    return val


def hex_to_rgb(hex_string: str) -> tuple[int, int, int]:
    """Convert a hex string to an RGB tuple

    Return a tuple of red, green and blue components for the color
    given as #rrggbb.
    """
    if hex_string.startswith("#"):
        hex_string = hex_string[1:]

    if len(hex_string) != 6:
        raise IndexError(
            "hex string must have 6 characters starting with an optional # symbol"
        )

    rgb: list[int] = []
    for i in range(0, 6, 2):
        hex_part = hex_string[i : i + 2]
        hex_int = int(hex_part, 16)
        rgb.append(hex_int)

    return (rgb[0], rgb[1], rgb[2])


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    """Convert a RGB tuple to a hex string"""
    r, g, b = rgb
    return f"#{r:02x}{g:02x}{b:02x}"


def normalize_hex_color(color: str) -> str:
    """Expand a 3-digit hex color (``#abc``) to 6 digits (``#aabbcc``).

    ``prompt project add`` accepts 3-digit hex colors, but the prompt and tab
    helpers expect 6 digits. Named colors are returned unchanged.
    """
    if color.startswith("#") and len(color) == 4:
        return "#" + "".join(char * 2 for char in color[1:])
    return color


def colorscale(hexstr: str, scalefactor: float) -> str:
    """
    Scales a hex string by ``scalefactor``. Returns scaled hex string.

    To darken the color, use a float value between 0 and 1.
    To brighten the color, use a float value greater than 1.

    >>> colorscale("#DF3C3C", .5)
    #6F1E1E
    >>> colorscale("#52D24F", 1.6)
    #83FF7E
    >>> colorscale("#4F75D2", 1)
    #4F75D2
    """

    hexstr = hexstr.strip("#")

    if scalefactor < 0 or len(hexstr) != 6:
        return hexstr

    r, g, b = int(hexstr[:2], 16), int(hexstr[2:4], 16), int(hexstr[4:], 16)

    r = int(clamp(r * scalefactor))
    g = int(clamp(g * scalefactor))
    b = int(clamp(b * scalefactor))

    return "#%02x%02x%02x" % (r, g, b)


def adjust_hue(rgb: Tuple[int, int, int], hue_shift: float) -> Tuple[int, int, int]:
    """Adjusts only the hue of an RGB color.

    :param rgb: The original RGB tuple (0-255).
    :param hue_shift: Amount to shift hue (0.0-1.0, where 1.0 is a full rotation).
    :return: New RGB tuple with adjusted hue.
    """
    # Normalize RGB to 0-1
    r, g, b = [x / 255.0 for x in rgb]
    # hue_shift = hue_shift * 2
    # print(rgb, r, g, b, hue_shift)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    h = (h + hue_shift) % 1.0
    r2, g2, b2 = colorsys.hsv_to_rgb(h, s, v)
    return (int(r2 * 255), int(g2 * 255), int(b2 * 255))


def hash_to_float(s: str) -> float:
    """Convert a hashed string to a floating-point number between 0 and 1.

    Computes a floating-point number from a given string by generating an MD5 hash
    and converting it to a float in the range 0 -> 1.

    Parameters:
    s (str): The input string to hash and convert.

    Returns:
    float: The resulting floating-point number in the range 0..1.
    """
    h = hashlib.md5(s.encode()).hexdigest()
    i = int(h, 16)
    return i / float(2**128 - 1)


def urlize(text: str, url: str) -> str:
    r"""Create a clickable link for the terminal

    Info for gnome-terminal clickable links:
    https://unix.stackexchange.com/a/437585
    https://gist.github.com/egmontkob/eb114294efbcd5adb1944c9f3cb5feda

    Adding the hostname to the url works but doesn't appear to matter.
    '\e]8;;file://{}{}\a{}\\e]8;;\a'.format(socket.gethostname(), url, text)
    """
    # return r'\e]8;;file://{}\a{}\e]8;;\a'.format(url, text)
    return "\x1b]8;;{}\a{}\x1b]8;;\a".format(url, text)


def snip(string: str, length: int, sep: str, position: float = 0.5) -> tuple[str, str]:
    """Split a string at the position of a separator and return the two parts.

    :param string: The string to split.
    :param length: The length of the string to return.
    :param sep: The separator to use between the two parts of the string.
    :param position: The position of the separator.
    """
    if len(string) <= length:
        return (string, "")

    sep_length = len(sep)
    sep_position = int(length * position)
    sep_position = (
        sep_position - sep_length
        if sep_position + sep_length > length
        else sep_position
    )
    start = string[:sep_position]
    end = string[sep_position + sep_length - length :]
    # snipped = start + sep + end
    return start, end


class Chunks:
    HOME: str = os.environ.get("HOME", "")
    IS_SSH: str = os.environ.get("SSH_CLIENT", "")
    HOSTNAME: str = socket.gethostname()

    def __init__(self, columns: str | None = None) -> None:
        ssh_location = "Remote" if self.IS_SSH else "Local"
        self.theme = self._get_theme(ssh_location)
        self.segment_lengths: list[int] = []
        # Accept columns parameter for testing, fall back to COLUMNS env var, then detect
        if columns:
            self.columns = columns
        else:
            self.columns = os.environ.get("COLUMNS") or ""
            if not self.columns:
                # Try stdin first: in an interactive shell it is the terminal,
                # and command substitution (`PS1="$(prompt ps1)"`) only
                # redirects stdout, so this avoids spawning `stty`.
                for stream in (sys.stdin, sys.stdout, sys.stderr):
                    try:
                        self.columns = str(
                            os.get_terminal_size(stream.fileno()).columns
                        )
                        break
                    except OSError:
                        continue
                else:
                    # None of the stdio streams is a terminal; fall back to
                    # stty, which reads /dev/tty directly.
                    try:
                        output = subprocess.run(
                            ["stty", "size"],
                            capture_output=True,
                            text=True,
                            check=False,
                        ).stdout
                        _, self.columns = output.split()
                    except (OSError, ValueError):
                        self.columns = "80"
        try:
            self.snip_char = self.theme["snip_char"]["char"]
        except KeyError:
            self.snip_char = Ellipses.large_square
        try:
            self.filler_char = self.theme["filler_char"]["char"]
        except KeyError:
            self.filler_char = Ellipses.hr

        self._dir_markers = self._scan_parent_dirs()
        self._git_proc: subprocess.Popen[str] | None = None

    def _scan_parent_dirs(self) -> dict[str, Path | None]:
        """Walk up the directory tree once, collecting .git, .bare, and .ddev markers."""
        results: dict[str, Path | None] = {".git": None, ".bare": None, ".ddev": None}
        targets_remaining = set(results.keys())
        current = Path.cwd().resolve()
        home = Path(self.HOME).resolve() if self.HOME else None

        while current != current.parent and targets_remaining:
            if home and current == home:
                break
            for target in list(targets_remaining):
                candidate = current / target
                if target == ".git":
                    # .git can be a dir (normal repo) or file (worktree)
                    if candidate.is_dir() or candidate.is_file():
                        results[target] = candidate
                        targets_remaining.discard(target)
                else:
                    if candidate.exists():
                        results[target] = candidate
                        targets_remaining.discard(target)
            current = current.parent

        return results

    def launch_git_status(self) -> None:
        """Pre-launch git status as a non-blocking subprocess.

        Call this early so git runs in the background while other chunks are built.
        """
        if self._dir_markers.get(".git") is not None:
            try:
                self._git_proc = subprocess.Popen(
                    [
                        "git",
                        "status",
                        "--porcelain=v1",
                        "--branch",
                        "--untracked-files=no",
                    ],
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
            except FileNotFoundError:
                self._git_proc = None

    def _get_theme(self, theme_name: str) -> dict[Any, Any]:
        theme = {}
        try:
            theme = themes[theme_name]
        except KeyError:
            error(f'Theme "{theme_name}" not found.')
        return theme

    def _add_length(self, chars: str) -> None:
        length = len(chars)
        self.segment_lengths.append(length)

    def _get_length(self, extra: str = "") -> int:
        """Get the leftover space on the terminal.

        get the number of elements in self.NON_PATH_LENGTH and the sum of the
        elements to account for a single space between elements.
        """
        # rows, columns = os.popen("stty size", "r").read().split()
        non_path_length = len(self.segment_lengths) + sum(self.segment_lengths)
        max_len = (int(self.columns)) - non_path_length - len(extra)
        return max_len

    def apply_chunk_theme(
        self,
        segment: Segment,
        chunks: tuple[str, ...],
        no_brackets: bool = False,
        split_char: str = "",
        extra: tuple[str, dict[str, Any]] | None = None,
    ) -> str:
        """Apply theming to a given segment and its chunks.

        This method styles the provided chunks based on the theme settings for the
        specified segment. It handles special cases for the SINK and PATH segment and
        applies additional styling if extra parameters are provided.

        Chunks always have a length of one except for the PATH segment which can
        be split in two and if so, a split_char is used to separate the two parts.

        Args:
            segment (Segment): The segment to be themed.
            chunks (tuple[str, ...]): The chunks of text to be styled.  The only reason
                this is a tuple is that the PATH segment might be split in two to handle
                the split path if it is too long to fit in the terminal.
            no_brackets (bool, optional): If True, brackets around the chunks will be
                omitted. Defaults to False.
            split_char (str, optional): A character to split the chunks. Defaults to "".
            extra (tuple[str, dict[str, Any]] | None, optional): Additional characters and
                their styling to be appended to the chunks. Defaults to None.

        Returns:
            str: The styled chunk as a string.
        """
        try:
            theme = self.theme[segment]
        except KeyError:
            theme = {}

        # If dollar is styled, it causes errors when text is
        # pasted or the user scrolls back through history.
        if segment == Segment.DOLLAR:
            return chunks[0]

        hide_brackets = True

        # colorize the sink chunk using the colors defined in .prompt-projects.
        if segment == Segment.SINK:
            project_name, project_bg, project_fg = self.get_project_info()

            if not project_name:
                return ""  # not a project

            # get the length of the string before any styles are applied
            # self._add_length(template.format(project_name))
            self._add_length(f"[{project_name}]")

            fg: str | tuple[int, int, int] = project_fg
            bg: str | tuple[int, int, int] = project_bg
            if project_fg.startswith("#"):
                fg = hex_to_rgb(project_fg)
            if project_bg.startswith("#"):
                bg = hex_to_rgb(project_bg)

            rendered_chunks = self._style_chunk(
                project_name,
                fg=fg,
                bg=bg,
                bold=theme.get("bold"),
                italic=theme.get("italic"),
                ul=theme.get("underline"),
                no_brackets=no_brackets,
                hide_brackets=hide_brackets,
            )
        # colorize all the non sink chunks using the theme colors.
        else:
            bg = theme.get("bg")
            template = "[{}]"
            if no_brackets or not bg:
                no_brackets = True
                template = "{}"
            # get the length of the string before any styles are applied
            self._add_length(template.format("".join(chunks)))
            parts = []
            # for the path chunk since it might be split in two
            for chunk in chunks:
                rendered_chunk = self._style_chunk(
                    chunk,
                    fg=theme.get("fg"),
                    bg=bg,
                    bold=theme.get("bold"),
                    italic=theme.get("italic"),
                    ul=theme.get("underline"),
                    no_brackets=no_brackets,
                    hide_brackets=hide_brackets,
                )
                if rendered_chunk:
                    parts.append(rendered_chunk)
            snip_theme = self.theme.get("snip_char", {})
            if split_char:
                fancy_char = self._style_chunk(
                    split_char,
                    fg=snip_theme.get("fg"),
                    bg=snip_theme.get(bg, ""),
                    no_brackets=True,
                )
                rendered_chunks = "".join([parts[0], fancy_char, parts[1]])
            else:
                rendered_chunks = "".join(parts)

            # An extra can be something appended to a chunk like a colored dot to indicate git status
            if extra:
                extra_chars = extra[0]
                # minus one char to account for no space between the chunk and the extra
                self._add_length(extra_chars[1:])
                extra_chunk = self._style_chunk(
                    extra_chars,
                    fg=extra[1].get("fg"),
                    bg=extra[1].get("bg"),
                    bold=extra[1].get("bold"),
                    italic=extra[1].get("italic"),
                    ul=extra[1].get("underline"),
                    no_brackets=no_brackets,
                    hide_brackets=hide_brackets,
                )
                rendered_chunks = "".join([rendered_chunks, extra_chunk])

        return rendered_chunks

    def _style_chunk(
        self,
        chunk: str,
        fg: str | tuple[int, int, int] | None,
        bg: str | tuple[int, int, int] | None,
        bold: bool | None = None,
        italic: bool | None = None,
        ul: bool | None = None,
        hide_brackets: bool = True,
        no_brackets: bool = False,
    ) -> str:
        fg = fg if fg != "" else None
        bg = bg if bg != "" else None
        bold = True if bold else None
        italic = True if italic else None
        ul = True if ul else None
        bracket_fg = fg
        if hide_brackets:
            bracket_fg = bg
        bracket_start = style(
            "[", fg=bracket_fg, bg=bg, bold=bold, underline=ul, italic=italic
        )
        bracket_end = style(
            "]", fg=bracket_fg, bg=bg, bold=bold, underline=ul, italic=italic
        )
        formated_chunk = style(
            chunk, fg=fg, bg=bg, bold=bold, underline=ul, italic=italic
        )

        if no_brackets:
            complete = formated_chunk
        else:
            complete = "".join([bracket_start, formated_chunk, bracket_end])

        return complete

    # @staticmethod
    def get_project_info(self) -> tuple[str, str, str]:
        """Get the project name and color from ~/.prompt-projects"""
        # TODO: optimize this method
        project_conf = Path("~/.prompt-projects").expanduser()
        cur = Path(os.path.curdir).absolute()
        project_name = ""  # cur.name
        project_bg = "blue"
        project_fg = "white"
        project_depth = -1
        try:
            with open(project_conf) as conf:
                reader = csv.reader(conf, delimiter="\t", quotechar='"')
                for row in reader:
                    if len(row) < 3:
                        continue
                    name, path, color = row[0], row[1], row[2]
                    if not name or not path or name.startswith("#"):
                        continue
                    try:
                        matches = cur.is_relative_to(path)
                    except (OSError, ValueError):
                        continue
                    if not matches:
                        continue
                    # Prefer the most specific project when entries overlap.
                    depth = len(Path(path).parts)
                    if depth > project_depth:
                        project_name = name
                        project_bg = normalize_hex_color(color or "blue")
                        project_fg = colorscale(project_bg, 3)
                        project_depth = depth
        except FileNotFoundError:
            # Missing config is normal on machines with no registered
            # projects. Stay silent: prompt output is captured into PS1.
            pass

        flox_env_name = os.getenv("FLOX_ENV_DESCRIPTION", "")
        if not flox_env_name or flox_env_name == "default":
            flox_env_name = ""
        else:
            flox_env_name = (
                Ellipses.xlarge_dot  # Ellipses.green_dot
            )  # Ellipses.large_dot # f'[{flox_env_name}]'

        if os.environ.get("KITTY_PID"):
            set_kitty_tabs(
                project_name,
                project_bg,
                project_fg,
                cur,
                flox_env_name,
                self._dir_markers,
            )
        elif os.environ.get("ITERM_SESSION_ID"):
            set_iterm2_tabs(
                project_name,
                project_bg,
                project_fg,
                cur,
                flox_env_name,
                self._dir_markers,
            )

        return (project_name, project_bg, project_fg)

    def get_chunk(self, segment: Segment) -> Any:
        method_name = f"_chunk_{segment.name.lower()}"
        method = getattr(self, method_name, None)
        if method is None:
            error(f"Invalid Chunk: {segment}")
            return None  # to satisfy mypy
        return method()

    def _chunk_invisible(self) -> str:
        # elif os.environ.get("ITERM_SESSION_ID"):
        #     set_item2_tabs(project_name, project_bg, project_fg)
        return "xxx"

    def _chunk_path(self) -> str:
        """Return the current path truncated to fit the leftover terminal width"""
        # find -type d | awk '{ print length, $0 }' | sort -n -s | cut -d" " -f2- | tail -n 10
        path = os.path.abspath(os.path.curdir)
        link_path = "file://{}".format(path)
        path = path.replace(self.HOME, "~")
        path = path.replace(" ", r"\ ")

        # ellipses = self.theme.get("snip_char", Ellipses.large_square)
        max_len = self._get_length(self.snip_char)

        if max_len > len(path):
            if len(path) != 1:
                pretty_path = urlize(
                    self.apply_chunk_theme(Segment.PATH, (path,)), link_path
                )
            else:
                self._add_length(path)
                pretty_path = path  # don't urlize a single character path, ie: ~ or / (it looks bad)
        else:
            parts = snip(path, max_len, sep=self.snip_char, position=0.25)
            # Record the actual snipped width, not the full path width
            self._add_length(parts[0] + self.snip_char + parts[1])

            pretty_path = urlize(
                self.apply_chunk_theme(Segment.PATH, parts, split_char=self.snip_char),
                link_path,
            )
            # pretty_path = urlize(self._theme(Segment.PATH, snip_path), link_path)

        return pretty_path

    def _chunk_user(self) -> str:
        # This screws up the character count in _chunk_path when calculating
        # the length of path since it is expanded after the $PS1 is echoed.
        # >>> return r'\u@\H'
        # Use this instead:
        cur_user = os.environ.get("USER") or getpass.getuser()
        return self.apply_chunk_theme(
            Segment.USER, ("{}@{}".format(cur_user, self.HOSTNAME),)
        )

    def _chunk_sink(self) -> str:
        return self.apply_chunk_theme(Segment.SINK, ("",), no_brackets=False)

    def _chunk_time(self) -> str:
        now = datetime.datetime.now()
        formated = now.strftime("%H:%M")
        return self.apply_chunk_theme(Segment.TIME, (formated,))

    def _chunk_tty(self) -> str:
        try:
            tty = os.ttyname(sys.stdin.fileno())
        except OSError:
            tty = ""
        if tty:
            tty = tty.replace("/dev/", "")
        return self.apply_chunk_theme(Segment.TTY, (tty,)) if tty else ""

    def _chunk_branch(self) -> str:
        if self._dir_markers.get(".git") is None:
            return ""

        # Use pre-launched git process if available, otherwise run synchronously
        if self._git_proc is not None:
            stdout, _ = self._git_proc.communicate()
            self._git_proc = None
            if not stdout:
                return ""
            if stdout == "## No commits yet on main\n":
                return ""
        else:
            try:
                git_status = subprocess.run(
                    [
                        "git",
                        "status",
                        "--porcelain=v1",
                        "--branch",
                        "--untracked-files=no",
                    ],
                    universal_newlines=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
            except FileNotFoundError:
                return ""
            if not git_status:
                return ""
            if not git_status.stdout:
                return ""
            if git_status.stdout == "## No commits yet on main\n":
                return ""
            stdout = git_status.stdout
        lines = stdout.splitlines()
        # parse lines[0]: '## main...origin/main'
        branch = lines[0][3:].split("...")[0]

        clean = len(lines[1:]) == 0
        color = "green" if clean else "red"
        extra = (Ellipses.large_dot, {"fg": color})
        branch = self.apply_chunk_theme(Segment.BRANCH, (branch,), extra=extra)

        return branch

    def _chunk_virtual(self) -> str:
        """Requires sudo to work"""
        # TODO: find a better way to detect virtualization
        return ""
        # virt = ""
        # try:
        #     out = subprocess.run(
        #         ["sudo", "virt-what"], universal_newlines=True, stdout=subprocess.PIPE
        #     )
        #     virt = " ".join(out.stdout.split())
        # except FileNotFoundError:
        #     pass
        # if virt == "virtualbox":
        #     virt = "vbox"
        # return self._theme(Segment.VIRTUAL, virt)

    def _chunk_orb(self) -> str:
        if is_orb():
            return self.apply_chunk_theme(Segment.ORB, (Ellipses.large_dot,))
        return ""

    def _chunk_venv(self) -> str:
        venv = os.getenv("VIRTUAL_ENV", "")
        poetry = os.getenv("POETRY_ACTIVE", "")
        chunk = ""
        if venv and not poetry:
            venv = os.path.basename(venv)
            venv = self.apply_chunk_theme(Segment.VENV, (venv,))
            chunk = venv
        return chunk

    def _chunk_poetry(self) -> str:
        poetry = os.getenv("POETRY_ACTIVE", "")
        if poetry:
            poetry = self.apply_chunk_theme(Segment.POETRY, ("Poetry",))
        return poetry

    def _chunk_nix(self) -> str:
        nix = os.getenv("NIX_STORE", "")
        if nix:
            nix = self.apply_chunk_theme(Segment.NIX, ("Nix",))
        return nix

    def _chunk_flox(self) -> str:
        flox_env_name = os.getenv("FLOX_ENV_DESCRIPTION", "")

        if flox_env_name != "default":
            is_active_env = True

        if flox_env_name == "default":
            flox_name = "fx"
            flox = self.apply_chunk_theme(Segment.FLOX_DEFAULT, (flox_name,))
            return flox

        try:
            output = subprocess.run(
                ["flox", "envs", "--json"],
                universal_newlines=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            json.loads(output.stdout)
        except json.JSONDecodeError as e:
            error(e, exit=False)
            return f"Error: {e}"

        if is_active_env:
            ...
        else:
            ...
        return ""

    def _chunk_flox_default(self) -> str:
        flox_name = os.getenv("FLOX_ENV_DESCRIPTION", "")
        flox = ""
        if flox_name and flox_name == "default":
            flox_name = "fx"
            flox = self.apply_chunk_theme(Segment.FLOX_DEFAULT, (flox_name,))
        return flox

    def _chunk_flox_local(self) -> str:
        """
        local env inactive = flox_config = find .flox upward && flox_config name != "default"
        outside dev env    = FLOX_ENV_DESCRIPTION

        if: is_inactive_env:
          ...
        elif: is_default_env:
          ...
        else:
          no flox

        """
        flox_name = os.getenv("FLOX_ENV_DESCRIPTION", "")
        flox = ""
        if flox_name:
            if flox_name != "default":
                flox_name = "fx:" + flox_name
                flox = self.apply_chunk_theme(Segment.FLOX_LOCAL, (flox_name,))
        return flox

    def _chunk_ssh(self) -> str:
        ssh_envoment = os.getenv("SSH_CLIENT", "")
        if ssh_envoment:
            ssh_envoment = self.apply_chunk_theme(Segment.SSH, ("ssh",))
        return ssh_envoment

    def _chunk_pipenv(self) -> str:
        pipenv = os.getenv("PIPENV_ACTIVE", "")
        if pipenv:
            pipenv = self.apply_chunk_theme(Segment.PIPENV, (pipenv,))
        return pipenv

    def _chunk_ddev(self) -> str:
        ddev = ""
        if self._dir_markers.get(".ddev"):
            output = subprocess.run(
                ["ddev", "describe", "--json-output"],
                universal_newlines=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            try:
                info = json.loads(output.stdout)["raw"]
            except json.JSONDecodeError as e:
                error(e, exit=False)
                return "Error"
            color = "green" if info["status"] == "running" else "red"
            extra = (Ellipses.large_dot, {"fg": color})
            ddev = self.apply_chunk_theme(Segment.DDEV, ("DDev",), extra=extra)
        return ddev

    def _chunk_filler(self) -> str:
        # char = self.theme.get("filler_char", Ellipses.hr)  # Can be any number if chars
        count = (self._get_length() // len(self.filler_char)) - 1
        segment = self.filler_char * count
        if not segment:
            return ""
        return self.apply_chunk_theme(Segment.FILLER, (segment,))

    def _chunk_dollar(self) -> str:
        dollar_sign = "\n❖ "
        return self.apply_chunk_theme(Segment.DOLLAR, (dollar_sign,), no_brackets=True)


def adjust_rgb(
    rgb: tuple[int, int, int], dir: Path, adjustment_amount: float = 0.15
) -> tuple[int, int, int]:
    """Adjusts the RGB color based on a hash of the directory path.

    The adjustment is deterministic for each directory.

    :param rgb: The original RGB tuple.
    :param dir: The directory path used as a seed.
    :param adjustment_amount: The max adjustment factor (0 to 1).
    :return: The adjusted RGB tuple.
    """
    # using the dir as a seed, convert to a float
    distance = hash_to_float(str(dir))
    seed = int(str(distance).replace("0.", ""))
    rnd = random.Random(seed)
    amount = rnd.random()
    # print(seed, "-", amount, "-", amount)
    # squeeze the amount by the adjustment_amount since amount is between 0 - 1
    squeezed = amount * (1 - adjustment_amount)
    adjusted = adjust_hue(rgb, squeezed)
    return adjusted


def set_iterm2_tabs(
    project_name: str,
    project_bg: str,
    project_fg: str,
    current: Path,
    flox_env: str,
    dir_markers: dict[str, Path | None] | None = None,
) -> None:
    r"""Set the tab title.

    Make sure that:
    1. profiles > general > title, has everything unchecked.
    2. profiles > general > window > custom tab title, is unset.

    https://iterm2.com/documentation-escape-codes.html

    Test:
    echo -ne "\e]1;this is the title\a"

    git worktree
    ------------
    In a worktree subdir (because the root has a `.bare` dir and the subtree
    has a `.git` file (not dir)) adjust the project_bg using the worktree
    branch root dir as a seed so all tabs in that tree have the same color.

    adjust_rgb
    adjust_hue
    hash_to_float
    """
    if dir_markers:
        git_marker = dir_markers.get(".git")
        worktree_branch_root = (
            git_marker if git_marker and git_marker.is_file() else None
        )
        bare_marker = dir_markers.get(".bare")
        is_worktree_root = bare_marker is not None
    else:
        worktree_branch_root = find_dir_upwards(current, ".git", ftype="file")
        worktree_root = (Path() / ".bare").absolute()
        is_worktree_root = worktree_root.exists()

    rgb_template = "\033]6;1;bg;{color};brightness;{value}\a"

    is_regular_dir = not project_name
    is_worktree_subdir = worktree_branch_root and not is_worktree_root
    is_regular_project = project_name and not is_worktree_subdir

    if is_regular_dir:
        template = r"\e]1;{}\n{}\a"  # a second row is necessary since the previous second row is not cleared automatically
        project_name = os.path.basename(os.getcwd())
        project_name = project_name + flox_env
        sys.stdout.write(template.format(project_name, ""))
        sys.stdout.write("\033]6;1;bg;*;default\a")  # reset tab to default

    elif is_worktree_subdir:
        assert worktree_branch_root is not None
        template = r"\e]1;{}\n{}\a"  # add a second row for the dir basename
        project_name = project_name + flox_env
        sys.stdout.write(
            template.format(project_name, worktree_branch_root.parent.name)
        )
        rgb = hex_to_rgb(project_bg)
        # Trying to keep the tabs similar color to the project color in a worktree
        # context is not really useful.  So, for now use 0 for squeeze amount and
        # later, remove this functionality completely.  The colors should just be
        # 100% random.
        squeeze_amount = 0  # 1: no difference, 0: most different
        rgb = adjust_rgb(rgb, worktree_branch_root.absolute(), squeeze_amount)
        for color, value in zip(("red", "green", "blue"), rgb):
            sys.stdout.write(rgb_template.format(color=color, value=value))

    elif is_regular_project:
        # print(hex_to_rgb(project_bg))
        template = r"\e]1;{}\n{}\a"  # a second row is necessary since the previous second row is not cleared automatically
        project_name = project_name + flox_env
        sys.stdout.write(template.format(project_name, ""))
        rgb = hex_to_rgb(project_bg)
        for color, value in zip(("red", "green", "blue"), rgb):
            sys.stdout.write(rgb_template.format(color=color, value=value))

    else:
        print("This should never happen.")


def _tab_cache_path() -> Path | None:
    """Return the per-window file recording the last applied tab state."""
    window_id = os.environ.get("KITTY_WINDOW_ID")
    if not window_id:
        return None

    runtime_dir = os.environ.get("XDG_RUNTIME_DIR")
    if runtime_dir:
        base = Path(runtime_dir)
    else:
        base = Path("~/.cache/prompt").expanduser()
        try:
            base.mkdir(parents=True, exist_ok=True)
        except OSError:
            return None

    kitty_pid = os.environ.get("KITTY_PID", "")
    return base / f"tab-{os.getuid()}-{kitty_pid}-{window_id}"


def _tab_state_key(title: str, colors: dict[str, str]) -> str:
    """Hash of the tab state, used to detect no-op updates."""
    state = "\x1f".join(
        [title, *(f"{key}={value}" for key, value in sorted(colors.items()))]
    )
    return hashlib.md5(state.encode()).hexdigest()


def set_kitty_tabs(
    project_name: str,
    project_bg: str,
    project_fg: str,
    current: Path,
    flox_env: str,
    dir_markers: dict[str, Path | None] | None = None,
) -> None:
    """Set the kitty terminal tab colors and title"""
    is_worktree_subdir = False
    is_regular_project = False
    worktree_branch_root: Path | None = None
    if dir_markers:
        bare = dir_markers.get(".bare")
        git = dir_markers.get(".git")

        worktree_root = bare.parent if bare else None
        git_root = git.parent if git else None
        if bare and git and (worktree_root != git_root):
            is_worktree_subdir = True
            worktree_branch_root = git_root
        elif git:
            is_regular_project = True

    if is_worktree_subdir:
        assert worktree_branch_root is not None
        git_dir = worktree_branch_root.name
        git_dir = re.sub(r"\d*--", "", git_dir)  # remove leading Monday id
        # tab_title = f"{project_name} [{git_dir}]{flox_env}"
        tab_title = f"{git_dir}{flox_env}"

        bg_rgb = hex_to_rgb(project_fg)
        squeeze_amount = 0
        bg_base_color: str = rgb_to_hex(
            adjust_rgb(bg_rgb, worktree_branch_root.absolute(), squeeze_amount)
        )

        fg_rgb = hex_to_rgb(project_bg)
        fg_base_color: str = rgb_to_hex(
            adjust_rgb(fg_rgb, worktree_branch_root.absolute(), squeeze_amount)
        )
        colors = {
            "active_fg": colorscale(bg_base_color, 1.2),
            "active_bg": colorscale(fg_base_color, 1.7),
            "inactive_fg": colorscale(bg_base_color, 0.5),
            "inactive_bg": colorscale(fg_base_color, 0.7),
        }

    elif is_regular_project:
        tab_title = project_name + flox_env
        colors = {
            "active_fg": colorscale(project_fg, 1.2),
            "active_bg": colorscale(project_bg, 1.7),
            "inactive_fg": colorscale(project_fg, 0.5),
            "inactive_bg": colorscale(project_bg, 0.7),
        }
    else:  # is_regular_dir:
        base_color = "#ffffff"
        tab_title = "/".join(Path().absolute().parts[-2:]) + flox_env
        colors = {
            "active_fg": base_color,
            "active_bg": colorscale(base_color, 0.5),
            "inactive_fg": colorscale(base_color, 0.4),
            "inactive_bg": colorscale(base_color, 0.15),
        }
    all_colors = [f"{k}={v}" for k, v in colors.items()]

    # Spawning kitten costs ~15ms per call. Persist the state applied to this
    # window so prompts in the same project do not pay that cost again.
    cache_path = _tab_cache_path()
    cache_key = _tab_state_key(tab_title, colors)
    if cache_path is not None:
        try:
            if cache_path.read_text().strip() == cache_key:
                return
        except OSError:
            pass

    commands = [
        ["kitten", "@", "set-tab-title", tab_title],
        ["kitten", "@", "set-tab-color", *all_colors],
    ]
    updated = True
    for command in commands:
        try:
            subprocess.run(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=0.5,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            # A missing kitten, stale socket, or disabled remote control must
            # never hang or break the prompt.
            updated = False

    if updated and cache_path is not None:
        try:
            cache_path.write_text(cache_key)
        except OSError:
            pass


def ps1_prompt() -> str:
    c = Chunks(columns=os.environ.get("COLUMNS"))
    # Pre-launch git status so it runs while other segments are built
    c.launch_git_status()
    right_segments = left_segments = last_segments = []
    try:
        left_segments = [
            # Segment.ORB,
            # Segment.POETRY,
            # Segment.PIPENV,
            Segment.SINK,
            Segment.FLOX_DEFAULT,
            Segment.FLOX_LOCAL,
            # Segment.DDEV,  # This is slow
            Segment.BRANCH,
            Segment.USER,
            # Segment.VENV,
            Segment.NIX,
            Segment.SSH,
            Segment.PATH,
            Segment.FILLER,
        ]
        right_segments = [
            Segment.TIME,
            Segment.TTY,
        ]
        last_segments = [
            Segment.DOLLAR,
        ]
    except AttributeError as e:
        error(e, exit=True)

    # the right segments need to be build first so their sizes are
    # added to the Chunks.segment_lengths list before the filler
    # segment calculates the leftover space.
    right = " ".join(filter(None, [c.get_chunk(i) for i in right_segments if i]))
    left = " ".join(filter(None, [c.get_chunk(i) for i in left_segments if i]))
    last = " ".join(filter(None, [c.get_chunk(i) for i in last_segments if i]))
    line = f"{left} {right}{last}"
    return line
