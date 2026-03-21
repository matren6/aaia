"""
Unit tests for EventBus (packages/modules/bus.py)
"""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_event_bus_publish_subscribe():
    from modules.bus import EventBus, EventType, Event
    bus = EventBus()

    seen = {}
    def handler(event):
        seen['last'] = event

    bus.subscribe(EventType.SYSTEM_STARTUP, handler)
    evt = Event(EventType.SYSTEM_STARTUP, {'a':1}, source='test')
    bus.publish(evt)

    assert 'last' in seen
    history = bus.get_history()
    assert len(history) >= 1

    bus.unsubscribe(EventType.SYSTEM_STARTUP, handler)
    assert bus.get_handler_count(EventType.SYSTEM_STARTUP) == 0
