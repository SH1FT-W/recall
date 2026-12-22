# Changelog

## Unreleased

## 26.12.5 – 22.12.2026

- Übersicht „Gemerkte Zustände“ im Options-Menü: Neben jedem Slot steht, seit wann er gemerkt ist (so fallen vergessene
  Slots auf), und die Zustände stehen in der HA-Sprache („Ein · 80 %“, „Kippstellung 30 %“ statt „on · 80 %“,
  „tilt 30 %“). Sensor-Attribut, `recall.list_saved` und Ereignisse bleiben unverändert.

## 26.12.4 – 22.12.2026

- Nach einem HA-Neustart oder einem Ausfall des Geräts: Steht es danach anders als erwartet, nennt `changed_by` jetzt
  `unknown` (niemand hat gesehen, wer es war) statt `device`. So stand es schon in der README, galt aber nur, wenn das
  Gerät sich vor Recall zurückgemeldet hatte.
- Weniger Schreiben: War eine gemerkte Entität beim Beruhigen nicht verfügbar oder lange in Fahrt, wurde bis zu zehn
  Minuten lang alle 15 s `.storage/recall.snapshots` gespeichert und der Sensor geschrieben, ohne dass sich etwas
  geändert hatte.
- README: Beispiel „Catch up when the device is back“ (Wiederherstellen nachholen, wenn das Gerät zurück ist), Hinweise
  zu Neustarts und dazu, dass `recall.save` den Ablauf abbricht, wenn sich nichts merken ließ (`continue_on_error`).

## 26.12.3 – 20.12.2026

- `recall.restore` mit leerem Slot (meist ein Tippfehler im Namen): Das Detail nennt jetzt die Slots, in denen etwas
  gemerkt ist (`slot appletv is empty (remembered: apple_tv)`), und das Debug-Log schreibt eine Zeile dazu. Eine
  Entität, die nur in einem anderen Slot gemerkt ist, meldet `not_saved` mit `remembered in <slot>`.
- `recall.save`: Entitäten, die es nicht gibt oder die nicht verfügbar sind, stehen zusätzlich im Debug-Log.
- Fehlermeldung „Nichts gemerkt“ liest sich auch bei mehreren Entitäten richtig („Nicht gefunden oder nicht
  verfügbar: …“), in allen sechs Sprachen.
- Weniger Schreiben: Eine gemerkte Entität, die sich nach einem Handeingriff ständig weiter ändert (z. B. ein Sensor
  in einem gemerkten Bereich), löste bei jeder Änderung ein Speichern von `.storage/recall.snapshots` und einen
  Sensor-Schreibvorgang aus, nur weil das mitlaufende Detail neu war. Jetzt nur noch beim ersten Abweichen und wenn
  sie wieder passt.
- README und Projektseite: Hinweise zu Tippfehlern im Slot-Namen und zu Bereichen mit Sensoren; die Projektseite
  zählt jetzt fünf statt vier Aktionen.

## 26.12.2 – 20.12.2026

- Neue Aktion `recall.list_saved`: gibt alles Gemerkte als Antwortdaten zurück (`{slots, count}`, je Entität dieselben
  Felder wie das Sensor-Attribut `slots`), wahlweise nur ein `slot` und/oder bestimmte Entitäten. Nur mit Antwort
  aufrufbar (`response_variable`). Sensor und Aktion nutzen dieselbe Beschreibung aus `manager.py`.
- Übersicht „Gemerkte Zustände“ im Options-Menü: Das Verfallsdatum (⏳) steht in der Form der HA-Sprache
  (Deutsch `03.12. 07:05`, Englisch `Dec 3, 07:05`, en-GB `3 Dec 07:05`, Französisch/Spanisch/Italienisch
  `03/12 07:05`, Niederländisch `03-12 07:05`, sonst `2026-12-03 07:05`) statt immer deutsch.
- Neue Übersetzungen: Französisch, Niederländisch, Spanisch, Italienisch (vollständig).

## 26.12.1 – 20.12.2026

- Reparatur-Hinweis „Saver ist noch installiert“: „Mehr erfahren“ führte auf den Anfang der README statt zum
  Abschnitt „From Saver“ (Anker `#migrating-from-saver` gab es nicht). Jetzt `#from-saver`; die README hat den alten
  Anker zusätzlich, damit auch der Hinweis älterer Versionen an der richtigen Stelle landet. Im Hinweistext heißt es
  jetzt „Marketplace (HACS)“.
- Bedingung `recall.is_saved`: Leerzeichen um den Slot-Namen werden wie bei den Aktionen entfernt. Vorher fand
  `slot: " tv "` den mit `recall.save` (dort ohne Leerzeichen gemerkten) Slot `tv` nicht.
- `docs/ha-annahmen.md`: getestet mit HA 2026.12.0.

## 26.11.4 – 20.11.2026

- Fehlgeschlagenes Wiederherstellen mit `forget: false` (Gerät antwortet nicht) ließ die Einträge des Slots ohne
  Termin im Beruhigen hängen: Sie wurden nie wieder „ruhig“, ein späterer Handeingriff blieb unerkannt, und der
  Sensor zeigte den alten Stand. Jetzt beruhigen sie sich wie nach jedem eigenen Befehl neu und werden gespeichert.

## 26.11.3 – 05.11.2026

- README and project page: new layout, shorter and easier to scan, with one table at the core.

## 26.11.2 – 02.11.2026

- Neue Aktion `recall.create_scene`: erstellt aus einem Slot eine Szene über `scene.create` (dynamisch,
  bis zum Neustart, nichts in `scenes.yaml`). Eigener Namensraum: immer `scene.recall_<scene_id>` (Präfix wird nicht
  verdoppelt), damit nichts mit eigenen Szenen oder Hue & Co. kollidiert. Felder `slot`, `scene_id` (leer =
  Slot-Name als Slug) und `entity_id`/`target`. Übernommen werden Zustand und dieselben bereinigten Attribute wie beim
  Wiederherstellen; Domänen ohne `reproduce_state` und nicht gemerkte Entitäten stehen in `skipped`. Der Slot bleibt
  unverändert. Fehler, wenn nichts passt, Szenen nicht geladen sind oder eine Szene aus `scenes.yaml` die `recall_…`-ID
  schon belegt (`scene.create` würde dann nur warnen).

## 26.11.1 – 02.11.2026

- Umbenannte Entität (neue Entity-ID) behält ihre gemerkten Zustände: Recall zieht sie in allen Slots auf die neue
  ID um und speichert. Bisher blieben sie unter der alten ID liegen, und das Wiederherstellen meldete die Entität
  immer als „unavailable“.

## 26.10.7 – 31.10.2026

- Bereit für HA 2026.11: Tests laufen gegen 2026.9.3 und 2026.11.0b1. Die Hilfs-Integration der Demo-Jalousie in
  `tests/test_live_demo.py` liefert in `async_setup_entry` ab HA 2026.11 `None` statt `True` (eingebaute
  Integrationen dürfen dort keinen Wahrheitswert mehr zurückgeben). Recall selbst bleibt unverändert.
- `docs/ha-annahmen.md`: worauf sich Recall bei Home Assistant verlässt und welcher Test es absichert.

## 26.10.6 – 19.10.2026

- **Öffentlich** (SH1FT-W/recall): Lizenz Apache 2.0, `NOTICE` (Saver als Vorbild, kein Code übernommen), neue
  README im SH1FT-W-Aufbau mit Titelbild und Karten, Projektseite, HACS-Prüfung. Installation über HACS.
- Private Notizen und Screenshots aus `docs/` entfernt, Testdaten ohne Namen aus einer echten Installation.

## 26.10.5 – 19.10.2026

- Optionen ändern schreibt `.storage/recall.snapshots` nicht mehr neu (nur Vorgaben geändert, nichts Gemerktes);
  Termine und Sensor werden weiter sofort angepasst.
- Hat das verzögerte Speichern schon geschrieben, schreibt das Entladen (z. B. beim Neustart) nicht noch einmal.
- README: Versions-Badge 26.10.5.
- **Fix:** Gespeicherte Einträge ohne `saved.state` werden beim Laden verworfen wie andere kaputte Einträge
  (vorher Absturz beim Wiederherstellen).
- **Fix:** Beim Entladen wird erst das Beobachten beendet, dann geschrieben. Eine Zustandsänderung genau dazwischen
  plante sonst ein verzögertes Speichern ein, das die Datei nach dem Löschen des Eintrags wieder anlegte.
- **Speicher:** Je Domäne werden nur noch die Attribute gemerkt, die Vergleich und Wiederherstellung brauchen
  (Licht: Helligkeit, Farbmodus, Farbwerte, Effekt; Jalousie: Position, Lamellen; Klima: Zieltemperaturen, Preset,
  Lüfter, Schwenken, Luftfeuchte; Medienplayer: Lautstärke, Stumm, Quelle, Klangmodus; Lüfter, Luftbefeuchter,
  Warmwasser, Saugroboter entsprechend; alle anderen Domänen nur den Zustand). Optionslisten, Cover-URLs,
  Medienpositionen, Icons und Namen landen nicht mehr in `.storage/recall.snapshots`. Alte Einträge bleiben lesbar.
  Bewusst nicht gemerkt: `media_content_id`/`media_content_type` (Wiederherstellen würde die Wiedergabe neu
  starten).
- Medienplayer, die ständig neue Positionen melden, lösen kein Speichern und keinen Sensor-Schreibvorgang mehr aus;
  gespeichert wird nur, wenn sich ein gemerktes Feld ändert.
- Kontext-IDs werden nach einem Neustart nicht mehr übernommen (Läufe von vor dem Neustart gibt es nicht mehr).
- `docs/migration-prod.md` oben als privat gekennzeichnet.
- Werkzeuge: GitHub-Prüfung (ruff, mypy, Übersetzungen, pytest mit Abdeckungsgrenze, hassfest, wöchentlich gegen
  die neueste HA), `tools/pruefe-uebersetzungen.py`, `tools/next-version` aus der gemeinsamen Vorlage;
  pytest-Marker `english` (Vorlagenrest) entfernt.

## 26.10.4 – 16.10.2026

- **Neue Versionsnummer:** Ab jetzt zählt die Version nach **Jahr.Monat.Nummer des Releases im Monat**: `26.10.4` ist das vierte Release im Oktober 2026, im nächsten Monat geht es wieder bei `.1` los (z. B. `26.11.1`). Der Sprung von `1.2.1` auf `26.10.4` ist gewollt – Privat-Updates und Home Assistant erkennen `26.10.4` als neuer, das Update erscheint wie gewohnt.
- README: Versions-Badge zeigte noch 1.2.0.

## 1.2.1 – 16.10.2026
- Sensor „Gemerkte Zustände“: `saved_at`, `expires_at` und `changed_at` in Ortszeit, 24 h und sekundengenau
  (`2026-10-16 17:59:55+02:00` statt `2026-10-16T15:59:55.295213+00:00`). Vorlagen mit `as_datetime` gehen weiter.

## 1.2.0 – 16.10.2026
- **Übergabe zwischen Slots:** Hat ein anderer Slot (andere Automation mit eigenem Recall-Slot) nach uns genau unseren
  erwarteten Zustand gemerkt und das Gerät dann verstellt, ist das kein Handeingriff mehr. Beim Wiederherstellen geht
  unser gemerkter Zustand an diesen Slot über (ohne Bewegung, eigener Slot vergessen, Grund `handed_over`).
  Beispiel PS5 (70 → 50) + Apple TV (50 → 40): PS5 aus zuerst, dann Apple TV aus → wieder 70 statt 50.
  Fremde Automationen ohne Slot zählen weiter als Handeingriff (`changed_by: automation`).
- Editor: `recall.restore`/`recall.forget` ohne Ziel zeigen kein rotes „Kein Ziel festgelegt“ mehr (optionales Feld
  „Entitäten“ statt `target`; `target:` in YAML geht weiter).
- Diagnose schwärzt sensible Attribute (Token, Bild, Koordinaten …) und enthält die Einstellungen.
- Gemerktes wird beim Entladen sofort gespeichert; nach dem Löschen legt kein alter Termin die Datei wieder an.
- Domänen ohne Wiederherstellung (z. B. `sensor`) → `unsupported` statt fälschlich „restored“; Lichter mit Farbmodus
  ohne Farbwert kommen mit Helligkeit zurück statt gar nicht.
- Unbekannter Slot bei Restore/Forget → klare Antwort `not_saved`; gelöschte Entitäten werden vergessen.
- „Gemerkte Zustände“ und Sensor zeigen, *was* gemerkt ist (z. B. `70 % · tilt 30 %`, `on · 80 % · 2700 K`) und bis wann.
- `changed_by` nach Neustart `unknown` statt leer; Eingriff während der Fahrt nennt, wo das Gerät stehen blieb.
- Gleichzeitiges Restore desselben Slots ohne doppelte Ereignisse; paralleles `save` wird nicht weggeräumt;
  Fehlermeldungen des Geräts kommen unverpackt an; Saver-Hinweis verschwindet beim Entladen; Gruppen werden in
  Aktionen und Bedingung gleich aufgelöst.

## 1.1.0 – 16.10.2026
- Einstellungen unter **Einstellungen → Geräte & Dienste → Recall → Konfigurieren**: Standardwerte für
  „Handeingriff respektieren“, „Danach vergessen“, Toleranz, Ruhezeit, Wartezeit, Höchstdauer und „Vergessen nach“.
  Gelten, wenn eine Aktion das Feld nicht setzt; wirken sofort ohne Neustart.
- Im selben Dialog „Gemerkte Zustände“: alles Gemerkte ansehen (✋ = inzwischen von Hand verstellt) und einzelne
  Slots vergessen.
- `expires_after: 0` in `recall.save` = in diesem Aufruf nie verfallen (auch wenn in den Einstellungen eine Dauer steht).


## 1.0.0 – 16.10.2026
- Erste Fassung als Ersatz für Saver: `recall.save` / `recall.restore` / `recall.forget` mit Antwortdaten,
  benannte Slots, Ablaufzeit, Speicher über Neustarts.
- Handbetrieb-Erkennung: Recall lernt den Zustand, den die Automation anfährt, und lässt Entitäten in Ruhe, die
  danach jemand verstellt hat (Fahrt-Zwischenstände zählen nicht, Toleranz einstellbar).
- Wiederherstellen wie Szenen (Position + Lamellen, Licht mit Übergang, Klima …).
- Bedingung `recall.is_saved`, Sensor „Gemerkte Zustände“, Ereignisse, Diagnose, Hinweis solange Saver installiert ist.
- Selbst eingeschätzt Quality Scale Platin (`quality_scale.yaml`).
