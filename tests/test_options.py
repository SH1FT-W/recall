"""Konfigurieren: Standardwerte (ohne Neustart wirksam) und gemerkte Zustände vergessen."""

from __future__ import annotations

from datetime import datetime, timedelta
import re
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from common import COVER, LIGHT, FakeHome, automation, call, wait
from custom_components.recall.config_flow import short_time
from custom_components.recall.const import STORAGE_KEY
from custom_components.recall.settings import Settings

SETTINGS = {
    "restore": {"only_if_unchanged": False, "forget": False},
    "detection": {"tolerance": 10, "settle_quiet": 5, "settle_wait": 20, "settle_max": 2},
    "expiry": {"expires_after": {"hours": 2, "minutes": 0, "seconds": 0}},
}


async def configure(hass: HomeAssistant, entry: MockConfigEntry, data: dict[str, Any]) -> dict[str, Any]:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["settings", "saved"]
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "settings"})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "settings"
    result = await hass.config_entries.options.async_configure(result["flow_id"], data)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    return result


def test_defaults_from_const() -> None:
    settings = Settings.from_options({})
    assert settings == Settings()
    assert settings.only_if_unchanged and settings.forget and settings.tolerance == 3
    assert settings.settle_quiet == timedelta(seconds=15) and settings.settle_max == timedelta(minutes=10)
    assert settings.expires_after is None
    assert Settings.from_options({"expiry": {"expires_after": "kaputt"}}).expires_after is None
    assert Settings.from_options({"expiry": {"expires_after": {"minutes": 0}}}).expires_after is None


async def test_settings_apply_without_restart(hass: HomeAssistant, home: FakeHome, setup, freezer) -> None:
    await configure(hass, setup, SETTINGS)
    manager = setup.runtime_data
    assert manager.settings.tolerance == 10 and manager.settings.expires_after == timedelta(hours=2)

    await automation(hass, 40)
    snap = manager.get("default", COVER)
    assert snap.tolerance == 10
    assert snap.expires_at - snap.saved_at == timedelta(hours=2)
    await wait(hass, freezer, 6)  # Ruhezeit 5 s statt 15 s
    assert snap.settled
    home.cover(70)
    await hass.async_block_till_done()
    # Handeingriff ignorieren + nicht vergessen kommen aus den Optionen
    result = await call(hass, "restore")
    assert result["restored"] == [COVER]
    assert manager.get("default", COVER) is not None
    # Aktion überschreibt die Optionen; 0 = nie verfallen
    result = await call(hass, "save", entity_id=LIGHT, slot="x", expires_after=0, tolerance=1)
    light = manager.get("x", LIGHT)
    assert light.expires_at is None and light.tolerance == 1


async def test_settings_form_keeps_values(hass: HomeAssistant, home: FakeHome, setup) -> None:
    await configure(hass, setup, SETTINGS)
    assert setup.options["expiry"]["expires_after"]["hours"] == 2
    off = {**SETTINGS, "expiry": {"expires_after": {"hours": 0, "minutes": 0, "seconds": 0}}}
    await configure(hass, setup, off)
    assert setup.options["expiry"] == {}
    assert setup.runtime_data.settings.expires_after is None
    await configure(hass, setup, {**SETTINGS, "expiry": {}})
    assert setup.runtime_data.settings.settle_wait == timedelta(seconds=20)


async def test_settle_wait_option(hass: HomeAssistant, home: FakeHome, setup, freezer) -> None:
    await configure(hass, setup, SETTINGS)
    await call(hass, "save", entity_id=COVER)
    await wait(hass, freezer, 21)
    assert setup.runtime_data.get("default", COVER).settled


async def test_saved_states_forget(hass: HomeAssistant, home: FakeHome, setup, freezer) -> None:
    result = await hass.config_entries.options.async_init(setup.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "saved"})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "nothing_saved"

    await automation(hass, 40, slot="apple_tv")
    await wait(hass, freezer, 16)
    home.cover(70)
    await call(hass, "save", entity_id=LIGHT, slot="licht")
    result = await hass.config_entries.options.async_init(setup.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "saved"})
    assert result["type"] is FlowResultType.FORM
    overview = result["description_placeholders"]["overview"]
    assert re.search(r"- \*\*apple_tv\*\* \([^)]+\)\n  - jalousie: 100 % ✋", overview)
    assert re.search(r"- \*\*licht\*\* \([^)]+\)\n  - spots: Off", overview)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"slots": ["apple_tv"]})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert list(setup.runtime_data.slots) == ["licht"]


async def test_saved_states_not_loaded(hass: HomeAssistant, home: FakeHome, setup) -> None:
    await hass.config_entries.async_unload(setup.entry_id)
    result = await hass.config_entries.options.async_init(setup.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "saved"})
    assert result["reason"] == "not_loaded"


async def test_entity_without_state_in_overview(hass: HomeAssistant, home: FakeHome, setup) -> None:
    await call(hass, "save", entity_id=COVER, slot="weg")
    hass.states.async_remove(COVER)
    result = await hass.config_entries.options.async_init(setup.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "saved"})
    assert COVER in result["description_placeholders"]["overview"]


async def test_settings_change_writes_nothing(
    hass: HomeAssistant, home: FakeHome, setup, freezer, hass_storage: dict[str, Any]
) -> None:
    """Optionen ändern nur Vorgaben, nicht das Gemerkte: kein Schreibvorgang in .storage."""
    await call(hass, "save", entity_id=COVER)
    await wait(hass, freezer, 10)
    hass_storage.pop(STORAGE_KEY)
    await configure(hass, setup, SETTINGS)
    await wait(hass, freezer, 10)
    assert STORAGE_KEY not in hass_storage
    assert setup.runtime_data.settings.tolerance == 10


def test_short_time_by_language(hass: HomeAssistant) -> None:
    when = datetime(2026, 12, 3, 7, 5, tzinfo=dt_util.get_default_time_zone())
    assert short_time(when, "de") == "03.12. 07:05"
    assert short_time(when, "de-CH") == "03.12. 07:05"
    assert short_time(when, "en") == "Dec 3, 07:05"
    assert short_time(when, "en-GB") == "3 Dec 07:05"
    assert short_time(when, "fr") == "03/12 07:05"
    assert short_time(when, "es") == short_time(when, "it") == "03/12 07:05"
    assert short_time(when, "nl") == "03-12 07:05"
    assert short_time(when, "pt-BR") == "2026-12-03 07:05"


async def test_overview_time_follows_language(hass: HomeAssistant, home: FakeHome, setup, freezer) -> None:
    freezer.move_to(datetime(2026, 12, 3, 7, 5, tzinfo=dt_util.get_default_time_zone()))
    await call(hass, "save", entity_id=LIGHT, slot="licht", expires_after={"hours": 2})

    async def overview() -> str:
        result = await hass.config_entries.options.async_init(setup.entry_id)
        result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "saved"})
        text: str = result["description_placeholders"]["overview"]
        hass.config_entries.options.async_abort(result["flow_id"])
        return text

    hass.config.language = "en"
    assert "⏳ Dec 3, 09:05" in await overview()
    hass.config.language = "de"
    assert "⏳ 03.12. 09:05" in await overview()


async def test_overview_speaks_the_language_of_home_assistant(
    hass: HomeAssistant, home: FakeHome, setup, freezer
) -> None:
    """States and "tilt" in Home Assistant's own words, the oldest save time next to the slot; unknown words stay."""
    freezer.move_to(datetime(2026, 12, 3, 7, 5, tzinfo=dt_util.get_default_time_zone()))
    hass.states.async_set(COVER, "open", {"current_position": 70, "current_tilt_position": 30})
    hass.states.async_set("binary_sensor.fenster", "on", {"device_class": "window"})
    hass.states.async_set("binary_sensor.irgendwas", "on")
    hass.states.async_set("climate.bad", "eco_plus", {"temperature": 21})
    await call(hass, "save", entity_id=[COVER, "binary_sensor.fenster", "climate.bad"], slot="bad")
    freezer.tick(3600)
    await call(hass, "save", entity_id="binary_sensor.irgendwas", slot="bad")
    hass.config.language = "de"
    result = await hass.config_entries.options.async_init(setup.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "saved"})
    text = result["description_placeholders"]["overview"]
    assert text.startswith("- **bad** (03.12. 07:05)\n")
    assert "70 % · Kippstellung 30 %" in text
    assert "fenster: Geöffnet" in text and "irgendwas: Ein" in text
    assert "bad: eco_plus · 21 °" in text
    # Templates and automations keep the untranslated text
    assert setup.runtime_data.overview()["bad"][COVER]["saved"] == "70 % · tilt 30 %"
