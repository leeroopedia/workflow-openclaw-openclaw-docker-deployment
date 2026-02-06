"""Tests for volume configuration and state directory resolution."""

import os
import tempfile
from pathlib import Path

from src.storage.volume_config import (
    StorageConfig,
    build_storage_config,
    resolve_state_dir,
    resolve_config_dir,
    resolve_workspace_dir,
    validate_storage,
    create_directories,
)


def test_resolve_state_dir_default() -> None:
    """Default state dir is ~/.openclaw when no env override is set."""
    with tempfile.TemporaryDirectory() as tmpdir:
        result = resolve_state_dir(env={}, home_dir=tmpdir)
        assert result == str(Path(tmpdir) / ".openclaw")


def test_resolve_state_dir_env_override() -> None:
    """OPENCLAW_STATE_DIR takes precedence."""
    with tempfile.TemporaryDirectory() as tmpdir:
        custom = os.path.join(tmpdir, "custom-state")
        env = {"OPENCLAW_STATE_DIR": custom}
        result = resolve_state_dir(env=env, home_dir=tmpdir)
        assert result == str(Path(custom).resolve())


def test_resolve_state_dir_legacy() -> None:
    """Legacy .clawdbot directory is detected when ~/.openclaw does not exist."""
    with tempfile.TemporaryDirectory() as tmpdir:
        legacy_dir = Path(tmpdir) / ".clawdbot"
        legacy_dir.mkdir()
        result = resolve_state_dir(env={}, home_dir=tmpdir)
        assert result == str(legacy_dir)


def test_resolve_state_dir_prefers_new_over_legacy() -> None:
    """~/.openclaw is preferred over legacy directories when both exist."""
    with tempfile.TemporaryDirectory() as tmpdir:
        new_dir = Path(tmpdir) / ".openclaw"
        new_dir.mkdir()
        legacy_dir = Path(tmpdir) / ".clawdbot"
        legacy_dir.mkdir()
        result = resolve_state_dir(env={}, home_dir=tmpdir)
        assert result == str(new_dir)


def test_resolve_workspace_dir() -> None:
    """Workspace dir defaults to state_dir/workspace."""
    with tempfile.TemporaryDirectory() as tmpdir:
        result = resolve_workspace_dir(env={}, home_dir=tmpdir)
        expected = str(Path(tmpdir) / ".openclaw" / "workspace")
        assert result == expected


def test_resolve_workspace_dir_env_override() -> None:
    """OPENCLAW_WORKSPACE_DIR takes precedence."""
    with tempfile.TemporaryDirectory() as tmpdir:
        custom = os.path.join(tmpdir, "my-workspace")
        env = {"OPENCLAW_WORKSPACE_DIR": custom}
        result = resolve_workspace_dir(env=env, home_dir=tmpdir)
        assert result == str(Path(custom).resolve())


def test_storage_config_volume_mappings() -> None:
    """StorageConfig generates correct volume mappings."""
    config = StorageConfig(
        state_dir="/host/.openclaw",
        config_dir="/host/.openclaw",
        workspace_dir="/host/.openclaw/workspace",
    )
    mappings = config.volume_mappings
    assert len(mappings) == 2
    assert mappings[0].host_path == "/host/.openclaw"
    assert mappings[0].container_path == "/home/node/.openclaw"
    assert mappings[1].host_path == "/host/.openclaw/workspace"
    assert mappings[1].container_path == "/home/node/.openclaw/workspace"


def test_validate_storage_missing_dirs() -> None:
    """Validation detects missing directories."""
    config = StorageConfig(
        state_dir="/nonexistent/path",
        config_dir="/nonexistent/config",
        workspace_dir="/nonexistent/workspace",
    )
    errors = validate_storage(config)
    assert len(errors) == 2
    assert "Config directory" in errors[0]
    assert "Workspace directory" in errors[1]


def test_validate_storage_existing_dirs() -> None:
    """Validation passes for existing writable directories."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_dir = os.path.join(tmpdir, "config")
        workspace_dir = os.path.join(tmpdir, "workspace")
        os.makedirs(config_dir)
        os.makedirs(workspace_dir)

        config = StorageConfig(
            state_dir=tmpdir,
            config_dir=config_dir,
            workspace_dir=workspace_dir,
        )
        errors = validate_storage(config)
        assert len(errors) == 0


def test_create_directories() -> None:
    """create_directories creates missing directories."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_dir = os.path.join(tmpdir, "config")
        workspace_dir = os.path.join(tmpdir, "workspace")

        config = StorageConfig(
            state_dir=tmpdir,
            config_dir=config_dir,
            workspace_dir=workspace_dir,
        )
        create_directories(config)
        assert Path(config_dir).is_dir()
        assert Path(workspace_dir).is_dir()


def test_build_storage_config() -> None:
    """build_storage_config assembles a complete config from env."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config = build_storage_config(env={}, home_dir=tmpdir)
        assert config.state_dir == str(Path(tmpdir) / ".openclaw")
        assert config.workspace_dir == str(
            Path(tmpdir) / ".openclaw" / "workspace"
        )


def test_storage_config_to_dict() -> None:
    """StorageConfig serializes to dict with volumes."""
    config = StorageConfig(
        state_dir="/data",
        config_dir="/data",
        workspace_dir="/data/workspace",
    )
    d = config.to_dict()
    assert d["state_dir"] == "/data"
    assert len(d["volumes"]) == 2
    assert d["volumes"][0]["host"] == "/data"
