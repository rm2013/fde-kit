"""Dotted-path plugin resolution: the mechanism behind "add only what differs".

A manifest can name a brick as ``package.module:Factory``. Factories receive the
manifest's ``options`` mapping as keyword arguments, so one generic brick can be
configured per engagement without a new class.
"""

from __future__ import annotations

import importlib
from collections.abc import Mapping
from typing import Any


def load_ref(ref: str) -> Any:
    module_name, sep, attribute = ref.partition(":")
    if not sep or not module_name or not attribute:
        raise ValueError(f"plugin ref must look like 'package.module:Name', got {ref!r}")
    module = importlib.import_module(module_name)
    try:
        return getattr(module, attribute)
    except AttributeError:
        raise AttributeError(f"{module_name!r} has no attribute {attribute!r}") from None


def instantiate(ref: str, options: Mapping[str, Any] | None = None) -> Any:
    target = load_ref(ref)
    kwargs = dict(options or {})
    if isinstance(target, type):
        return target(**kwargs)
    if kwargs:
        raise ValueError(f"{ref!r} is not a class, so it cannot take options {sorted(kwargs)}")
    return target
