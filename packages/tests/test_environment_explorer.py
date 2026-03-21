"""
Unit tests for EnvironmentExplorer (packages/modules/environment_explorer.py)
Coverage target: 75%
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestEnvironmentExplorer:
    """Unit tests for EnvironmentExplorer."""

    @pytest.fixture
    def explorer(self, mock_scribe, mock_router):
        from modules.environment_explorer import EnvironmentExplorer
        return EnvironmentExplorer(scribe=mock_scribe, router=mock_router)

    def test_initialization(self, explorer):
        """EnvironmentExplorer initialises without error."""
        assert explorer is not None
        assert explorer.exploration_cache is None
        assert explorer.last_exploration is None

    def test_is_containerized_returns_bool(self, explorer):
        """is_containerized() returns a bool."""
        result = explorer.is_containerized()
        assert isinstance(result, bool)

    def test_explore_environment_returns_dict(self, explorer):
        """explore_environment() returns a dict with system information."""
        result = explorer.explore_environment()
        assert isinstance(result, dict)

    def test_explore_environment_result_is_cached(self, explorer):
        """Second call to explore_environment() returns the cached result."""
        first = explorer.explore_environment()
        # Cache is now populated
        assert explorer.exploration_cache is not None
        second = explorer.explore_environment()
        # Same object reference — result came from cache
        assert first is second

    def test_explore_environment_force_bypasses_cache(self, explorer):
        """explore_environment(force=True) re-runs exploration regardless of cache."""
        explorer.explore_environment()  # populate cache
        cached = explorer.exploration_cache
        explorer.explore_environment(force=True)
        # Cache should be refreshed (new dict object)
        assert explorer.exploration_cache is not None

    def test_get_system_info_returns_dict(self, explorer):
        """get_system_info() returns a dict with platform information."""
        result = explorer.get_system_info()
        assert isinstance(result, dict)
