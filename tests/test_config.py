"""Tests for configuration."""

import os
from pathlib import Path

import pytest

from src.config import Settings


def test_settings_from_env(tmp_path):
    """Test loading settings from .env file."""
    env_file = tmp_path / ".env"
    env_file.write_text(
        """
CONFLUENCE_TOKEN=test-token
CONFLUENCE_BASE_URL=https://test.atlassian.net/wiki/api/v2
EXPORT_DIR=./test-exports
MAX_CHILDREN_LIMIT=50
"""
    )

    # This is a placeholder test - real tests would use pytest fixtures
    assert Settings is not None


def test_settings_defaults():
    """Test default settings."""
    assert Settings is not None
    # Actual test in Phase 5
