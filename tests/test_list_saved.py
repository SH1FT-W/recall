"""Action recall.list_saved: everything remembered as response data, optionally filtered."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
import pytest

from common import COVER, LIGHT, FakeHome, automation, call, wait
from custom_components.recall.const import DOMAIN


async def test_list_all_like_sensor(hass: HomeAssistant, home: FakeHome, setup, freezer) -> None:
    await automation(hass, 40, slot="apple_tv")
    await wait(hass, freezer, 16)
    home.cover(70)
    await call(hass, "save", entity_id=LIGHT, slot="licht", expires_after={"hours": 1})

    result = await call(hass, "list_saved")
    assert result["count"] == 2
    assert list(result["slots"]) == ["apple_tv", "licht"]
    cover = result["slots"]["apple_tv"][COVER]
    assert cover["saved"] == "100 %" and cover["expected"] == "40 %"
    assert cover["changed_manually"] is True and cover["changed_by"] == "device"
    assert result["slots"]["licht"][LIGHT]["expires_at"]
    # Same data as the sensor attribute
    assert result["slots"] == hass.states.get("sensor.recall_saved_states").attributes["slots"]


async def test_list_filtered(hass: HomeAssistant, home: FakeHome, setup) -> None:
    await call(hass, "save", entity_id=[COVER, LIGHT], slot="a")
    await call(hass, "save", entity_id=LIGHT, slot="b")

    assert (await call(hass, "list_saved", slot=" b "))["slots"].keys() == {"b"}
    by_entity = await call(hass, "list_saved", entity_id=COVER)
    assert by_entity == {"slots": {"a": {COVER: by_entity["slots"]["a"][COVER]}}, "count": 1}
    both = await call(hass, "list_saved", slot="b", entity_id=COVER)
    assert both == {"slots": {}, "count": 0}
    assert await call(hass, "list_saved", slot="unknown") == {"slots": {}, "count": 0}


async def test_list_needs_response_and_entry(hass: HomeAssistant, home: FakeHome, setup) -> None:
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "list_saved", {}, blocking=True)
    await hass.config_entries.async_unload(setup.entry_id)
    with pytest.raises(ServiceValidationError):
        await call(hass, "list_saved")
