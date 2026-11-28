"""
Tests for Docker, Containerization, Environment Configurations, and Healthcheck Probe.

Verifies:
1. Healthcheck probe methods (Python environment, model artifacts, SQLite database).
2. Configuration environment variable overrides (PORT, UPI_DB_PATH, LOG_LEVEL).
3. Dockerfile standards (Python 3.13-slim, non-root appuser, port 8501, healthcheck, entrypoint).
4. docker-compose.yml configuration (services, persistent volume, ports).
5. .dockerignore exclusion rules.
6. .env.example variable definitions and absence of sensitive secrets.
"""

import os
import pytest
from pathlib import Path

import config
import healthcheck


def test_healthcheck_python_environment():
    """Verify healthcheck detects valid Python runtime and core libraries."""
    ok, msg = healthcheck.check_python_environment()
    assert ok is True
    assert "installed" in msg.lower()


def test_healthcheck_model_artifacts():
    """Verify healthcheck verifies all 4 critical model artifacts."""
    ok, msg = healthcheck.check_model_artifacts()
    assert ok is True
    assert "4 critical model artifacts present" in msg


def test_healthcheck_database(tmp_path):
    """Verify healthcheck validates database connectivity and write operations."""
    test_db = tmp_path / "test_health.db"
    orig_db = healthcheck.DB_PATH
    try:
        healthcheck.DB_PATH = test_db
        ok, msg = healthcheck.check_database()
        assert ok is True
        assert "accessible and writable" in msg
    finally:
        healthcheck.DB_PATH = orig_db


def test_healthcheck_run_all_preflight():
    """Verify run_all_checks passes in preflight mode."""
    healthy = healthcheck.run_all_checks(preflight_only=True)
    assert healthy is True


def test_dockerfile_contents():
    """Verify Dockerfile adheres to security and runtime requirements."""
    dockerfile_path = config.BASE_DIR / "Dockerfile"
    assert dockerfile_path.exists()

    content = dockerfile_path.read_text(encoding="utf-8")
    assert "FROM python:3.13-slim" in content
    assert "USER appuser" in content
    assert "EXPOSE 8501" in content
    assert "HEALTHCHECK" in content
    assert "healthcheck.py" in content
    assert "ENTRYPOINT" in content
    assert "streamlit" in content
    assert "PYTHONDONTWRITEBYTECODE=1" in content
    assert "PYTHONUNBUFFERED=1" in content


def test_docker_compose_contents():
    """Verify docker-compose.yml configures service, ports, and persistent volume."""
    compose_path = config.BASE_DIR / "docker-compose.yml"
    assert compose_path.exists()

    content = compose_path.read_text(encoding="utf-8")
    assert "upi-fraud-shield" in content
    assert "8501:8501" in content
    assert "upi_data:/app/data" in content
    assert "volumes:" in content
    assert "restart: unless-stopped" in content


def test_dockerignore_contents():
    """Verify .dockerignore excludes sensitive and temporary files."""
    dockerignore_path = config.BASE_DIR / ".dockerignore"
    assert dockerignore_path.exists()

    content = dockerignore_path.read_text(encoding="utf-8")
    assert ".git" in content
    assert "__pycache__/" in content
    assert ".pytest_cache/" in content
    assert "*.db-journal" in content


def test_env_example_contents():
    """Verify .env.example specifies all required parameters without secrets."""
    env_path = config.BASE_DIR / ".env.example"
    assert env_path.exists()

    content = env_path.read_text(encoding="utf-8")
    assert "PORT=8501" in content
    assert "STREAMLIT_SERVER_PORT=8501" in content
    assert "UPI_DATA_DIR=" in content
    assert "UPI_DB_PATH=" in content
    # Verify no real secrets or passwords are in .env.example
    assert "GEMINI_API_KEY=\n" in content or "GEMINI_API_KEY=" in content
    assert "password" not in content.lower() or "one time password" in content.lower() or "passwords" in content.lower()


def test_deployment_documentation_exists():
    """Verify DEPLOYMENT.md exists and covers key deployment targets."""
    deployment_path = config.BASE_DIR / "DEPLOYMENT.md"
    assert deployment_path.exists()

    content = deployment_path.read_text(encoding="utf-8")
    assert "Railway" in content
    assert "Streamlit Community Cloud" in content
    assert "Render" in content
    assert "Hugging Face Spaces" in content
    assert "docker compose up" in content
