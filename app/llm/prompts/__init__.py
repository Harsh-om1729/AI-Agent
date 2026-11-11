"""Prompt texts live in .txt files next to this file. One file = one prompt.

build(name, ...) reads <name>.txt, fills {placeholders} and adds _shared_rules.txt at {shared_rules}.
Only the names you pass are filled, so JSON examples like {"status": "ok"} stay as they are.
"""
import re
from functools import lru_cache
from pathlib import Path

from app import config

DIR = Path(__file__).parent
_PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")


@lru_cache(maxsize=None)
def _read(name: str, mtime: float) -> str:
    return (DIR / f"{name}.txt").read_text(encoding="utf-8")


def text(name: str) -> str:
    path = DIR / f"{name}.txt"
    return _read(name, path.stat().st_mtime)


def fill(template: str, **values) -> str:
    """Replace {name} with values[name]. A {name} left over (we forgot to pass it) is an error."""
    def put(m: re.Match) -> str:
        key = m.group(1)
        if key not in values:
            raise KeyError(f"prompt placeholder {{{key}}} was not filled")
        return str(values[key])
    return _PLACEHOLDER.sub(put, template)


def shared_rules(language: str | None = None) -> str:
    return fill(text("_shared_rules"), language=language or config.LANGUAGE)


def build(name: str, language: str | None = None, **values) -> str:
    """The full prompt: the file's text with its inputs filled and the shared rules at the end."""
    return fill(text(name), shared_rules=shared_rules(language), **values)


def with_rules(system_prompt: str, language: str | None = None) -> str:
    """For prompts kept in .py files: add the shared rules at the end."""
    return system_prompt.rstrip() + "\n\n" + shared_rules(language)


def student(text_in: str) -> str:
    """Student text goes inside <student> tags. Remove tags they typed, so they can't close the block early."""
    return re.sub(r"</?\s*student\s*>", "", str(text_in), flags=re.IGNORECASE).strip()
