"""
Unit tests for ReflectionAnalyzer (packages/modules/reflection_analyzer.py)
Coverage target: 75%
"""
import sys
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestReflectionAnalyzer:
    """Unit tests for ReflectionAnalyzer."""

    @pytest.fixture
    def deps(self):
        return {
            'prompt_manager': Mock(),
            'router': Mock(),
            'scribe': Mock(),
            'event_bus': Mock()
        }

    @pytest.fixture
    def analyzer(self, deps):
        from modules.reflection_analyzer import ReflectionAnalyzer
        return ReflectionAnalyzer(
            prompt_manager=deps['prompt_manager'],
            router=deps['router'],
            scribe=deps['scribe'],
            event_bus=deps['event_bus']
        )

    def test_initialization(self, analyzer):
        """ReflectionAnalyzer initialises with all dependencies."""
        assert analyzer.prompt_manager is not None
        assert analyzer.router is not None
        assert analyzer.scribe is not None

    def test_summarize_profile(self, analyzer):
        """_summarize_profile() formats traits into readable text."""
        profile = {
            'communication_style': [
                {'name': 'directness', 'value': 'direct', 'confidence': 0.85}
            ],
            'decision_style': []
        }

        summary = analyzer._summarize_profile(profile)

        assert 'Communication Style' in summary
        assert 'direct' in summary
        assert '85%' in summary

    def test_summarize_interactions(self, analyzer):
        """_summarize_interactions() includes intent types."""
        interactions = [
            {'input': 'show status', 'intent': 'query', 'success': True},
            {'input': 'create tool', 'intent': 'creation', 'success': True},
        ]

        summary = analyzer._summarize_interactions(interactions)

        assert 'query' in summary.lower()
        assert 'creation' in summary.lower()
