# Turtle Clock for FPP

A panel clock and drag-and-drop widget designer for **Falcon Player 10.5 and later**, built with PocketBeagle v2 in mind. Inspired by a bank wall clock: large blue digits, a highlighted weekday strip, date, temperature and a weather icon.

## Recovery for version 1.0.0

**Version 1.0.0 has a critical API-loading bug. Use 1.0.2 or later.** FPP
auto-includes a plugin's root `api.php` during every core API request. The old
clock handler returned an empty 403 and exited in that scope, blocking file
lists, settings, configuration and Plugin Manager. Empty lists in this failure
do not establish that sequences/configuration were deleted.

On an affected player, open **Help → SSH Shell** (port 4200), log in to the
player, and rename only the faulty clock file. For the standard media location:

```sh
sudo mv /home/fpp/media/plugins/clock-plugin-fpp/api.php /home/fpp/media/plugins/clock-plugin-fpp/api.php.disabled
```

Refresh FPP and verify that file lists/settings work again. No reboot, output
reset or sequence removal is required by this fix. Once core APIs work, use
Plugin Manager's **Reinstall** for Turtle Clock to install the corrected version.
If the media directory was relocated, use that plugin directory in the command.
The corrected root `api.php` contains declarations only; the clock's standalone
page handler is `clock-api.php`. Regression checks cover this discovery scope
and unrelated sequence/log/settings/plugin requests with the plugin present.

Versions 1.0.0–1.0.1 also generated an invalid systemd WorkingDirectory line,
so their service could fail to start with “bad unit file setting” and leave an
empty clock log. Version 1.0.2 corrects that path and validates the generated
unit with systemd-analyze before enabling it.

## Install by URL

Paste this into **Content Setup → Plugin Manager**:

```text
https://raw.githubusercontent.com/ravenridgelights-turtle/clock-plugin-fpp/main/pluginInfo.json
```

If FPP will not accept an unlisted URL, set **User Interface Level → Developer** in FPP Settings, then return to Plugin Manager. Install **Turtle Clock** and follow any restart prompt FPP presents. The repository must be public for an unauthenticated URL install. This plugin is not submitted to or automatically listed in FPP's public catalog.

Open **Status/Control → Turtle Clock**. Installation starts the small control service; **the panel clock and weather both start off**.

## First use

1. Choose your panel's overlay model. The plugin reads FPP's panel configuration and live overlay names and dimensions. The pictured 2 × 2 arrangement of 64 × 32 panels is **128 × 64 pixels**, normally called **LED Panels**.
2. Choose a starter layout, or add widgets. Move and resize each widget in the preview; its inspector also accepts exact pixel coordinates and dimensions. Use arrow keys to nudge a selected widget, or Shift + arrow for ten pixels.
3. Set each widget's font, text height, alignment, primary color, accent color, inactive color and optional background. **Text height 0** fits text into the widget. Changing the box size also resizes fitted text. Lock a widget when finished positioning it.
4. Click **Save layout**, then **Start clock**. The renderer runs independently after the editor/browser closes. A compact clock panel appears on FPP's main Status page while enabled, with an editor link and Stop button.
5. Optional: enable weather, find a city/postal code or enter coordinates, save, and refresh. No weather API key is required for the Open-Meteo noncommercial service used here.

If no overlay appears, open FPP's **Pixel Overlay Models**, enable **Create Overlays Automatically From Outputs**, save, and restart FPP if requested. Refresh panel detection in the clock editor. Panel wiring, physical rotations and hardware brightness remain controlled in FPP's Panels tab.

Version 1.0.3 reads the actual Panels configuration (`channeloutputs.json`)
through FPP's public APIs. Earlier versions incorrectly looked in Other Outputs
(`co-other`), causing a 404 warning on panel-only players even when the live
overlay was detected correctly. Save your current layout before updating.

## Widgets, fonts and styles

Every widget has an independently resizable box. Layers can be selected, reordered, duplicated or deleted; undo/redo and JSON layout import/export are included.

| Widgets | Options |
| --- | --- |
| Clock/time | 12/24-hour, optional seconds, digital, flip or analog style |
| Weekday | Full weekday name or seven-day highlighted strip |
| Date | MM/DD, DD/MM, YYYY-MM-DD or MON DD |
| Weather | Temperature, condition text, icon, humidity and wind |
| Countdown | Target date/time, four formats, custom text at zero, optional sequence/playlist action |
| Text | Custom wording and live value templates |
| Dividers/borders | Resizable lines and outlined rectangles |

Font styles: **Pixel 5 × 7, Compact 3 × 5, Bold Pixel, Dot Matrix, Seven Segment, Sans Serif, Monospace and Serif**. The three typefaces use Debian's local DejaVu fonts; nothing is fetched from a font CDN. The seven-segment font is available to any widget, although ordinary fonts suit words better. Pixel fonts use uppercase and support the bundled basic Latin characters, digits and common symbols; DejaVu supports a broader character set.

Starter layouts: **Bank wall clock, Modern weather, Flip clock, Analog clock, Countdown and Blank canvas**. Starters scale to your selected model. Imported layouts are validated before preview and remain unapplied until saved.

Text templates: `{time}`, `{date}`, `{weekday}`, `{temp}`, `{weather}`, `{humidity}`, `{wind}` and `{ampm}`.

## Preview and PocketBeagle load

**Show preview** is a checkbox, remembered in this browser. Unchecking it stops preview drawing, hides the preview and disables renderer-preview requests. Hiding the browser tab also stops editor preview and status refreshes. The main FPP Status panel never renders a preview or downloads fonts.

The live editor preview runs in **your browser**, without sending frames to the Beagle. **Check output preview** requests just one PNG from the background renderer using the current editor layout; it does not change the panels. The live preview approximates browser/DejaVu rasterization, while this one-frame output preview is the actual panel renderer. Sample weather affects only the browser preview and is labeled.

Runtime design:

- At most **one rendered/sent frame per second**, with unchanged-frame suppression. A normal clock without seconds typically sends only one frame each minute.
- Clock canvas is 128 × 64 by default; no video stream, WebGL, browser process, third-party UI framework or per-pixel API requests on the player.
- Polls FPP playback once per second while enabled and only the selected overlay model every two seconds. A stopped clock makes no playback/model polls.
- Weather requests run off the rendering thread every **ten minutes** while enabled. Failed requests back off; cached readings disappear after an hour.
- Low scheduling priority, **CPUQuota=15% of one CPU**, MemoryHigh=96 MiB and MemoryMax=160 MiB. These are service limits, not claims about measured PocketBeagle consumption.
- Layouts and trigger outcomes are written only when changed; no per-second SD-card state file writes. Short-lived ownership state is kept in `/run`.

Development-host reference only: the 128 × 64 bank starter rendered in approximately **1.3 ms per frame** and the standalone rendering test peaked around **17 MiB RSS**. PocketBeagle v2 hardware measurements remain to be made. Prefer pixel fonts, no seconds, and no unnecessary widgets for the lightest layout.

## Playback and countdown actions

By default the clock releases its overlay during sequences, playlists, media, testing or bridge input, then returns when FPP is idle. It waits for other active overlays instead of stopping another plugin's effects. Turn off “Pause during playback” only when you intend the clock to cover the selected model during playback.

For a countdown action:

1. Add a Countdown widget and choose a future local target time. The editor displays the selected time zone. `system` follows the player's time zone.
2. Enable **Run a sequence / playlist at zero**, select an existing sequence/playlist, and select the busy policy.
3. **Save layout** to arm the action once. Keep **Start clock** enabled. Stop pauses all countdown triggers as well as the display.

**Skip if FPP is busy** preserves a running show. **Replace current playback** intentionally replaces it at the target time. A sequence action starts a lights-only `.fseq`; select a playlist for synchronized music/video. The action uses FPP's `Start Playlist` command, which also accepts a sequence filename.

Trigger outcomes are persisted before submitting the command, so a restart or uncertain HTTP response cannot automatically replay an already-attempted action. Missed targets are not replayed after downtime or while stopped. Changing the target or action arms a new one-shot event. The trigger status area shows armed, fired, missed, skipped or failed attempts.

The daemon checks time once per second. This is best-effort countdown timing, with a 30-second maximum recovery window for a briefly delayed tick, not frame-synchronized show control. Use FPP's scheduler for show-critical timing. Nonexistent/ambiguous daylight-saving times are rejected unless an explicit UTC offset disambiguates the target.

## Data, updates and troubleshooting

- Update through Plugin Manager as with your other plugins.
- Layout, weather cache and one-shot outcomes: `<media>/plugindata/clock-plugin-fpp/`.
- Single runtime log: **plugin-clock-plugin-fpp.log**, in FPP's configured logs directory and log viewer.
- Service: `clock-plugin-fpp.service`. It follows FPP start/stop hooks and releases the owned overlay on shutdown.
- Reinstall preserves layout and countdown outcomes. A normal uninstall removes this plugin's data, service and runtime files. Export a layout first if you want to retain it across removal.
- “Panel size changed”: refresh detection and save the resized layout.
- “Another overlay owns this model”: stop that overlay/effect before starting the clock on the same model.
- “Clock service is offline”: inspect the plugin log and Plugin Manager installation output. Required packages are `python3-pil` and `fonts-dejavu-core`, declared for FPP to install.

Weather is optional and attributed to [Open-Meteo](https://open-meteo.com/), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Location searches send search text; forecasts send the chosen coordinates and units. There is no telemetry or public control listener.

## Development checks

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q clock scripts
node --check assets/editor.js
```

The GitHub workflow also checks PHP/shell syntax and runs browser integration against the **real PHP bridge, Unix socket daemon and a mock of FPP's documented APIs**. It exercises detection, movement/resizing, fonts/colors, preview off, native frame submission, Status controls, playback pause/resume, one-shot commands and mobile layouts. These simulated integration tests do not establish physical-panel compatibility or PocketBeagle resource usage.

For local browser development, `python3 tests/server.py` serves a test shell on loopback port 9801 and the FPP mock on port 9800. `--php` uses a local PHP interpreter and the actual socket bridge. Run `npm install`, install Playwright Chromium, and `npm test` in another terminal. Development fixtures are never launched by the installed plugin.

Code is GPL-2.0-or-later. DejaVu fonts and Pillow are installed separately under their own licenses.
