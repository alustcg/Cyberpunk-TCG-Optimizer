"""Shared validation helpers for the versioning subsystem.

These helpers turn "wrong-shape argument" into the one typed
:class:`~ctcg.versioning.errors.VersioningArgumentError`, and give the
record/registry constructors a single place for the shape rules they all share
(exact ``datetime.date`` values, non-empty strings, format tuples, and
syntax-only URL checking).
"""
from __future__ import annotations

from datetime import date
from typing import Type
from urllib.parse import urlparse

from .errors import VersioningArgumentError


def require_evaluation_date(value: object, name: str = "as_of") -> date:
    """The evaluation date must be an exact ``datetime.date`` — a
    ``datetime.datetime`` (or any other type) is rejected, not coerced."""
    if type(value) is not date:
        raise VersioningArgumentError(
            f"{name} must be a datetime.date (got {type(value).__name__})")
    return value


def require_format(value: object, name: str = "format") -> str:
    """The format selector must be a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise VersioningArgumentError(f"{name} must be a non-empty format string")
    return value


def require_card(card: object, name: str = "card") -> object:
    """The card argument must be a ``ctcg.cards.models.Card`` instance.

    ``Card`` is imported locally to keep this module import-safe in either
    direction (``cards`` and ``versioning`` do not import each other at module
    top level).
    """
    from ctcg.cards.models import Card
    if not isinstance(card, Card):
        raise VersioningArgumentError(
            f"{name} must be a ctcg.cards.models.Card instance (got {type(card).__name__})")
    return card


def require_registry(registry: object, expected_cls: Type, name: str = "registry") -> object:
    """The registry argument must be an instance of the exact expected type."""
    if not isinstance(registry, expected_cls):
        raise VersioningArgumentError(
            f"{name} must be a {expected_cls.__name__} (got {type(registry).__name__})")
    return registry


def coerce_formats(value: object, error_cls: Type[Exception] = ValueError, name: str = "applicable_formats") -> tuple[str, ...]:
    """Coerce an optional formats container into a ``tuple[str, ...]``.

    A bare string is a classic mistake and is rejected rather than split; a
    non-container is rejected; every entry must be a non-empty string. Raises
    the calling record's own typed metadata error (``error_cls``; defaults to
    ``ValueError`` when called directly rather than from a record).
    """
    if value is None:
        return ()
    if isinstance(value, str):
        raise error_cls(f"{name} must be a tuple of format strings, not a single string")
    if not isinstance(value, (tuple, list)):
        raise error_cls(
            f"{name} must be a tuple or list of format strings (got {type(value).__name__})")
    out: list[str] = []
    for i, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise error_cls(f"{name}[{i}] must be a non-empty format string (got {item!r})")
        out.append(item)
    return tuple(out)


def is_repo_relative_path(value: object) -> bool:
    """Syntax check that ``value`` is a repo-relative POSIX document path.

    Rejects non-strings, empty/blank values, NUL bytes, any backslash,
    absolute paths, Windows drive prefixes (``C:``, ``C:/``, ``C:\\``),
    home-relative prefixes, and any ``.``/``..`` path component (no
    traversal). Never raises.
    """
    if not isinstance(value, str) or not value.strip():
        return False
    if "\0" in value or "\\" in value:
        return False
    if value.startswith(("/", "~")):
        return False
    if len(value) >= 2 and value[0].isalpha() and value[1] == ":":
        return False
    return all(component not in (".", "..") for component in value.split("/"))


def is_url(value: object) -> bool:
    """Syntax-only check that ``value`` is an http(s) URL with a host.

    Never fetches. Rejects non-strings, control characters, unknown schemes,
    missing network location, and ports that do not parse.
    """
    if not isinstance(value, str):
        return False
    if any(ord(ch) < 0x21 or ord(ch) == 0x7F for ch in value):
        return False
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https"):
        return False
    if not parsed.netloc:
        return False
    try:
        if parsed.hostname is None:
            return False
        _ = parsed.port  # raises ValueError for an unparseable port
    except ValueError:
        return False
    return True
