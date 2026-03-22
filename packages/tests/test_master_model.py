"""
Unit tests for MasterModelManager (packages/modules/master_model.py)
"""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def db_manager(test_db):
    from modules.database_manager import get_database_manager
    return get_database_manager(test_db)


@pytest.fixture
def master_model(mock_scribe, mock_router, mock_prompt_manager, db_manager):
    from modules.master_model import MasterModelManager
    return MasterModelManager(
        scribe=mock_scribe,
        database_manager=db_manager,
        prompt_manager=mock_prompt_manager,
        router=mock_router
    )


def test_initialization(master_model):
    """MasterModelManager initialises without error."""
    assert master_model is not None


def test_record_interaction_returns_id(master_model):
    """record_interaction() persists a row and returns an integer id."""
    result = master_model.record_interaction('test input', 'test response', 'test_intent', True)
    assert isinstance(result, int)


def test_get_master_profile_returns_dict(master_model):
    """get_master_profile() returns a dict (empty profile on fresh DB)."""
    profile = master_model.get_master_profile()
    assert isinstance(profile, dict)


def test_update_master_trait_creates_trait(master_model):
    """update_master_trait() inserts a new trait and returns True."""
    ok = master_model.update_master_trait('values', 'directness', 'high', 'evidence', confidence=0.7)
    assert ok is True


def test_get_trait_returns_inserted_trait(master_model):
    """get_trait() retrieves a trait that was just inserted."""
    master_model.update_master_trait('communication_style', 'brevity', 'concise', 'evidence', 0.8)
    trait = master_model.get_trait('communication_style', 'brevity')
    assert trait is not None
    assert trait['value'] == 'concise'


def test_update_trait_twice_updates_value(master_model):
    """Calling update_master_trait() twice on same trait updates the value."""
    master_model.update_master_trait('values', 'test_trait', 'v1', 'e1', confidence=0.5)
    master_model.update_master_trait('values', 'test_trait', 'v2', 'e2', confidence=0.8)
    trait = master_model.get_trait('values', 'test_trait')
    assert trait is not None
    assert trait['value'] == 'v2'


def test_get_recent_interactions_returns_list(master_model):
    """get_recent_interactions() returns a list including recorded interactions."""
    master_model.record_interaction('hello', 'hi', 'greeting', True)
    result = master_model.get_recent_interactions(days=7)
    assert isinstance(result, list)
    assert len(result) >= 1


def test_update_trait_forwards_to_vector_memory(mock_scribe, mock_router,
                                                mock_prompt_manager, test_db):
    """update_master_trait() calls vector_memory.index_trait() when vm is set."""
    from modules.master_model import MasterModelManager
    from modules.database_manager import get_database_manager
    from unittest.mock import Mock
    db = get_database_manager(test_db)
    mm = MasterModelManager(scribe=mock_scribe, database_manager=db,
                             prompt_manager=mock_prompt_manager, router=mock_router)
    mock_vm = Mock()
    mm.vector_memory = mock_vm
    mm.update_master_trait('values', 'directness', 'high', 'evidence', 0.7)
    mock_vm.index_trait.assert_called_once()


def test_update_trait_silent_when_vector_memory_raises(mock_scribe, mock_router,
                                                        mock_prompt_manager, test_db):
    """update_master_trait() does not raise if vector_memory.index_trait() fails."""
    from modules.master_model import MasterModelManager
    from modules.database_manager import get_database_manager
    from unittest.mock import Mock
    db = get_database_manager(test_db)
    mm = MasterModelManager(scribe=mock_scribe, database_manager=db,
                             prompt_manager=mock_prompt_manager, router=mock_router)
    mock_vm = Mock()
    mock_vm.index_trait.side_effect = RuntimeError('chroma down')
    mm.vector_memory = mock_vm
    mm.update_master_trait('values', 'test', 'val', 'e', 0.5)  # must not raise

