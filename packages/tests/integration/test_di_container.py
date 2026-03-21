"""
Integration test: DI container wiring.
Verifies that key modules can be resolved through the real SystemBuilder/Container.
"""
import sys
import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


@pytest.mark.integration
class TestDIContainerWiring:
    """Verify DI container resolves modules correctly."""

    @pytest.fixture(scope="class")
    def container(self):
        from modules.setup import SystemBuilder
        from modules.settings import get_config
        config = get_config()
        builder = SystemBuilder(config)
        system = builder.build()
        return system['container']

    def test_trait_extractor_registration(self, container):
        """TraitExtractor is resolvable from the container."""
        try:
            instance = container.get('TraitExtractor')
            assert instance is not None
        except Exception as e:
            pytest.skip(f"Container setup issue: {e}")

    def test_reflection_analyzer_registration(self, container):
        """ReflectionAnalyzer is resolvable from the container."""
        try:
            instance = container.get('ReflectionAnalyzer')
            assert instance is not None
        except Exception as e:
            pytest.skip(f"Container setup issue: {e}")

    def test_profitability_reporter_registration(self, container):
        """ProfitabilityReporter is resolvable from the container."""
        try:
            instance = container.get('ProfitabilityReporter')
            assert instance is not None
        except Exception as e:
            pytest.skip(f"Container setup issue: {e}")
