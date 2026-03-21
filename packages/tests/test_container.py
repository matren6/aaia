"""
Unit tests for Container (packages/modules/container.py)
"""
import sys
import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestContainer:

    @pytest.fixture
    def container(self):
        from modules.container import Container
        return Container()

    def test_register_factory_and_get_returns_instance(self, container):
        from modules.container import DependencyError
        # register a factory that returns a string
        container.register_factory("X", lambda c: "value")
        assert container.get("X") == "value"

    def test_singleton_returns_same_instance_twice(self, container):
        # factory returns a new dict each time unless singleton
        def factory(c):
            return {}
        container.register_factory("S", factory, singleton=True)
        a = container.get("S")
        b = container.get("S")
        assert a is b

    def test_get_unregistered_raises_dependency_error(self, container):
        from modules.container import DependencyError
        with pytest.raises(DependencyError):
            container.get("NotRegistered")

    def test_register_factory_overwrites_previous(self, container):
        container.register_factory("X", lambda c: "first")
        container.register_factory("X", lambda c: "second")
        assert container.get("X") == "second"

    def test_factory_receives_container_as_argument(self, container):
        seen = {}
        def factory(c):
            seen['is_container'] = hasattr(c, 'get')
            return 'ok'
        container.register_factory('Y', factory)
        result = container.get('Y')
        assert result == 'ok'
        assert seen.get('is_container') is True
