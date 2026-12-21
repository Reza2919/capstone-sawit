"""Pemuat konfigurasi YAML."""
from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ModuleNotFoundError:
    yaml = None

PACKAGE_ROOT = Path(__file__).resolve().parent.parent  # .../sc2_ranging
DEFAULT_CONFIG = PACKAGE_ROOT / "config" / "default.yaml"


def _parse_scalar(val: str) -> Any:
    val = val.strip()
    if val in ("true", "True"):
        return True
    if val in ("false", "False"):
        return False
    if val in ("null", "None", "~", ""):
        return None
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    if val.startswith("{") and val.endswith("}"):
        inner = val[1:-1].strip()
        out: dict[str, Any] = {}
        if inner:
            for part in inner.split(","):
                k, v = part.split(":", 1)
                out[k.strip()] = _parse_scalar(v)
        return out
    if val.startswith("0x") or val.startswith("0X"):
        try:
            return int(val, 16)
        except ValueError:
            pass
    try:
        return int(val)
    except ValueError:
        pass
    try:
        return float(val)
    except ValueError:
        return val


def _simple_yaml_load(text: str) -> dict[str, Any]:
    """Fallback parser ringan untuk default.yaml jika PyYAML belum terpasang."""
    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        key, _, rest = line.lstrip(" ").partition(":")
        key = key.strip()
        rest = rest.strip()
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if rest == "":
            child: dict[str, Any] = {}
            parent[key] = child
            stack.append((indent, child))
        else:
            parent[key] = _parse_scalar(rest)
    return root


def _load_yaml_file(p: Path) -> dict[str, Any]:
    text = p.read_text(encoding="utf-8")
    if yaml is not None:
        return yaml.safe_load(text) or {}
    return _simple_yaml_load(text)


def _deep_update(base: dict, override: dict) -> dict:
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_update(base[k], v)
        else:
            base[k] = v
    return base


def load_config(path: str | Path | None = None, overrides: dict | None = None) -> dict[str, Any]:
    """Memuat default.yaml, lalu (opsional) file lain dan dict override di atasnya."""
    cfg = _load_yaml_file(DEFAULT_CONFIG)
    if path is not None and Path(path).resolve() != DEFAULT_CONFIG:
        _deep_update(cfg, _load_yaml_file(Path(path)))
    if overrides:
        _deep_update(cfg, overrides)
    return cfg


def resolve_path(p: str | Path) -> Path:
    """Path relatif di config dianggap relatif terhadap folder sc2_ranging/."""
    p = Path(p)
    return p if p.is_absolute() else PACKAGE_ROOT / p
