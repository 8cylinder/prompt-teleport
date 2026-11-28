import sys

# Fast path for `prompt ps1`: render the prompt without importing the click CLI
# (`ui`, `projects`, `completions`) or `importlib.metadata`. This is the hot
# path executed once per shell prompt, so it should stay as lean as possible.
# Any flags (e.g. `prompt ps1 --help`) fall through to the full CLI.
if sys.argv[1:] == ["ps1"]:
    from .prompt import ps1_prompt

    print()
    print(ps1_prompt())
    raise SystemExit(0)

from .ui import prompt

if __name__ == "__main__":
    prompt()
