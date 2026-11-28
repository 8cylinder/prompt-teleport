#!/usr/bin/env python3
"""Report where `prompt ps1` spends its time.

Run from the repo root with the project environment:

    uv run python tools/prompt_timing_report.py
    uv run python tools/prompt_timing_report.py | cat
    uv run python tools/prompt_timing_report.py --iterations 10
    uv run python tools/prompt_timing_report.py --keep-stdout
    uv run python tools/prompt_timing_report.py --no-startup

By default the in-process runs redirect fd 1 to /dev/null, matching the
`PS1="$(prompt ps1)"` case where stdout is not a tty. Use --keep-stdout to
measure with the terminal attached.

The report also compares the dev venv against the installed uv tool and breaks
down interpreter startup and import cost.
"""

from __future__ import annotations

import argparse
import importlib
import os
import shutil
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from typing import Any, cast

# prompt/__init__.py exports a click group named "prompt", which shadows the
# prompt.prompt module attribute. Resolve the module explicitly.
prompt_mod = importlib.import_module("prompt.prompt")
Chunks = prompt_mod.Chunks
ps1_prompt = prompt_mod.ps1_prompt

RECORDING = False
segment_times: dict[str, list[float]] = defaultdict(list)
nested_times: dict[str, list[float]] = defaultdict(list)
segment_order: list[str] = []
total_times: list[float] = []

original_init = Chunks.__init__
original_scan = Chunks._scan_parent_dirs
original_launch = Chunks.launch_git_status
original_get_chunk = Chunks.get_chunk
original_project_info = Chunks.get_project_info
original_kitty = prompt_mod.set_kitty_tabs
original_iterm = prompt_mod.set_iterm2_tabs
original_run = prompt_mod.subprocess.run
original_call = prompt_mod.subprocess.call


def record(bucket: dict[str, list[float]], name: str, start: float) -> None:
    if RECORDING:
        bucket[name].append(time.perf_counter() - start)


def timed_init(self, *args, **kwargs):
    start = time.perf_counter()
    original_init(self, *args, **kwargs)
    record(nested_times, "Chunks.__init__", start)


def timed_scan(self):
    start = time.perf_counter()
    result = original_scan(self)
    record(nested_times, "_scan_parent_dirs", start)
    return result


def timed_launch(self):
    start = time.perf_counter()
    original_launch(self)
    record(nested_times, "launch_git_status", start)


def timed_get_chunk(self, segment):
    start = time.perf_counter()
    try:
        return original_get_chunk(self, segment)
    finally:
        if RECORDING:
            segment_times[segment.name].append(time.perf_counter() - start)
            if segment.name not in segment_order:
                segment_order.append(segment.name)


def timed_project_info(self):
    start = time.perf_counter()
    result = original_project_info(self)
    record(nested_times, "get_project_info", start)
    return result


def timed_kitty(*args, **kwargs):
    start = time.perf_counter()
    result = original_kitty(*args, **kwargs)
    record(nested_times, "set_kitty_tabs", start)
    return result


def timed_iterm(*args, **kwargs):
    start = time.perf_counter()
    result = original_iterm(*args, **kwargs)
    record(nested_times, "set_iterm2_tabs", start)
    return result


def timed_run(command, *args, **kwargs):
    start = time.perf_counter()
    try:
        return original_run(command, *args, **kwargs)
    finally:
        if RECORDING:
            if isinstance(command, (list, tuple)) and command:
                label = str(command[0])
            else:
                label = str(command)
            nested_times[f"run:{label}"].append(time.perf_counter() - start)


def timed_call(command, *args, **kwargs):
    start = time.perf_counter()
    try:
        return original_call(command, *args, **kwargs)
    finally:
        if RECORDING:
            label = "call"
            if isinstance(command, (list, tuple)) and command:
                label = str(command[0])
                if len(command) > 2:
                    label += ":" + str(command[2])
            nested_times[label].append(time.perf_counter() - start)


def install_wrappers() -> None:
    Chunks.__init__ = timed_init
    Chunks._scan_parent_dirs = timed_scan
    Chunks.launch_git_status = timed_launch
    Chunks.get_chunk = timed_get_chunk
    Chunks.get_project_info = timed_project_info
    prompt_mod.set_kitty_tabs = cast(Any, timed_kitty)
    prompt_mod.set_iterm2_tabs = cast(Any, timed_iterm)
    prompt_mod.subprocess.run = cast(Any, timed_run)
    prompt_mod.subprocess.call = cast(Any, timed_call)


def restore_wrappers() -> None:
    Chunks.__init__ = original_init
    Chunks._scan_parent_dirs = original_scan
    Chunks.launch_git_status = original_launch
    Chunks.get_chunk = original_get_chunk
    Chunks.get_project_info = original_project_info
    prompt_mod.set_kitty_tabs = original_kitty
    prompt_mod.set_iterm2_tabs = original_iterm
    prompt_mod.subprocess.run = original_run
    prompt_mod.subprocess.call = original_call


@contextmanager
def stdout_to_devnull(enabled: bool = True):
    if not enabled:
        yield
        return
    sys.stdout.flush()
    saved = os.dup(1)
    try:
        with open(os.devnull, "w") as devnull:
            os.dup2(devnull.fileno(), 1)
            yield
    finally:
        os.dup2(saved, 1)
        os.close(saved)
        sys.stdout.flush()


def find_git_root(start: Path) -> Path | None:
    current = start.resolve()
    while True:
        marker = current / ".git"
        if marker.is_dir() or marker.is_file():
            return current
        if current == current.parent:
            return None
        current = current.parent


def uv_tool_dir() -> Path | None:
    """Return the uv tool directory, or None if it can't be determined."""
    uv = shutil.which("uv")
    if not uv:
        return None
    try:
        result = subprocess.run(
            [uv, "tool", "dir"],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    raw = (result.stdout or "").strip()
    if not raw:
        return None
    return Path(raw)


def find_tool_executables() -> tuple[Path | None, Path | None]:
    """Return (prompt executable, python) for the installed uv tool, if any."""
    candidates: list[Path] = []
    base = uv_tool_dir()
    if base:
        candidates.append(base / "prompt")
    candidates.append(Path.home() / ".local/share/uv/tools/prompt")

    for directory in candidates:
        prompt = directory / "bin/prompt"
        python = directory / "bin/python"
        if prompt.exists():
            return prompt, python
    return None, None


def summarize(values: list[float]) -> tuple[float, float, float, int]:
    if not values:
        return 0.0, 0.0, 0.0, 0
    return statistics.mean(values), min(values), max(values), len(values)


def fmt_ms(seconds: float) -> str:
    return f"{seconds * 1000:.3f}"


def time_command(cmd: list[str], iterations: int, warmup: int) -> list[float]:
    """Run a command repeatedly and return the per-run wall times."""
    for _ in range(warmup):
        subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        times.append(time.perf_counter() - start)
    return times


def dist_count(python: Path) -> int | None:
    """Number of installed distributions visible to the given interpreter."""
    try:
        result = subprocess.run(
            [
                str(python),
                "-c",
                "import importlib.metadata as m; print(len(list(m.distributions())))",
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    raw = (result.stdout or "").strip()
    if not raw.isdigit():
        return None
    return int(raw)


def importtime_top(python: Path, limit: int = 10) -> list[tuple[float, str]]:
    """Top imports (cumulative ms) when importing prompt.ui."""
    cmd = [str(python), "-X", "importtime", "-c", "import prompt.ui"]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return []

    rows: list[tuple[int, str]] = []
    for line in (result.stderr or "").splitlines():
        parts = line.split("|")
        if len(parts) < 3:
            continue
        cumulative = parts[1].strip()
        module = parts[2].strip()
        if cumulative.isdigit():
            rows.append((int(cumulative), module))

    rows.sort(reverse=True)
    seen: set[str] = set()
    deduped: list[tuple[int, str]] = []
    for cumulative, module in rows:
        if module in seen:
            continue
        seen.add(module)
        deduped.append((cumulative, module))
    return [(cumulative / 1000.0, module) for cumulative, module in deduped[:limit]]


STARTUP_SNIPPETS = [
    ("interpreter (python -c pass)", "pass"),
    ("import click", "import click"),
    (
        "importlib.metadata.version('prompt')",
        "import importlib.metadata; importlib.metadata.version('prompt')",
    ),
    ("import prompt.ui", "import prompt.ui"),
]


def measure_interpreter(python: Path, label: str, iterations: int, warmup: int) -> None:
    print()
    print(f"{label}: {python}")
    print(f"{'item':<40} {'mean ms':>10} {'min ms':>10} {'max ms':>10}")
    print("-" * 72)
    for name, code in STARTUP_SNIPPETS:
        times = time_command([str(python), "-c", code], iterations, warmup)
        mean, lo, hi, _ = summarize(times)
        print(f"{name:<40} {fmt_ms(mean):>10} {fmt_ms(lo):>10} {fmt_ms(hi):>10}")

    count = dist_count(python)
    print(f"{'distributions':<40} {count if count is not None else '?'}")

    top = importtime_top(python)
    if top:
        print()
        print("top imports (cumulative):")
        for cumulative_ms, module in top:
            print(f"  {cumulative_ms:>8.2f} ms  {module}")


def print_table(
    title: str,
    rows: list[tuple[str, list[float]]],
    total_mean: float,
    note: str | None = None,
) -> None:
    print()
    print(title)
    if note:
        print(note)
    print(
        f"{'item':<30} {'mean ms':>10} {'min ms':>10} "
        f"{'max ms':>10} {'%':>7} {'n':>4}"
    )
    print("-" * 78)
    for name, values in rows:
        mean, lo, hi, count = summarize(values)
        if count == 0:
            print(f"{name:<30} {'-':>10} {'-':>10} {'-':>10} {'-':>7} {0:>4}")
            continue
        pct = (mean / total_mean * 100.0) if total_mean else 0.0
        print(
            f"{name:<30} {fmt_ms(mean):>10} {fmt_ms(lo):>10} "
            f"{fmt_ms(hi):>10} {pct:>6.1f}% {count:>4}"
        )


def measure_in_process(iterations: int, warmup: int, keep_stdout: bool) -> None:
    global RECORDING
    install_wrappers()
    try:
        with stdout_to_devnull(not keep_stdout):
            for _ in range(warmup):
                RECORDING = False
                ps1_prompt()
            for _ in range(iterations):
                RECORDING = True
                start = time.perf_counter()
                try:
                    ps1_prompt()
                finally:
                    total_times.append(time.perf_counter() - start)
                    RECORDING = False
    finally:
        restore_wrappers()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Report where prompt ps1 spends its time."
    )
    parser.add_argument("--iterations", type=int, default=5)
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument(
        "--columns",
        default=None,
        help="Set COLUMNS for the run (otherwise inherit the environment).",
    )
    parser.add_argument(
        "--keep-stdout",
        action="store_true",
        help="Do not redirect stdout to /dev/null during in-process runs.",
    )
    parser.add_argument(
        "--no-e2e",
        action="store_true",
        help="Skip the end-to-end `prompt ps1` process measurement.",
    )
    parser.add_argument(
        "--no-startup",
        action="store_true",
        help="Skip the interpreter startup and import breakdown.",
    )
    args = parser.parse_args()

    if args.iterations < 1:
        parser.error("--iterations must be >= 1")
    if args.warmup < 0:
        parser.error("--warmup must be >= 0")
    if args.columns is not None:
        os.environ["COLUMNS"] = args.columns

    cwd = Path.cwd()
    kitten = shutil.which("kitten")
    git_root = find_git_root(cwd)
    projects = Path("~/.prompt-projects").expanduser()
    dev_exe = shutil.which("prompt")
    tool_prompt, tool_python = find_tool_executables()

    print("prompt rendering timing report")
    print(f"cwd: {cwd}")
    print(f"python: {sys.executable} ({sys.version.split()[0]})")
    print(f"iterations: {args.iterations} (warmup {args.warmup})")
    print(f"COLUMNS env: {os.environ.get('COLUMNS', '<unset>')}")
    print(f"stdout is tty: {sys.stdout.isatty()}")
    print(
        "in-process stdout: "
        + ("tty" if args.keep_stdout else "/dev/null (like command substitution)")
    )
    print(f"KITTY_PID: {'set' if os.environ.get('KITTY_PID') else 'unset'}")
    print(f"SSH_CLIENT: {'set' if os.environ.get('SSH_CLIENT') else 'unset'}")
    print(
        "ITERM_SESSION_ID: "
        + ("set" if os.environ.get("ITERM_SESSION_ID") else "unset")
    )
    print(f"kitten: {kitten or '<not found>'}")
    print(f"git repo: {git_root or 'no'}")
    print(
        f"projects file: {projects} " f"({'found' if projects.exists() else 'missing'})"
    )
    print(f"dev prompt: {dev_exe or '<not found>'}")
    print(f"installed tool prompt: {tool_prompt or '<not found>'}")

    if os.environ.get("KITTY_PID") and kitten is None:
        print(
            "error: KITTY_PID is set but kitten is not on PATH",
            file=sys.stderr,
        )
        print(
            "hint: run with `env -u KITTY_PID ...` to profile without Kitty tabs",
            file=sys.stderr,
        )
        return 2

    try:
        measure_in_process(args.iterations, args.warmup, args.keep_stdout)
    except Exception as exc:
        print(f"\nprofiling failed: {exc}", file=sys.stderr)
        return 1

    total_mean, total_min, total_max, _ = summarize(total_times)

    top_rows = [
        ("Chunks.__init__", nested_times.get("Chunks.__init__", [])),
        ("launch_git_status", nested_times.get("launch_git_status", [])),
    ]
    top_rows.extend((name, segment_times[name]) for name in segment_order)
    print_table(
        f"In-process rendering (mean of {len(total_times)} runs, ms)",
        top_rows,
        total_mean,
        note=(
            None if args.keep_stdout else "stdout redirected to /dev/null during runs"
        ),
    )

    top_mean = sum(summarize(values)[0] for _, values in top_rows)
    overhead = total_mean - top_mean
    print("-" * 78)
    print(
        f"{'total':<30} {fmt_ms(total_mean):>10} {fmt_ms(total_min):>10} "
        f"{fmt_ms(total_max):>10} {100.0:>6.1f}% {len(total_times):>4}"
    )
    print(f"{'other/overhead':<30} {fmt_ms(overhead):>10}")

    preferred = [
        "_scan_parent_dirs",
        "run:stty",
        "get_project_info",
        "set_kitty_tabs",
        "kitten:set-tab-title",
        "kitten:set-tab-color",
        "set_iterm2_tabs",
    ]
    nested_rows = [
        (name, nested_times[name]) for name in preferred if nested_times.get(name)
    ]
    for name, values in nested_times.items():
        if name not in preferred and (
            name.startswith("run:") or name.startswith("kitten:")
        ):
            nested_rows.append((name, values))

    if nested_rows:
        print_table(
            "Nested timings (included in the parent rows above)",
            nested_rows,
            total_mean,
        )

    if not args.no_e2e:
        print()
        print("End-to-end `prompt ps1` (includes Python startup and imports)")
        dev_cmd = (
            [dev_exe, "ps1"] if dev_exe else [sys.executable, "-m", "prompt", "ps1"]
        )
        dev_times = time_command(dev_cmd, args.iterations, args.warmup)
        mean, lo, hi, _ = summarize(dev_times)
        print(f"dev : {' '.join(dev_cmd)}")
        print(
            f"      mean {fmt_ms(mean)} ms, min {fmt_ms(lo)} ms, "
            f"max {fmt_ms(hi)} ms ({len(dev_times)} runs)"
        )
        if total_mean:
            print(f"      startup/import overhead: {fmt_ms(mean - total_mean)} ms")

        if tool_prompt is not None and str(tool_prompt) != dev_exe:
            tool_cmd = [str(tool_prompt), "ps1"]
            tool_times = time_command(tool_cmd, args.iterations, args.warmup)
            mean, lo, hi, _ = summarize(tool_times)
            print(f"tool: {tool_prompt}")
            print(
                f"      mean {fmt_ms(mean)} ms, min {fmt_ms(lo)} ms, "
                f"max {fmt_ms(hi)} ms ({len(tool_times)} runs)"
            )
            if total_mean:
                print(f"      startup/import overhead: {fmt_ms(mean - total_mean)} ms")
        else:
            print("tool: (not found or same as dev)")

    if not args.no_startup:
        print()
        print("Startup / interpreter & imports")
        interpreters = [("dev python", Path(sys.executable))]
        if tool_python is not None and str(tool_python) != str(Path(sys.executable)):
            interpreters.append(("tool python", tool_python))
        for label, python in interpreters:
            measure_interpreter(python, label, args.iterations, args.warmup)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
