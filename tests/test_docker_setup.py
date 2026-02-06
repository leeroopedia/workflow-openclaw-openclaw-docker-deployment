"""Tests for Docker setup automation."""

from src.setup.docker_setup import DockerConfig, generate_token


def test_docker_config_defaults() -> None:
    """DockerConfig populates sensible defaults."""
    config = DockerConfig()
    assert config.image_name == "openclaw:local"
    assert config.gateway_port == 18789
    assert config.gateway_bind == "lan"
    assert ".openclaw" in config.config_dir
    assert len(config.gateway_token) == 64  # 32 bytes hex


def test_docker_config_from_env(monkeypatch: object) -> None:
    """DockerConfig.from_env reads environment variables."""
    import os

    env = {
        "OPENCLAW_IMAGE": "my-image:v2",
        "OPENCLAW_GATEWAY_PORT": "9000",
        "OPENCLAW_EXTRA_MOUNTS": "/a:/b, /c:/d",
    }
    for k, v in env.items():
        os.environ[k] = v
    try:
        config = DockerConfig.from_env()
        assert config.image_name == "my-image:v2"
        assert config.gateway_port == 9000
        assert config.extra_mounts == ["/a:/b", "/c:/d"]
    finally:
        for k in env:
            os.environ.pop(k, None)


def test_generate_token_length() -> None:
    """Generated tokens are 64-character hex strings."""
    token = generate_token()
    assert len(token) == 64
    assert all(c in "0123456789abcdef" for c in token)


def test_generate_token_unique() -> None:
    """Each generated token is unique."""
    tokens = {generate_token() for _ in range(100)}
    assert len(tokens) == 100
