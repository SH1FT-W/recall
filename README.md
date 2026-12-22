<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/readme-title-dark.webp" />
  <img src="docs/images/readme-title-light.webp" alt="Recall: remembers a state and restores it later. Named slots. Survives restarts. Respects manual changes." />
</picture>

[![Version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSH1FT-W%2Frecall%2Fmain%2Fcustom_components%2Frecall%2Fmanifest.json&query=%24.version&label=version&style=flat-square&color=FF7A45&labelColor=111111)](https://github.com/SH1FT-W/recall/releases/latest)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.9%2B-FF7A45?style=flat-square&labelColor=111111&logo=homeassistant&logoColor=white)](https://www.home-assistant.io)
[![Marketplace](https://img.shields.io/badge/Marketplace-default-FF7A45?style=flat-square&labelColor=111111)](https://hacs.xyz)

<a href="https://sh1ft-w.github.io/recall"><b>Website</b></a>&emsp;<a href="#get-started">Get started</a>&emsp;<a href="#actions">Actions</a>&emsp;<a href="#examples">Examples</a>&emsp;<a href="CHANGELOG.md">Changelog</a>

</div>

<br/>

Many automations change something for a while and put it back afterwards: lights for a movie, blinds for the sun, the thermostat while a window is open. Recall remembers the state and restores it later, **unless someone changed it by hand in the meantime.** Named slots keep two automations on the same device apart, and everything survives restarts. No more `input_boolean.*_controlled_by_automation` helpers.

Recall replaces [Saver](https://github.com/PiotrMachowski/Home-Assistant-custom-components-Saver) but is an independent project with no code from it. It is used every day with lights and blinds; climate, fans, media players and the other domains are covered by the automated tests only.

## What you get

What `recall.restore` does, depending on what happened since `recall.save`:

| Since `recall.save` | `recall.restore` |
|:--|:--|
| Nothing changed after the automation was done | restores |
| Changed by hand, in the UI or by another automation | skips, reason `manual` with what changed |
| Changed and then put back to what the automation left | restores |
| The device is moving right now | skips, reason `moving` |
| Another slot remembered exactly the expected state and moved it | hands over to that slot, nothing moves |
| The device is unavailable | skips and keeps it for a later try |
| `only_if_unchanged: false` | restores anyway |

**New in 26.12:** `recall.list_saved` returns everything remembered as response data, the integration speaks French, Dutch, Spanish and Italian too, and the list of remembered states shows dates the way your language writes them. Every change is in the [changelog](CHANGELOG.md) (German).

<a id="get-started"></a><a id="install"></a><a id="set-up"></a>
## Get started

[![Open in the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=SH1FT-W&repository=recall&category=integration)

1. **Install it.** Search for **Recall** under **Settings > Marketplace** (called HACS before Home Assistant 2026.11), download it and restart Home Assistant.
2. **Add it** under **Settings > Devices & services > Add integration > Recall**. No questions asked.

**Settings > Devices & services > Recall > Configure** holds the defaults (respect manual changes, forget afterwards, tolerance 3 %, calm time 15 s, expiry) and the list of remembered states: what each slot holds, since when, and whether someone changed it meanwhile. There you can forget slots without moving anything. Changes apply right away.

<details>
<summary>Install by hand</summary>

1. Download the [latest release](https://github.com/SH1FT-W/recall/releases/latest).
2. Copy `custom_components/recall` into `/config/custom_components/` and restart Home Assistant.

</details>

<a id="actions"></a>
## Actions

| Action | Does |
|:--|:--|
| `recall.save` | Remembers entities, devices, areas, floors or labels in a `slot`, with optional `expires_after`, `overwrite` and `tolerance`. |
| `recall.restore` | Puts the slot back and skips what was changed (see above). `forget` afterwards and a light `transition` are optional. |
| `recall.forget` | Drops a whole slot or single entities without moving anything. |
| `recall.create_scene` | Creates `scene.recall_<scene_id>` from a slot, like `scene.create`: dynamic until restart, the slot stays. |
| `recall.list_saved` | Returns every remembered entity per slot as response data, optionally only one `slot` or some entities. |
| Condition `recall.is_saved` | True when every target is remembered in the slot, with `unchanged: true` only if nobody changed it. |
| `sensor.recall_saved_states` | Number of remembered entities. Attribute `slots` shows saved, expected and `changed_by` per entity (not recorded). |

Every action returns what it did, and fires `recall_saved`, `recall_restored`, `recall_skipped` or `recall_forgotten` with `slot` and `entity_id`.

<details>
<summary>Fields and responses</summary>

**`recall.save`**

| Field | Default | |
|:--|:--|:--|
| target | | Entities, devices, areas, floors or labels |
| `slot` | `default` | Name of the memory slot |
| `expires_after` | setting | Forget automatically after this time; `0` = never |
| `overwrite` | `true` | `false` keeps a state already remembered in the slot (the *original* one) |
| `tolerance` | setting (3) | Percentage points position, tilt, brightness, fan speed or volume may drift before it counts as a manual change |

Response: `{slot, saved: [...], kept: [...], missing: [...]}`.

**`recall.restore`**

| Field | Default | |
|:--|:--|:--|
| `entity_id` (or `target`) | all of the slot | Restore only these entities (`target` with areas, devices or labels works in YAML) |
| `slot` | `default` | |
| `only_if_unchanged` | setting (on) | Skip entities changed by hand or by another automation |
| `forget` | setting (on) | Forget afterwards (also when skipped because of a manual change) |
| `transition` | | Light fade in seconds |

Response: `{slot, restored: [...], skipped: [{entity_id, reason, detail, changed_by}]}`. Reasons: `manual` (detail e.g. `current_position: 40 → 70`, `changed_by` = `user`, `automation`, `device`, `recall` or `unknown`), `moving`, `handed_over` (detail = the slot that took over), `unavailable`, `unsupported` (the domain has no `reproduce_state`) and `not_saved` (also for an empty slot; the detail names the slots that do hold something).

**`recall.forget`**: slot only removes the whole slot; `entity_id` or `target` only removes these entities in every slot. An unknown slot answers `skipped: [{slot, reason: not_saved}]`.

**`recall.create_scene`**

| Field | Default | |
|:--|:--|:--|
| `entity_id` (or `target`) | all of the slot | Only these entities |
| `slot` | `default` | |
| `scene_id` | slot name as a slug | Always prefixed with `recall_` (not doubled), e.g. `before_movie` becomes `scene.recall_before_movie` |

Response: `{slot, scene, entity_id: [...], skipped: [...]}`. The scene holds the remembered state with the attributes a restore would use and is not written to `scenes.yaml`; calling it again with the same `scene_id` replaces it. The `recall_` prefix keeps it apart from your own scenes and those of Hue & Co. Fails if nothing in the slot fits, if the `scene` integration is not loaded, or if a scene from `scenes.yaml` already uses that ID.

**`recall.list_saved`** (response only, call it with `response_variable`)

| Field | Default | |
|:--|:--|:--|
| `entity_id` (or `target`) | all | Only these entities |
| `slot` | all slots | Only this slot |

Response: `{slots: {<slot>: {<entity_id>: {...}}}, count}` with the same fields per entity as the sensor attribute `slots` below. Slots without a matching entity are left out.

```yaml
- action: recall.list_saved
  data:
    slot: apple_tv
  response_variable: saved
- if: "{{ saved.count > 0 }}"
  then:
    - action: persistent_notification.create
      data:
        message: "{{ saved.slots.apple_tv | list | join(', ') }} still waiting to be restored"
```

**Condition `recall.is_saved`**: a hand-over to another slot does not count as a change. Old-style `group.*` targets resolve to their members.

**Events**: `recall_skipped` carries `reason`, `detail` and `changed_by`; `recall_forgotten` carries `reason` (`action`, `restore`, `handed_over`, `expired`, `entity_removed`). Entities deleted from the entity registry are forgotten automatically.

**Sensor attribute `slots`**: per entity `saved_state`, `saved` (short, e.g. `70 % · tilt 30 %`), `saved_at`, `expires_at`, `settled`, `expected_state`, `expected`, `changed_manually`, `changed_by` (`unknown` if nobody could see it: Home Assistant was off or the device unreachable), `changed_at` and `handed_over_to`.

</details>

<a id="examples"></a>
## Examples

Blind half closed while the Apple TV plays, back when it stops, unless someone moved it:

```yaml
triggers:
  - trigger: state
    entity_id: media_player.apple_tv
    to: playing
    id: play
  - trigger: state
    entity_id: media_player.apple_tv
    to: "off"
    id: stop
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: play
        sequence:
          - action: recall.save
            target:
              entity_id: cover.living_room
            data:
              slot: apple_tv
              expires_after: "12:00:00"
          - action: cover.set_cover_position
            target:
              entity_id: cover.living_room
            data:
              position: 40
      - conditions:
          - condition: trigger
            id: stop
        sequence:
          - action: recall.restore
            data:
              slot: apple_tv
```

<details>
<summary>Tell me when it was left alone</summary>

```yaml
- action: recall.restore
  data:
    slot: apple_tv
  response_variable: recall
- if: "{{ recall.skipped | selectattr('reason', 'eq', 'manual') | list | count > 0 }}"
  then:
    - action: notify.mobile_app_phone
      data:
        message: "Blind left as it is, you moved it yourself."
```

</details>

<details>
<summary>Catch up when the device is back</summary>

A blind that was unavailable when the movie ended stays remembered. This restores it as soon as it reports again, but only while the Apple TV is off:

```yaml
triggers:
  - trigger: state
    entity_id: cover.living_room
    from: unavailable
conditions:
  - condition: state
    entity_id: media_player.apple_tv
    state: "off"
  - condition: recall.is_saved
    target:
      entity_id: cover.living_room
    options:
      slot: apple_tv
actions:
  - action: recall.restore
    data:
      slot: apple_tv
      entity_id: cover.living_room
```

</details>

<details>
<summary>Wall switch: always restore, with a fade</summary>

Here the switch is the user's intent, so restore regardless:

```yaml
- action: recall.restore
  data:
    slot: wall_switch
    only_if_unchanged: false
    transition: 3
```

</details>

<details>
<summary>Only if nobody touched it, as a condition</summary>

```yaml
conditions:
  - condition: recall.is_saved
    target:
      entity_id: cover.living_room
    options:
      slot: apple_tv
      unchanged: true
```

</details>

<details>
<summary>Two slots on the same blind</summary>

The PS5 remembers the blind at 70 % in `ps5` and moves it to 50 %. Then the Apple TV remembers those 50 % in `apple_tv` and moves it to 40 %. If the PS5 is switched off first, the blind is not where `ps5` expected it, but only because `apple_tv` remembered exactly that state. That is not a manual change: Recall hands over. `apple_tv` now remembers 70 %, nothing moves, `ps5` is forgotten. Switching off the Apple TV then goes back to 70 %. The other order goes back step by step. Works with any number of slots in any order.

</details>

<a id="from-saver"></a><a id="migrating-from-saver"></a>
## From Saver

| Saver | Recall |
|:--|:--|
| `saver.save_state` | `recall.save` (+ `slot`) |
| `saver.restore_state` | `recall.restore` (+ `slot`) |
| `delete_after_run: false` | `forget: false` |
| `saver.delete` | `recall.forget` |
| "controlled by automation" helper + condition | not needed, `only_if_unchanged` is the default |
| `saver_entity()` in templates | sensor attribute `slots`, `recall.list_saved` or condition `recall.is_saved` |
| `saver.set_variable` / `saver_variable()` | not part of Recall, use an `input_text` or `input_datetime` helper |

States remembered by Saver are not taken over: switch automations at a moment nothing is waiting to be restored. While Saver is still set up, Recall shows a repair notice as a reminder.

<details>
<summary>Before and after</summary>

```yaml
# Saver
- action: saver.save_state
  data:
    entity_id: [cover.living_room]
- action: cover.set_cover_position
  target: {entity_id: cover.living_room}
  data: {position: 40}
- action: input_boolean.turn_on
  target: {entity_id: input_boolean.blind_controlled_by_tv}
# later
- if:
    - condition: state
      entity_id: input_boolean.blind_controlled_by_tv
      state: "on"
  then:
    - action: saver.restore_state
      data:
        entity_id: [cover.living_room]
    - action: input_boolean.turn_off
      target: {entity_id: input_boolean.blind_controlled_by_tv}
```

```yaml
# Recall
- action: recall.save
  target: {entity_id: cover.living_room}
  data: {slot: tv}
- action: cover.set_cover_position
  target: {entity_id: cover.living_room}
  data: {position: 40}
# later
- action: recall.restore
  data: {slot: tv}
```

</details>

## Good to know

- **Buttons on the device itself** cannot be told apart from the device reporting its own travel. A change in the first seconds after `recall.save`, before the device is calm, is taken as the automation's target. Changes in the UI or by other automations are recognised at any time.
- **A later step in a new run** of the same automation (another trigger) counts as a manual change. Call `recall.save` with `overwrite: false` right before it to register it as the automation's own.
- **Saving an unavailable entity** is not possible (`missing` in the response). If none of the entities could be remembered, `recall.save` fails and the automation stops there; add `continue_on_error: true` to that step if the rest should run anyway.
- **Restarts:** remembered states, expected states and expiry survive a restart. Until a device has reported back, a restore skips it as `unavailable` and keeps its state (see the example "Catch up when the device is back").
- **Areas, devices and labels** include everything in them. Sensors and other entities Home Assistant cannot restore are remembered as well, but a restore skips them with `unsupported`. Target the entities you move if you do not want that.
- **Languages:** English, German, French, Dutch, Spanish and Italian. Dates and states in the list of remembered states follow the language of your Home Assistant installation.
- **Lights** remembered with a colour mode but without its value come back with on/off and brightness.

<details>
<summary>Troubleshooting</summary>

- **Restore did nothing.** Usually a typo in the slot name: the response has `not_saved` with a detail like `slot appletv is empty (remembered: apple_tv)`.
- **Restore skipped although nobody touched it.** Look at `detail` in the response or the `recall_skipped` event, e.g. `current_position: 40 → 45`, and raise `tolerance` on `recall.save`.
- **Restore happened although someone changed it.** The change probably came from the device's own button within the settling window, or `only_if_unchanged` is off.
- **Diagnostics:** **Settings > Devices & services > Recall > three dots > Download diagnostics** shows every slot with saved, expected and current state, the settings and whether a restore would be skipped. Sensitive attributes (`access_token`, `entity_picture`, coordinates) are redacted.
- **Debug log:**

  ```yaml
  logger:
    logs:
      custom_components.recall: debug
  ```

</details>

<details>
<summary>Remove</summary>

1. **Settings > Devices & services > Recall > three dots > Delete.** Remembered states are deleted with it.
2. Remove the repository in the Marketplace (or delete `/config/custom_components/recall`) and restart Home Assistant.

</details>

<details>
<summary>How it works</summary>

1. **Remember.** `recall.save` stores the current state in `.storage/recall.snapshots` and registers the automation run that called it.
2. **Settle.** Every change by that run restarts a quiet window (15 s); `opening` and `closing` never count as finished. Nothing happens at all: after 60 s the saved state is the expected one. Never quiet: after 10 minutes the last calm state is used. A command from someone else while settling ends it right away.
3. **Restore or skip.** Any other change is compared with the expected state:

| Domain | Compared |
|:--|:--|
| cover, valve | position and tilt ± tolerance (state if no position) |
| light | on/off, brightness ± tolerance, colour mode, colour temperature ± 150 K, hue and saturation ± 10, effect |
| climate | HVAC mode, target temperature(s) ± 0.5, preset, fan mode |
| fan | on/off, percentage ± tolerance, preset, oscillation, direction |
| media_player | on/off, volume ± tolerance, source, sound mode (not playing or paused) |
| humidifier, water_heater | state, target ± tolerance or 0.5, mode |
| number, input_number | numeric value |
| everything else | state |

Restoring goes through Home Assistant's `async_reproduce_state`, the same path scenes use, with the context of the calling automation. One state listener covers all remembered entities, one timer handles settling and expiry. Details, in German, are in [`CLAUDE.md`](CLAUDE.md).

</details>

<details>
<summary>Development</summary>

```bash
.venv/bin/python -m pytest -q -p no:logging --cov=custom_components.recall   # fake devices in tests/common.py
uvx ruff check . && uvx ruff format --check .
uvx mypy@2.3.1 --python-executable .venv/bin/python
.venv/bin/python tools/pruefe-uebersetzungen.py    # strings.json against translations/*.json
```

Test requirements: `pip install -r requirements_test.txt`. GitHub Actions runs the same checks plus HACS validation and hassfest. Quality scale: platinum, [self-assessed](custom_components/recall/quality_scale.yaml).

</details>

## License

[Apache License 2.0](LICENSE), Copyright 2026 SH1FT-W. Acknowledgements in [`NOTICE`](NOTICE).

<br/>

<div align="center">
<a href="https://sh1ft-w.github.io"><img src="https://sh1ft-w.github.io/readme/footer.png" width="640" alt="All SH1FT-W projects"></a>
<br/>
<sub>More open source for Home Assistant and the Mac at <a href="https://sh1ft-w.github.io">sh1ft-w.github.io</a></sub>
<br/>
<sub>Like this project? <a href="https://buymeacoffee.com/sh1ft_w">Buy me a coffee</a></sub>
</div>
