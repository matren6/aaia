"""
Unit tests for ModelRouter (packages/modules/router.py)
"""
import sys
import types
import pytest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).parent.parent))


class FakeProvider:
    def __init__(self, name='ollama'):
        self.name = name
        self.config = Mock()
        self.config.default_model = 'phi3'
    def generate(self, prompt, system_prompt=None, **kwargs):
        class R: pass
        r = R()
        r.content = "ok"
        r.provider = self.name
        r.model = self.config.default_model
        r.cost = 0.0
        r.tokens_used = 10
        r.timestamp = None
        return r
    def select_optimal_model(self, task_type, complexity, max_cost):
        return 'phi3'


class FakeProviderFactory:
    def __init__(self, cfg=None):
        self._providers = {'ollama': FakeProvider('ollama'), 'openai': FakeProvider('openai')}
    def list_available_providers(self):
        return list(self._providers.keys())
    def get_provider(self, name):
        return self._providers.get(name, FakeProvider(name))


@pytest.fixture(autouse=True)
def inject_provider_factory(monkeypatch):
    mod = types.ModuleType('modules.llm.provider_factory')
    mod.ProviderFactory = FakeProviderFactory
    monkeypatch.setitem(sys.modules, 'modules.llm.provider_factory', mod)
    yield


def make_config():
    cfg = Mock()
    llm = Mock()
    llm.default_provider = 'ollama'
    llm.fallback_provider = None
    cfg.llm = llm
    return cfg


def test_initialization():
    from modules.router import ModelRouter
    mm = Mock()
    cfg = make_config()
    mr = ModelRouter(economic_manager=mm, event_bus=Mock(), prompt_manager=Mock(), config=cfg)
    assert mr is not None


def test_select_provider_returns_string():
    from modules.router import ModelRouter
    mm = Mock()
    cfg = make_config()
    mr = ModelRouter(economic_manager=mm, event_bus=Mock(), prompt_manager=Mock(), config=cfg)
    p = mr.select_provider('general', 'low')
    assert isinstance(p, str)


def test_select_provider_prefers_explicit_override():
    from modules.router import ModelRouter
    mm = Mock()
    cfg = make_config()
    mr = ModelRouter(economic_manager=mm, event_bus=Mock(), prompt_manager=Mock(), config=cfg)
    p = mr.select_provider('general', 'low', preferred_provider='openai')
    assert p == 'openai'


def test_select_provider_falls_back_when_marginal_fails():
    from modules.router import ModelRouter
    mm = Mock()
    cfg = make_config()
    bad_marginal = Mock()
    bad_marginal.analyze.side_effect = Exception('fail')
    mr = ModelRouter(economic_manager=mm, event_bus=Mock(), prompt_manager=Mock(), config=cfg, marginal_analyzer=bad_marginal)
    p = mr.select_provider('coding', 'high')
    assert isinstance(p, str)


def test_get_prompt_preferences_returns_none_without_pm():
    from modules.router import ModelRouter
    mm = Mock()
    cfg = make_config()
    mr = ModelRouter(economic_manager=mm, event_bus=Mock(), prompt_manager=None, config=cfg)
    prefs = mr._get_prompt_preferences('general')
    assert prefs is None


def test_route_request_returns_provider():
    from modules.router import ModelRouter
    mm = Mock()
    cfg = make_config()
    mr = ModelRouter(economic_manager=mm, event_bus=Mock(), prompt_manager=Mock(), config=cfg)
    provider = mr.route_request('general', 'low')
    assert hasattr(provider, 'generate')


def test_provider_health_updates_on_success_and_failure():
    from modules.router import ModelRouter
    mm = Mock()
    cfg = make_config()
    mr = ModelRouter(economic_manager=mm, event_bus=Mock(), prompt_manager=Mock(), config=cfg)
    mr._update_provider_health('ollama', True)
    health = mr.get_provider_health('ollama')
    assert health['successful_requests'] == 1
    mr._update_provider_health('ollama', False, error='err')
    health2 = mr.get_provider_health('ollama')
    assert health2['failed_requests'] == 1


def test_call_model_prepends_context_when_builder_set():
    """call_model() calls context_builder.build() when context_builder is set."""
    from modules.router import ModelRouter
    mm = Mock()
    cfg = make_config()
    mr = ModelRouter(economic_manager=mm, event_bus=Mock(), prompt_manager=Mock(), config=cfg)
    mock_cb = Mock()
    mock_cb.build.return_value = "[Tier 1] Balance: $100"
    mr.context_builder = mock_cb
    mr.call_model("hello", system_prompt="base system", task_type="general")
    mock_cb.build.assert_called_once()


def test_call_model_silent_when_context_builder_raises():
    """call_model() proceeds normally if context_builder.build() raises."""
    from modules.router import ModelRouter
    mm = Mock()
    cfg = make_config()
    mr = ModelRouter(economic_manager=mm, event_bus=Mock(), prompt_manager=Mock(), config=cfg)
    mock_cb = Mock()
    mock_cb.build.side_effect = RuntimeError("context unavailable")
    mr.context_builder = mock_cb
    result = mr.call_model("hello", system_prompt="base", task_type="general")
    assert result is not None
