#!/usr/bin/env python3
"""
Docker setup automation for OpenClaw deployment.

Validates the Docker environment, manages image builds, and automates
the initial deployment sequence. This module mirrors the logic in
docker-setup.sh but exposes it as a Python API for programmatic use.

Usage:
    python -m src.setup.docker_setup --validate
    python -m src.setup.docker_setup --build
    python -m src.setup.docker_setup --generate-token
"""

import argparse
import logging
import os
import secrets
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@dataclass
class DockerConfig:
    """Configuration for Docker deployment."""

    image_name: str = "openclaw:local"
    config_dir: str = ""
    workspace_dir: str = ""
    gateway_port: int = 18789
    bridge_port: int = 18790
    gateway_bind: str = "lan"
    gateway_token: str = ""
    apt_packages: str = ""
    extra_mounts: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        home = Path.home()
        if not self.config_dir:
            self.config_dir = str(home / ".openclaw")
        if not self.workspace_dir:
            self.workspace_dir = str(home / ".openclaw" / "workspace")
        if not self.gateway_token:
            self.gateway_token = secrets.token_hex(32)

    @classmethod
    def from_env(cls) -> "DockerConfig":
        """Load configuration from environment variables."""
        extra_mounts_raw = os.environ.get("OPENCLAW_EXTRA_MOUNTS", "")
        extra_mounts = [
            m.strip() for m in extra_mounts_raw.split(",") if m.strip()
        ]

        return cls(
            image_name=os.environ.get("OPENCLAW_IMAGE", "openclaw:local"),
            config_dir=os.environ.get("OPENCLAW_CONFIG_DIR", ""),
            workspace_dir=os.environ.get("OPENCLAW_WORKSPACE_DIR", ""),
            gateway_port=int(os.environ.get("OPENCLAW_GATEWAY_PORT", "18789")),
            bridge_port=int(os.environ.get("OPENCLAW_BRIDGE_PORT", "18790")),
            gateway_bind=os.environ.get("OPENCLAW_GATEWAY_BIND", "lan"),
            gateway_token=os.environ.get("OPENCLAW_GATEWAY_TOKEN", ""),
            apt_packages=os.environ.get("OPENCLAW_DOCKER_APT_PACKAGES", ""),
            extra_mounts=extra_mounts,
        )


def check_docker_installed() -> bool:
    """Check that Docker and Docker Compose V2 are available."""
    docker = shutil.which("docker")
    if not docker:
        logger.error("Docker is not installed or not in PATH")
        return False

    try:
        result = subprocess.run(
            ["docker", "compose", "version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            logger.error("Docker Compose V2 is not available")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError):
        logger.error("Failed to check Docker Compose version")
        return False

    return True


def check_docker_running() -> bool:
    """Check that the Docker daemon is running."""
    try:
        result = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def validate_environment() -> bool:
    """Run all pre-deployment validation checks."""
    checks = {
        "Docker installed": check_docker_installed,
        "Docker daemon running": check_docker_running,
    }

    all_passed = True
    for name, check_fn in checks.items():
        passed = check_fn()
        status = "PASS" if passed else "FAIL"
        logger.info("  [%s] %s", status, name)
        if not passed:
            all_passed = False

    return all_passed


def build_image(config: DockerConfig, dockerfile_path: Optional[str] = None) -> bool:
    """Build the OpenClaw Docker image.

    Args:
        config: Docker deployment configuration.
        dockerfile_path: Path to the Dockerfile. Defaults to docker/Dockerfile
            relative to the repository root.

    Returns:
        True if the build succeeded.
    """
    if dockerfile_path is None:
        repo_root = Path(__file__).resolve().parent.parent.parent
        dockerfile_path = str(repo_root / "docker" / "Dockerfile")

    build_context = str(Path(dockerfile_path).parent.parent)

    cmd = [
        "docker",
        "build",
        "--build-arg",
        f"OPENCLAW_DOCKER_APT_PACKAGES={config.apt_packages}",
        "-t",
        config.image_name,
        "-f",
        dockerfile_path,
        build_context,
    ]

    logger.info("Building image: %s", config.image_name)
    if config.apt_packages:
        logger.info("Extra APT packages: %s", config.apt_packages)

    result = subprocess.run(cmd, timeout=600)
    return result.returncode == 0


def generate_token() -> str:
    """Generate a secure random gateway token.

    Returns:
        A 64-character hex string (32 bytes of entropy).
    """
    return secrets.token_hex(32)


def ensure_directories(config: DockerConfig) -> None:
    """Create host directories for volume mounts.

    Args:
        config: Docker deployment configuration.
    """
    Path(config.config_dir).mkdir(parents=True, exist_ok=True)
    Path(config.workspace_dir).mkdir(parents=True, exist_ok=True)
    logger.info("Config dir: %s", config.config_dir)
    logger.info("Workspace dir: %s", config.workspace_dir)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Docker setup automation for OpenClaw deployment.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate Docker environment without building",
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="Build the Docker image",
    )
    parser.add_argument(
        "--generate-token",
        action="store_true",
        help="Generate and print a gateway auth token",
    )
    args = parser.parse_args()

    if args.generate_token:
        print(generate_token())
        return

    if args.validate:
        logger.info("Validating Docker environment...")
        if validate_environment():
            logger.info("All checks passed")
        else:
            logger.error("Some checks failed")
            sys.exit(1)
        return

    if args.build:
        config = DockerConfig.from_env()
        ensure_directories(config)
        if not build_image(config):
            logger.error("Image build failed")
            sys.exit(1)
        logger.info("Image built successfully: %s", config.image_name)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
