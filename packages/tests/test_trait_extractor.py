"""
Unit tests for TraitExtractor and AutonomousTraitLearning
(packages/modules/trait_extractor.py)
Coverage target: 75%
"""
import sys
import json
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestTraitExtractor:
    """Unit tests for TraitExtractor."""

    @pytest.fixture
    def deps(self):
        return {
            'prompt_manager': Mock(),
            'router': Mock(),
            'scribe': Mock(),
            'event_bus': Mock()
        }

    @pytest.fixture
    def extractor(self, deps):
        from modules.trait_extractor import TraitExtractor
        return TraitExtractor(
            prompt_manager=deps['prompt_manager'],
            router=deps['router'],
            scribe=deps['scribe'],
            event_bus=deps['event_bus']
        )

    def test_initialization(self, extractor):
        """TraitExtractor initialises with all dependencies."""
        assert extractor.prompt_manager is not None
        assert extractor.router is not None
        assert extractor.scribe is not None
        assert len(extractor.categories) == 10

    def test_extract_from_interaction(self, extractor, deps):
        """extract_from_interaction() returns a list of trait dicts."""
        interaction = {
            'input': 'show me the status',
            'response': 'System is healthy',
            'intent': 'query',
            'success': True
        }
        deps['prompt_manager'].get_prompt.return_value = {'prompt': 'Test prompt'}
        deps['router'].route_request.return_value = ('model', 'cost')
        deps['router'].call_model.return_value = json.dumps([{
            'category': 'communication_style',
            'name': 'directness',
            'value': 'direct',
            'confidence': 0.85,
            'evidence': 'User prefers short responses'
        }])

        traits = extractor.extract_from_interaction(interaction, {})

        assert len(traits) > 0
        assert traits[0]['category'] == 'communication_style'

    def test_parse_extracted_traits(self, extractor):
        """_parse_extracted_traits() parses JSON into trait list."""
        analysis = json.dumps([{
            'category': 'decision_style',
            'name': 'analytical',
            'value': 'data-driven',
            'confidence': 0.9,
            'evidence': 'User asks for metrics'
        }])

        traits = extractor._parse_extracted_traits(analysis)

        assert len(traits) == 1
        assert traits[0]['name'] == 'analytical'

    def test_detect_trait_changes(self, extractor):
        """detect_trait_changes() finds updated traits."""
        old = {'communication_style': {
            'directness': {'value': 'verbose', 'confidence': 0.7}
        }}
        new = {'communication_style': {
            'directness': {'value': 'direct', 'confidence': 0.85}
        }}

        changes = extractor.detect_trait_changes(old, new)

        assert len(changes) == 1
        assert changes[0]['change_type'] == 'updated'


class TestAutonomousTraitLearning:
    """Unit tests for AutonomousTraitLearning."""

    @pytest.fixture
    def learning(self):
        from modules.trait_extractor import AutonomousTraitLearning
        return AutonomousTraitLearning(
            master_model_manager=Mock(),
            trait_extractor=Mock(),
            scribe=Mock(),
            event_bus=Mock()
        )

    def test_initialization(self, learning):
        """AutonomousTraitLearning initialises with all dependencies."""
        assert learning.master_model is not None
        assert learning.trait_extractor is not None
        assert learning.scribe is not None
