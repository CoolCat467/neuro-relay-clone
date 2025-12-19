"""Configuration loader utility for debug and trace settings.

Loads config.yaml and applies settings across all modules.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable
from pathlib import Path
from types import FrameType
from typing import TYPE_CHECKING, Any, TypeAlias

import yaml

if TYPE_CHECKING:
    from os import PathLike

TraceFunction: TypeAlias = Callable[
    [FrameType, str, Any],
    TraceFunction | None,  # noqa: F821  # Undefined name `TraceFunction`
]


class ConfigLoader:
    """Loads and manages configuration settings."""

    __slots__ = ("config", "config_path")

    def __init__(self, config_path: str | PathLike[str] | None = None) -> None:
        """Initialize configuration loader."""
        if config_path is None:
            # Default to config.yaml in the same directory as this file
            config_path = Path(__file__) / "config.yaml"

        self.config_path = Path(config_path)
        self.config = self._load_config()

    def __repr__(self) -> str:
        """Return representation of self."""
        return f"{self.__class__.__name__}({str(self.config_path)!r})"

    def _load_config(self) -> dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with self.config_path.open("r", encoding="utf-8") as fp:
                config = yaml.safe_load(fp)
            return config if config else {}
        except FileNotFoundError:
            print(f"Config file not found: {self.config_path}")
            return self._default_config()
        except yaml.YAMLError as e:
            print(f"Error parsing config file: {e}")
            return self._default_config()

    def _default_config(self) -> dict[str, Any]:
        """Return default configuration if file is missing or invalid."""
        return {
            "debug": {
                "enabled": True,
                "trace": {"enabled": False, "verbose": False},
            },
        }

    def is_debug_enabled(self) -> bool:
        """Check if debug mode is enabled."""
        return bool(self.config.get("debug", {}).get("enabled", False))

    def is_trace_enabled(self) -> bool:
        """Check if tracing is enabled."""
        return self.is_debug_enabled() and self.config.get("debug", {}).get(
            "trace",
            {},
        ).get("enabled", False)

    def get_trace_config(self) -> dict[str, Any]:
        """Return trace configuration."""
        return self.config.get("debug", {}).get("trace", {})  # type: ignore[no-any-return]

    def get_logging_config(self) -> dict[str, Any]:
        """Return logging configuration."""
        return self.config.get("debug", {}).get("logging", {})  # type: ignore[no-any-return]

    def get_connection_config(self) -> dict[str, Any]:
        """Return connection configuration."""
        return self.config.get("connection", {})  # type: ignore[no-any-return]

    def get_performance_config(self) -> dict[str, Any]:
        """Return performance configuration."""
        return self.config.get("performance", {})  # type: ignore[no-any-return]

    def setup_logging(self) -> None:
        """Configure logging."""
        log_config = self.get_logging_config()

        level_str = log_config.get("level", "INFO")
        level = getattr(logging, level_str.upper(), logging.INFO)

        # Setup logging format
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )

        # Setup console handler
        if log_config.get("console", True):
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(formatter)
            logging.getLogger().addHandler(console_handler)

        # Setup file handler
        log_file = log_config.get("file")
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)

            file_handler = logging.FileHandler(log_path)
            file_handler.setFormatter(formatter)
            logging.getLogger().addHandler(file_handler)

        logging.getLogger().setLevel(level)

    def apply_trace_config(self, trace_func: TraceFunction) -> None:
        """Apply trace configuration to the trace function."""
        if not self.is_trace_enabled():
            # Disable tracing
            sys.settrace(None)
            return

        trace_config = self.get_trace_config()

        # Apply configuration to trace function if it has these attributes
        if hasattr(trace_func, "config"):
            trace_func.config.update(trace_config)

        # Set the trace function
        sys.settrace(trace_func)

    def get_retry_config(self) -> dict[str, int | float]:
        """Return retry configuration for connections."""
        return self.config.get("connection", {}).get(  # type: ignore[no-any-return]
            "retry",
            {
                "max_attempts": 10,
                "initial_delay": 5,
                "max_delay": 60,
                "backoff_multiplier": 1.5,
            },
        )


# Global configuration instance
_config_loader: ConfigLoader | None = None


def get_config_loader(
    config_path: str | PathLike[str] | None = None,
) -> ConfigLoader:
    """Return global configuration loader."""
    global _config_loader
    if _config_loader is None or config_path is not None:
        _config_loader = ConfigLoader(config_path)
    return _config_loader


def is_debug_enabled() -> bool:
    """Quick check if debug mode is enabled."""
    return get_config_loader().is_debug_enabled()


def is_trace_enabled() -> bool:
    """Quick check if tracing is enabled."""
    return get_config_loader().is_trace_enabled()


def setup_logging() -> None:
    """Configure logging."""
    get_config_loader().setup_logging()


def apply_trace_config(trace_func: TraceFunction) -> None:
    """Apply trace configuration."""
    get_config_loader().apply_trace_config(trace_func)


def load_config() -> dict[str, Any]:
    """Something something load a configuration file."""
    # Get the directory of this script
    current_dir = Path(__file__).resolve().parent

    # Walk upward until we find "neuro-relay" folder (the project root)
    for parent in current_dir.parents:
        if parent.name == "neuro_relay":
            project_root = parent
            break
    else:
        raise RuntimeError(
            "Could not locate 'windows-api' directory above this file.",
        )

    # Build path to the YAML config file
    config_path = project_root / "src" / "resources" / "authentication.yaml"

    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found at: {config_path}")

    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)
