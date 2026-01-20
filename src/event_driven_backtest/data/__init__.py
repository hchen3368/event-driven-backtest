"""Data management for the backtest framework."""
from __future__ import annotations

from .datasets import create_registry
from .registry import DataRegistry, DatasetDefinition

__all__ = ["DataRegistry", "DatasetDefinition", "create_registry"]
