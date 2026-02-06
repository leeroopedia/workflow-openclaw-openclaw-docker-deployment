#!/usr/bin/env python3
"""
Volume and storage configuration for OpenClaw Docker deployments.

Manages the mapping between host directories and container mount points.
Mirrors the state directory resolution logic from the OpenClaw source
(src/config/paths.ts) to provide consistent path handling in Python tooling.

Usage:
    python -m src.storage.volume_config --show
    python -m src.storage.volume_config --validate
    python -m src.storage.volume_config --create
"""

import argparse
import json
import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# Legacy directory names (checked in order for backward compatibility)
LEGACY_DIR_NAMES = [".clawdbot", ".moltbot", ".moldbot"]
DEFAULT_DIR_NAME = ".openclaw"


@dataclass
class VolumeMapping:
    """A single host-to-container volume mapping."""

    host_path: str
    container_path: str
    description: str

    def to_compose_format(self) -> str:
        """Format as a Docker Compose volume entry."""
        return f"{self.host_path}:{self.container_path}"


@dataclass
class StorageConfig:
    """Complete storage configuration for a Docker deployment."""

    state_dir: str
    config_dir: str
    workspace_dir: str
    container_home: str = "/home/node"

    @property
    def volume_mappings(self) -> list[VolumeMapping]:
        """Generate the list of required volume mappings."""
        return [
            VolumeMapping(
                host_path=self.config_dir,
                container_path=f"{self.container_home}/.openclaw",
                description="OpenClaw configuration and credentials",
            ),
            VolumeMapping(
                host_path=self.workspace_dir,
                container_path=f"{self.container_home}/.openclaw/workspace",
                description="Agent workspace files",
            ),
        ]

    def to_dict(self) -> dict:
        """Serialize to a dictionary."""
        return {
            "state_dir": self.state_dir,
            "config_dir": self.config_dir,
            "workspace_dir": self.workspace_dir,
            "container_home": self.container_home,
            "volumes": [
                {
                    "host": v.host_path,
                    "container": v.container_path,
                    "description": v.description,
                }
                for v in self.volume_mappings
            ],
        }


def resolve_state_dir(
    env: Optional[dict[str, str]] = None,
    home_dir: Optional[str] = None,
) -> str:
    """Resolve the OpenClaw state directory, matching the Node.js logic.

    Resolution order:
    1. OPENCLAW_STATE_DIR environment variable (explicit override)
    2. Legacy CLAWDBOT_STATE_DIR environment variable
    3. ~/.openclaw (if it exists)
    4. First existing legacy directory (~/.clawdbot, ~/.moltbot, ~/.moldbot)
    5. ~/.openclaw (default for new installations)

    Args:
        env: Environment variables dict. Defaults to os.environ.
        home_dir: Home directory override. Defaults to Path.home().

    Returns:
        Absolute path to the state directory.
    """
    if env is None:
        env = dict(os.environ)
    if home_dir is None:
        home_dir = str(Path.home())

    # Check explicit override
    override = env.get("OPENCLAW_STATE_DIR") or env.get("CLAWDBOT_STATE_DIR")
    if override:
        path = override.replace("~", home_dir)
        return str(Path(path).resolve())

    home = Path(home_dir)

    # Check new default directory
    new_default = home / DEFAULT_DIR_NAME
    if new_default.is_dir():
        return str(new_default)

    # Check legacy directories
    for legacy_name in LEGACY_DIR_NAMES:
        legacy_path = home / legacy_name
        if legacy_path.is_dir():
            logger.info("Using legacy state directory: %s", legacy_path)
            return str(legacy_path)

    # Return new default (may not exist yet)
    return str(new_default)


def resolve_config_dir(
    env: Optional[dict[str, str]] = None,
    home_dir: Optional[str] = None,
) -> str:
    """Resolve the OpenClaw config directory.

    Args:
        env: Environment variables dict.
        home_dir: Home directory override.

    Returns:
        Absolute path to the config directory.
    """
    if env is None:
        env = dict(os.environ)

    explicit = env.get("OPENCLAW_CONFIG_DIR")
    if explicit:
        if home_dir:
            explicit = explicit.replace("~", home_dir)
        return str(Path(explicit).resolve())

    return resolve_state_dir(env, home_dir)


def resolve_workspace_dir(
    env: Optional[dict[str, str]] = None,
    home_dir: Optional[str] = None,
) -> str:
    """Resolve the OpenClaw workspace directory.

    Args:
        env: Environment variables dict.
        home_dir: Home directory override.

    Returns:
        Absolute path to the workspace directory.
    """
    if env is None:
        env = dict(os.environ)

    explicit = env.get("OPENCLAW_WORKSPACE_DIR")
    if explicit:
        if home_dir:
            explicit = explicit.replace("~", home_dir)
        return str(Path(explicit).resolve())

    state = resolve_state_dir(env, home_dir)
    return str(Path(state) / "workspace")


def build_storage_config(
    env: Optional[dict[str, str]] = None,
    home_dir: Optional[str] = None,
) -> StorageConfig:
    """Build the complete storage configuration from environment.

    Args:
        env: Environment variables dict.
        home_dir: Home directory override.

    Returns:
        StorageConfig with all paths resolved.
    """
    return StorageConfig(
        state_dir=resolve_state_dir(env, home_dir),
        config_dir=resolve_config_dir(env, home_dir),
        workspace_dir=resolve_workspace_dir(env, home_dir),
    )


def validate_storage(config: StorageConfig) -> list[str]:
    """Validate that storage directories exist and are writable.

    Args:
        config: Storage configuration to validate.

    Returns:
        List of error messages. Empty list means all checks passed.
    """
    errors: list[str] = []

    for path_str, label in [
        (config.config_dir, "Config directory"),
        (config.workspace_dir, "Workspace directory"),
    ]:
        path = Path(path_str)
        if not path.exists():
            errors.append(f"{label} does not exist: {path}")
        elif not path.is_dir():
            errors.append(f"{label} is not a directory: {path}")
        elif not os.access(path, os.W_OK):
            errors.append(f"{label} is not writable: {path}")

    return errors


def create_directories(config: StorageConfig) -> None:
    """Create storage directories if they do not exist.

    Args:
        config: Storage configuration with paths to create.
    """
    for path_str, label in [
        (config.config_dir, "Config directory"),
        (config.workspace_dir, "Workspace directory"),
    ]:
        path = Path(path_str)
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)
            logger.info("Created %s: %s", label, path)
        else:
            logger.info("%s exists: %s", label, path)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Manage OpenClaw Docker storage configuration.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Show current storage configuration",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate storage directories exist and are writable",
    )
    parser.add_argument(
        "--create",
        action="store_true",
        help="Create storage directories if missing",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON",
    )
    args = parser.parse_args()

    config = build_storage_config()

    if args.show:
        if args.json:
            print(json.dumps(config.to_dict(), indent=2))
        else:
            print(f"State directory:     {config.state_dir}")
            print(f"Config directory:    {config.config_dir}")
            print(f"Workspace directory: {config.workspace_dir}")
            print()
            print("Volume mappings:")
            for vol in config.volume_mappings:
                print(f"  {vol.host_path} -> {vol.container_path}")
                print(f"    ({vol.description})")
        return

    if args.validate:
        errors = validate_storage(config)
        if errors:
            for err in errors:
                logger.error("  %s", err)
            sys.exit(1)
        else:
            logger.info("All storage directories are valid")
        return

    if args.create:
        create_directories(config)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
