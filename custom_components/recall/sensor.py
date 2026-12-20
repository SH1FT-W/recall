"""Sensor „Gemerkte Zustände“: Anzahl + alles Gemerkte als Attribute (für Bedingungen, Vorlagen, Dashboards)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, NAME
from .manager import RecallConfigEntry, RecallManager

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: RecallConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([SavedStatesSensor(entry.runtime_data)])


class SavedStatesSensor(SensorEntity):
    """Anzahl gemerkter Entitäten über alle Slots."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "saved_states"
    # Attribute können groß werden und ändern sich oft – nicht in die Datenbank.
    _unrecorded_attributes = frozenset({"slots"})

    def __init__(self, manager: RecallManager) -> None:
        self._manager = manager
        self._attr_unique_id = f"{manager.entry.entry_id}_saved_states"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, manager.entry.entry_id)},
            name=NAME,
            manufacturer="SH1FT-W",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._manager.async_add_listener(self.async_write_ha_state))

    @property
    def native_value(self) -> int:
        return self._manager.count

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"slots": self._manager.overview()}
