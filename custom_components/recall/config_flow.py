"""Einrichtung mit einem Klick (nur ein Eintrag) und „Konfigurieren“: Standardwerte + gemerkte Zustände."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigEntryState, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import ATTR_DEVICE_CLASS
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers.selector import (
    BooleanSelector,
    DurationSelector,
    DurationSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .compare import describe
from .const import (
    DEFAULT_FORGET,
    DEFAULT_ONLY_IF_UNCHANGED,
    DEFAULT_SETTLE_MAX,
    DEFAULT_SETTLE_QUIET,
    DEFAULT_SETTLE_WAIT,
    DEFAULT_TOLERANCE,
    DOMAIN,
    NAME,
    OPT_EXPIRES_AFTER,
    OPT_FORGET,
    OPT_ONLY_IF_UNCHANGED,
    OPT_SETTLE_MAX,
    OPT_SETTLE_QUIET,
    OPT_SETTLE_WAIT,
    OPT_TOLERANCE,
    REASON_HANDED_OVER,
    SECTION_DETECTION,
    SECTION_EXPIRY,
    SECTION_RESTORE,
)
from .manager import Snapshot

CONF_SLOTS = "slots"

# Short date + time in the options overview, by the language of the installation (hass.config.language).
# Month names are spelled out for English only, so the result never depends on the system locale.
_TIME_FORMATS = {
    "de": "%d.%m. %H:%M",
    "fr": "%d/%m %H:%M",
    "es": "%d/%m %H:%M",
    "it": "%d/%m %H:%M",
    "nl": "%d-%m %H:%M",
}
_FALLBACK_TIME_FORMAT = "%Y-%m-%d %H:%M"
_MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def short_time(value: datetime, language: str) -> str:
    """Local date and time in the usual short form of `language` (e.g. `de`, `en`, `en-GB`), 24 h."""
    local = dt_util.as_local(value)
    lang, _, region = language.lower().replace("_", "-").partition("-")
    if lang == "en":
        month = _MONTHS_EN[local.month - 1]
        if region in ("", "us"):
            return f"{month} {local.day}, {local:%H:%M}"
        return f"{local.day} {month} {local:%H:%M}"
    return local.strftime(_TIME_FORMATS.get(lang, _FALLBACK_TIME_FORMAT))


def _number(minimum: float, maximum: float, step: float, unit: str) -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(min=minimum, max=maximum, step=step, unit_of_measurement=unit, mode=NumberSelectorMode.BOX)
    )


def _settings_schema(options: dict[str, Any]) -> vol.Schema:
    restore = options.get(SECTION_RESTORE, {})
    detection = options.get(SECTION_DETECTION, {})
    expiry = options.get(SECTION_EXPIRY, {})
    expires = expiry.get(OPT_EXPIRES_AFTER)
    return vol.Schema(
        {
            vol.Required(SECTION_RESTORE): section(
                vol.Schema(
                    {
                        vol.Required(
                            OPT_ONLY_IF_UNCHANGED,
                            default=restore.get(OPT_ONLY_IF_UNCHANGED, DEFAULT_ONLY_IF_UNCHANGED),
                        ): BooleanSelector(),
                        vol.Required(OPT_FORGET, default=restore.get(OPT_FORGET, DEFAULT_FORGET)): BooleanSelector(),
                    }
                ),
                {"collapsed": False},
            ),
            vol.Required(SECTION_DETECTION): section(
                vol.Schema(
                    {
                        vol.Required(OPT_TOLERANCE, default=detection.get(OPT_TOLERANCE, DEFAULT_TOLERANCE)): _number(
                            0, 50, 1, "%"
                        ),
                        vol.Required(
                            OPT_SETTLE_QUIET, default=detection.get(OPT_SETTLE_QUIET, DEFAULT_SETTLE_QUIET)
                        ): _number(3, 300, 1, "s"),
                        vol.Required(
                            OPT_SETTLE_WAIT, default=detection.get(OPT_SETTLE_WAIT, DEFAULT_SETTLE_WAIT)
                        ): _number(5, 600, 5, "s"),
                        vol.Required(
                            OPT_SETTLE_MAX, default=detection.get(OPT_SETTLE_MAX, DEFAULT_SETTLE_MAX)
                        ): _number(1, 120, 1, "min"),
                    }
                ),
                {"collapsed": True},
            ),
            vol.Required(SECTION_EXPIRY): section(
                vol.Schema(
                    {
                        vol.Optional(
                            OPT_EXPIRES_AFTER, description={"suggested_value": expires} if expires else None
                        ): DurationSelector(DurationSelectorConfig(enable_day=True)),
                    }
                ),
                {"collapsed": False},
            ),
        }
    )


def _translated(snap: Snapshot, attributes: Mapping[str, Any], texts: dict[str, str]) -> str | None:
    """Saved state in the words Home Assistant uses itself ("Ein · 80 %"); without a translation the raw state."""
    prefix = f"component.{snap.domain}.entity_component"
    state = snap.saved["state"]
    word = texts.get(f"{prefix}.{attributes.get(ATTR_DEVICE_CLASS)}.state.{state}") or texts.get(
        f"{prefix}._.state.{state}"
    )
    tilt = texts.get(f"{prefix}._.state_attributes.current_tilt_position.name", "tilt")
    return describe(snap.domain, snap.saved, state_text=word, tilt_text=tilt)


class RecallConfigFlow(ConfigFlow, domain=DOMAIN):
    """Kein Formular nötig – Recall braucht keine Zugangsdaten."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> RecallOptionsFlow:
        return RecallOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title=NAME, data={})
        return self.async_show_form(step_id="user")


class RecallOptionsFlow(OptionsFlow):
    """Menü: Standardwerte oder gemerkte Zustände ansehen und vergessen."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=["settings", "saved"])

    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            expiry = user_input.get(SECTION_EXPIRY) or {}
            if not any((expiry.get(OPT_EXPIRES_AFTER) or {}).values()):
                user_input = {**user_input, SECTION_EXPIRY: {}}  # 0 = aus
            return self.async_create_entry(data=user_input)
        return self.async_show_form(step_id="settings", data_schema=_settings_schema(dict(self.config_entry.options)))

    async def async_step_saved(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self.config_entry
        if entry.state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")
        manager = entry.runtime_data
        if user_input is not None:
            for slot in user_input.get(CONF_SLOTS, []):
                manager.async_forget(slot, None)
            return self.async_create_entry(data=dict(entry.options))
        if not manager.slots:
            return self.async_abort(reason="nothing_saved")
        options: list[SelectOptionDict] = []
        lines: list[str] = []
        language = self.hass.config.language
        domains = {snap.domain for snaps in manager.slots.values() for snap in snaps.values()}
        texts = await async_get_translations(self.hass, language, "entity_component", domains)
        for slot, snaps in sorted(manager.slots.items()):
            names = []
            for entity_id, snap in snaps.items():
                state = self.hass.states.get(entity_id)
                name = state.name if state else entity_id
                reason = manager.manual_reason(snap)
                mark = ""
                if reason and reason[0] == REASON_HANDED_OVER:
                    mark = f" ↪ {reason[1]}"
                elif reason:
                    mark = " ✋"
                expiry = f" ⏳ {short_time(snap.expires_at, language)}" if snap.expires_at else ""
                names.append(f"  - {name}: {_translated(snap, state.attributes if state else {}, texts)}{expiry}{mark}")
            options.append(SelectOptionDict(value=slot, label=f"{slot} ({len(snaps)})"))
            since = short_time(min(snap.saved_at for snap in snaps.values()), language)
            lines.append(f"- **{slot}** ({since})\n" + "\n".join(names))
        return self.async_show_form(
            step_id="saved",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_SLOTS, default=[]): SelectSelector(
                        SelectSelectorConfig(options=options, multiple=True, mode=SelectSelectorMode.LIST)
                    )
                }
            ),
            description_placeholders={"overview": "\n".join(lines)},
        )
