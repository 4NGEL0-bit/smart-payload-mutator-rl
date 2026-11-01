"""Framework-free mutation engine (reusable outside this project)."""
from .engine import mutate, ACTION_SPACE, N_ACTIONS

__all__ = ["mutate", "ACTION_SPACE", "N_ACTIONS"]
