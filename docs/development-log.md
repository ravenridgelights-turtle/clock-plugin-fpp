# Turtle Clock verification log

## Baseline • 2.0.2 • cfc4b5c

The 254-test local run finished in 52.6 seconds. 252 passed, with two PHP discovery checks skipped locally because PHP is absent. The browser executable is also absent here. Use the existing CI job for the real PHP bridge, Chromium and resource-constrained service tests. No physical controller is connected. Keep all user layouts, recordings, image files, locations, actions and host names out of Git.

All nine scenes, 58 widgets and six embedded assets passed local validation. Tested five points per scene with ten frames per point at 128 × 64. The animated single-picture scene averaged 0.206 ms in compose, the first scene 1.43 ms and the process peaked at 39,528 KiB. These are desktop development measurements. No physical refresh or network performance is implied.

## Diagnoses and implementation order

1. Reproduced the 16-pixel radio ticker shrinking to 12 pixels with effects and 14 with a thinner outline. The two scroll controls competed. At a requested 20 px, the old outline path chose 27 px for capitals and 160 px for a period. It then cropped and stretched ink again. Three of five imported OS selections fell back on this host. The specific Greek font is absent, so use a synthetic abnormal face as well as installed fonts. Validate glyphs before catalog admission, bound allocations, add a stable baseline mode and keep legacy ink sizing available.
2. Use the same text path for nested formatting. Keep old field names and FPP trigger semantics.
3. The current renderer prepares a fitted widget before movement. Separate artwork geometry from the viewport, use scene time for travel and a separate GIF clock. Keep unchanged art cached.
4. Reverse the list presentation only. The renderer and saved scene must continue drawing back to front.
5. Live and final footers currently reuse kickoff time. Keep data synchronized with the delayed game snapshot. Never trigger commands from metadata.
6. The waiting card depends on a transient profile. Retain selected identity and load catalogs asynchronously with request deduplication.
7. Stored assets and working memory have separate constraints. Inspect the mounted media filesystem before writes and keep decode budgets.
8. Current scaling rounds already rounded values. Preserve source coordinates separately. Keep preview, import and device output isolated.
9. Build reusable design controls on tested layout primitives.
10. Rerun native, integration, constrained-service and private regressions. Record outstanding device verification.

## Resume

Start from main and read the newest entry at the end of this log. Check [GitHub Actions](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/workflows/checks.yml) for the exact revision before editing. This is the first tested set of changes across the ten phases. See [Part Q](development-roadmap.md#part-q--implementation-order) for remaining scope. Earlier “pending” entries below are a chronological record, superseded by later checks.

1. Next, return to parts 6–11. Verify the unavailable problem OTF in isolation if it becomes available. See the 2.2 text checks below for completed cases. Continue with missing-glyph handling. Preserve natural and legacy modes. Recheck the ticker measurement at the exact target resolution.
2. Continue with individual component formatting, additional motion, groups and the remaining designer controls. Extend verified sport-specific fields and season handling only with real provider evidence. Keep remaining media, scaling and timeline items open until covered. See the detailed checkboxes.
3. Physical PocketBeagle testing is still open. Use [the controller procedure](update-2.1.md#check-motion-on-a-controller) and capture accepted output fps, render, send, preparation and throttling during scene changes. Also verify hidden preview, show takeover and return delay. Do not arm any real score commands while testing unless authorized.
4. Repeat the full workflow after each batch. The public tests use synthetic inputs. The personal design and recordings are intentionally excluded. The last public test results and limitations appear at the end of this log.

### Phase 1 • implemented, integration pending

Updated clock/fonts.py, config.py, render.py, text_effects.py and both editor and preview scripts. Natural line metrics use a fixed accent/descender sample and a baseline instead of stretching each ink box. Separate effect padding and legacy options preserve old layouts. Catalog probes check actual masks and advances. Missing OS selections survive a save with their family, face, requested ID and a visible replacement action. New editor widgets use Natural and clip effects. Existing widgets can opt in. A 20 px period in legacy mode is capped at 60 px internally. Natural uses the same face size as other characters.

Five new local typography tests passed, including a simulated 229,152 px advance, nine resolutions, static/ticker comparisons, missing-font round trip and effect padding. The first comparison included a second ticker repeat, so the isolated fixture now uses a gap wider than the test box. No new dependencies, network calls or persistent caches. Added browser save and pixel comparison cases to designer2.cjs. Still open are direct testing with the specific unavailable OTF file, per-glyph fallback, additional pixel designs, cross-host preview differences, favorites, font uploads and hardware verification.

### Phase 2 • implemented in part

Both renderers now support explicit line breaks, word wrapping, line spacing, padding, offsets, top/middle/bottom alignment and fit bounds. Updated the inspector and template picker, date tokens, nested emoji loading, fixed clock leading zeros, flip sections, dot face overrides, countdown title, icon, completion, badge, value and caption styling. Tests cover nested styles, valid and unknown variables, newlines and wrapped text. Native typography suite passed six tests. Added browser parity cases. Existing date triggers, score commands and scheduling are unchanged. Further component geometry, clock subparts, letter tracking, fallback templates, translations and independent motion are open. Files include clock/config.py, clock/render.py, clock/clock_faces.py, assets/renderer.js, assets/clock-widgets.js, assets/editor.js and the typography and designer tests.

### Phase 3 • picture motion implemented, integration pending

Added clock/pictures.py and assets/pictures.js, wired the existing config, editor, renderer, animation scheduler and GIF test harness. Pixel speed or duration controls travel. A second clock controls GIF timing and optional hold on the last frame. Tested the private 128 × 64 animation at 48 × 24 with a 120% end scale over a clock. At 0, 1, 2, 3 and 4 seconds, left/right, vertical and two diagonal passes had no visible pixels at either endpoint and visible artwork at all intermediate samples. All modes passed a synthetic moving PNG test. A fitted art frame is capped at 65,536 pixels for the existing bounded cache. No extra network or storage work. Automated crop trimming, video extension, more text motion and on-device measurements remain open. Add the image as a widget and use the full-panel travel button for a moving backdrop.

### Phase 4 • layer and inspector changes under test

Both import tests on 906397c timed out because the confirmation started with capitalized “Imported” and the two existing assertions expect “imported”. Restored the lowercase status and normalized empty PHP style arrays to objects. The other five browser suites and native checks passed on that commit. Added targeted native coverage for the actual layer order and a hidden foreground. The display list now reverses the order for presentation and converts it back when editing. Data and compositing order are unchanged. Added a categorized picker, template drawer, search, eight resize handles, alignment buttons, sectioned inspector, lock and visibility toggles. Hidden layers stay in the project and pause their output and actions. Existing 2.0 readers ignore the new visibility field, so avoid downgrading with hidden armed commands. No new fetches or animation clocks.

Files include editor.php, assets/editor.js, editor.css, renderer.js, sort.js, clock/config.py, images.py, service.py, render.py and tests. The workspace test now verifies front-first navigation and nested drag scrolling. The native visibility and physical pixel order test passed. Grouping, reusable components, zoom, more inspector sections and touch testing remain open.

### Phases 1–4 • integration results

[0289963 checks](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50349774837) passed all native, installation, bounded-service and seven browser suites. [682fd2a](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50350233546) passed the new front-first layer tests, drag and drop, visibility, responsive layouts and six browser suites. The custom celebration test assumed the first item was text. With the front item first this is now the logo. It now explicitly checks the logo position and edits the named caption. No compositing changes were needed.

### Phases 5–6 • scoreboard and team changes, integration pending

Checked actual ESPN site API scoreboard fields for NFL, college football, MLB and NBA. NFL included forecast and broadcast, completed college games had period scores and records, and baseball had hits and errors. NBA pregame totals are season statistics, so they are deliberately excluded from live game stats. Only use fields returned in that snapshot. The existing delayed game object carries all play information. No new per-stat requests. The indicator for a missing field falls back to league and status. A pregame temperature is labeled as a forecast. Venue time requires a provider-supplied time zone. No inferred zone or separate weather service yet. Timeout, possession, count and shot fields are conditional and still need live-provider verification. No changes to scoring commands.

New and automatic boards use game-day layout unless inheriting a saved design. Existing boards use Classic until changed. Added a stadium breakdown, compact mode and a selectable information row. Georgia Tech could lose its card when a profile dropped out of a refresh or a schedule lookup failed. Preserve identity separately, retain an ID- and league-checked display fallback with no remote URL, and fit the waiting message. NCAAF test ID 59 now has a private-data-free fixture. Added inline team search, typo tolerance, favorites and recent team ordering stored on the editing device. Team data loads per selected league with shared requests and a seven-day service cache. Supplied profile names and game data are never interpreted as HTML or commands.

Changed clock/game_info.py, sports.py, scoreboard.py, config.py, live_scenes.py, service.py, assets/team-picker.js, editor.js, renderer.js, editor.php and sports fixtures/tests. The four new game info tests and 34 existing sports tests passed locally, including missing fields, delayed metadata, changing teams and empty schedules. Pending work includes additional sport-specific statistics, forecast and timezone coverage, rotating rows, local prioritization, deeper offseason scheduling, and testing on the controller. Follow with storage safety and visual media selection.

### Phase 7 • media and storage under test

Removed the 24-image, six-GIF, twelve-uploaded-video and 256 MiB aggregate video restrictions. Kept single-file, decoded-pixel, frame count, bounds, protocol, file-name and CPU protections. Storage checks run before upload, during chunks and when writing prepared art. The configurable default reserve is 128 MiB with a 32 MiB minimum on the destination. If /run is a different filesystem the temporary GIF also needs a separate 4 MiB margin there. Metadata writes preserve existing files on failure. No automatic deletion of saved media. A user may need to remove abandoned uploads manually after a power failure until service startup cleans the staging directory.

New paginated media browser, category/search/sort, list/grid, usage indicator and on-demand storage meter. Thumbnail requests are restricted to visible cards with two image loads at a time and use prepared local sheets. Only a requested large GIF animates. The overview counts plugin-owned images and videos and measures plugin data on demand, with actual filesystem usage including FPP. Background live polling omits catalogs. Older selectors show recent images and referenced assets. Use the library for the rest. Large collections still use a metadata index and directory checks when browsing. Video poster frames, multi-upload, folders, file rename and incremental indexing remain open. No unbounded video decoders or new dependencies.

Updated clock/storage.py, images.py, video.py, config.py, service.py, editor.php, assets/editor.js, editor.css, media-library.js, tests/gif.cjs and test_storage.py. Three storage tests passed, including a synthetic 300-record library, aborting an image and a video mid-upload and failing an atomic index write. The 15 GIF tests and 18 second-generation plugin tests passed locally. Physical storage and simultaneous playback on device are unverified. Continue with scaling and timeline editing.

### Phases 5–6 • integration and provider checks

[107f81d checks](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50351461316) passed the complete suite, including the revised layer and animation selection, live and empty team fixtures, GT search with misspellings, saved identity, automatic game management, wet and dry game data, metadata delay, score commands, winner visuals and three scheduled game states. Feed samples reviewed via the public ESPN site API scoreboard endpoints for football/nfl, football/college-football, basketball/nba and baseball/mlb. Tested with controlled events only. No commands were sent to real players. Search still needs more aliases and optional location-aware results.

### Phases 8–9 • implementation and native verification

The old model switch multiplied the rounded result repeatedly. assets/resolution.js and clock/config.py now preserve per-field origins when dimensions lose precision, including nested fonts, effects, gaps, and artwork. Values edited on the smaller panel become the new reference. Two tests passed through Node and native validation, save and render. The round trip 128×64 → 256×128 → 32×16 → 64×32 → 96×48 → 256×64 → 384×192 → 512×128 → 128×64 restored all widget fields. Added 150%, 200% and 400% preview zoom. Additional JS and native artwork clamps enforce the prepared frame budget after rounding.

Added a collapsible animation timeline with a shared playhead, independent layer bars, start/end editing and play/pause. It reuses the existing startDelay, displaySeconds, transition and native preview timing. New visual templates save widgets or scenes in the browser, and can be renamed, copied, exported, imported and deleted. New IDs and stripped playback commands keep template insertions unarmed. Media references remain device-specific. Templates are stored locally and may include video URLs. Only export trusted designs. Added tests to workspace.cjs for saving timing changes, zoom separation, reloading and inserting both kinds of templates. Files also include assets/templates.js, timeline.js, workspace.js, editor.js, editor.css, editor.php and tests/test_resolution.py. No new frame loops. A timeline update uses the active preview only. Groups, keyframes, design-space artboards, native simulation and portable media templates remain open. Verify mobile and hardware behavior.

### Phases 7–9 • integration results

[Media checks](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50352245800) passed 270 tests plus browser and service checks. The browser exercised GIF search, filters, larger preview and actual filesystem reporting. [Scaling, timeline and template checks](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50353040344) passed 272 tests plus the constrained service checks and all seven browser suites. The browser saved a dragged timing edge through the real PHP bridge, reloaded a saved widget, created a scene from a template and verified the daemon stayed stopped. 200% zoom kept the 128 pixel output width. These are automated FPP integration fixtures, with no live show connected.

### Phase 10 • visual and long-gap regressions

The first [rendered examples](panel-examples.svg) exposed adjoining lines on the long college team name. Reserved a clear row between lines in both renderers and added native assertions for the four gaps at 128 × 64. The examples use synthetic games, simulated scores and a small test drawing. No private assets are included. A temporary test picture initially failed validation because its dummy ID was too short. Corrected the test input to a 32-character ID and supplied the media metadata.

Added a season transition regression in tests/test_sports_lifecycle.py. It follows team 59 through a stale last event, an empty schedule, a service restart, a date change into the next season and publication of the opening game. It verifies automatic discovery at the normal six-hour schedule check and that final expiry preserves the permanent scene. All 12 lifecycle tests passed. Additional changes in this pass include an on-demand font search and sample, browser-local favorites and recent families, a malformed font metadata guard, and matching the player path for changes to GIF speed and looping. These need a final browser check.

### Phase 10 • release checks

- Ran all 273 local tests in 50.3 seconds. 271 passed and two PHP discovery tests needed the CI machine. The test suite simulates offline ESPN failures and uncertain playback acknowledgements. No live FPP commands were issued.
- Repeated the private 450-frame test. All nine scenes and six assets rendered. Three unavailable OS font selections used recorded fallbacks on this host. Affected widgets retain their original IDs for restoration. First-scene composition averaged 1.36 ms, the single animated scene 0.19 ms and the slowest scene 2.20 ms. Peak process memory was 38,744 KiB. All six private GIF travel tests passed again. Measurements vary between runs and cover desktop composition only.
- Tested a temporary library of 2,000 small PNG files with image decoding explicitly forbidden during paging. The last page returned two records, case-insensitive search and sorting worked, the shortcut menu stayed at 96 entries and the same unrelated scene produced identical pixels. A page query took 30.7 ms on this host. This is a directory/index test, not a throughput measurement for large video uploads.
- Reviewed the [10.5 to 10.6 source comparison](https://github.com/FalconChristmas/fpp/compare/10.5...10.6), including plugin file serving, overlay model group changes, the new channels-per-node getter, playlist repeat logic and sequence timecode changes. Found no incompatible signature in the paths used here. See [FPP review](fpp-10.6.md). A physical panel, controller storage, remote FPP lighting commands and a complete show were unavailable for verification.
- The readout for selected text and ticker layers uses the line height from the existing browser draw. The 16 px ticker test compares a two-pixel outline against clipped effects. The browser test checks the selected line height and the native test checks the glyph pixels. Browser and FreeType results can still differ for OS outlines.
- Updated README, CHANGELOG, VERSION, package.json, pluginInfo.json, clock/service.py and [the guide](update-2.1.md). No dependency, service-unit, FPP configuration or install-script changes. The [native examples](panel-examples.svg) contain controlled data only. Open the editor preview artifact on a successful GitHub Actions run for browser screenshots.

[The font and season run](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50354486582) passed all 273 tests, the 16 constrained output checks, the install lifecycle and all seven browser suites, including search, favorite selection, applying a font and verifying the sample canvas. The following release commit adds the line-height readout, its regression case and final documentation.

### 2.1.0 · final output and handoff checks

[Release candidate c3a892e](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50355439782) contains all 2.1 runtime and editor changes. All 273 Python tests, the 16 additional output tests under service resource limits, the install and upgrade lifecycle, and all seven browser suites passed. Reviewed the generated 1280 × 720 workspace screenshot with 40 test layers. The selected text and ticker readout test verified a 16 px line with a two-pixel outline on both sides. Fitting effects inside left 12 px for the letters. Clipping the effects kept the full 16 px line.

A short local test cycled the first six visual scenes in a temporary 128 × 64 FPP emulator at three seconds per scene. Weather, sports, external networking and commands were disabled. A test reader acknowledged frames in the shared buffer roughly every 12 ms. A simulated show took over and ended with a one-second return delay configured. No user files were changed. Repeating the original 20 fps run with one artwork-motion setting changed isolates the effect of repeated identical frames.

| Target | Picture treatment | Delivered over the cycle | Handoffs in the 3 s picture scene | Median interval | 95th percentile interval |
| --- | --- | ---: | ---: | ---: | ---: |
| 10 fps | Original | 10.02 fps | 30 | 98.5 ms | 109.9 ms |
| 20 fps | Original | 18.07 fps | 30 | 49.7 ms | 97.6 ms |
| 20 fps | 48 × 24, full travel area, left in 3 s | 19.67 fps | 60 | 49.1 ms | 60.8 ms |

The original single-picture scene has two frames of 100 ms each. Identical output is suppressed, so a 20 fps target still delivers 10 changes per second until motion is added. This explains the picture-scene result only. It does not diagnose 1.5–2.3 fps on a physical ticker. All three runs stopped sending after pause and resumed after about 2.7 seconds including status polling. These short desktop tests do not establish sustained hardware throughput. The longest measured interval with travel enabled was 110 ms. Investigate real-world gaps using the controller diagnostics before changing load limits.

## 2.2 · staged verification

### A · text metrics and tracking

The 2.1 baseline [passed on main](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50415082247). Natural bitmap sizes skipped the small-grid fallback, accents could extend a pixel outside a hinted line, and spacing changes needed another way to place letters without allocating an entire scrolling message. The layout now measures and draws the same normalized characters, uses alternative base letters in limited bitmap alphabets, checks actual ink against the available box and supports whole-grid multiples. A requested gap, word adjustment or width creates a virtual row of individually positioned letters with a shared baseline. Plain OS runs retain normal kerning. Custom tracking intentionally uses separate letter advances. Joined emoji stay together.

Updated clock/config.py, clock/render.py and assets/renderer.js, editor.js and resolution.js. Added tests/test_text_runs.py and browser cases in tests/designer2.cjs. Four new tests and ten existing effect tests passed locally. Tests cover overhangs and punctuation on three italic faces at four sizes, spacing validation, 32/64 pixel layouts, and the last letter of a 5,999 character scroll. The tracked path keeps at most twelve position plans and 64 small letter tiles of up to 4,096 pixels each. Existing settings do not opt into this path. There are no font uploads or external requests. [Integration passed](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50416760037) and main advanced to 89bff8d. General script shaping for custom tracking, direct testing of the unavailable OTF and hardware timing remain open.

### B · outline options and section overrides

Square outlines remain the default. New beveled outlines avoid heavy corners. The open option excludes enclosed background from the outline by tracing from the outside of the text mask. It leaves other effects such as a separately chosen shadow intact. Native processing uses spans in a single widget, without a full ticker strip. Individual text sections now accept sizing, rendering, fit, outline and shadow controls. Removing the override restores parent values. The existing controls for outline width, color and signed shadow offsets also apply to sections.

Changed clock/config.py, clock/text_effects.py, assets/editor.js and assets/renderer.js. Sixteen local text tests passed, including counters, narrow boxes, inherited styles, reset and malformed overrides. [Browser checks, including both new masks](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50417378376), passed and main advanced to 861d4ec. No new external calls, files or startup processes.

### C · reusable labels and refresh timing

Changed clock/config.py, render.py, clock_faces.py, birthdays.py, countdown.py and service.py plus assets/editor.js, renderer.js and clock-widgets.js. Added single-pass calendar, radio and weather tokens, calendar order, weekday layout, weather fallbacks, birthday lines and customizable countdown labels. Missing or hidden titles, icons and captions release the space on countdown cards. The existing plain timer now honors a completed-message override. The former render key updated static {second} text only once per minute. It now checks visible text and ticker templates case-insensitively. No new polling or schedule changes.

Six tests in tests/test_labels.py passed, covering variable expansion without evaluation, weekday order, weather, hidden readings, birthday ages, timer semantics and refresh keys. Added eight browser comparisons to tests/designer2.cjs. [Integration passed](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50418034489) on 09361f1. These changes do not add automatic weather conversion, stale-data scenes or arbitrary expressions.

### D · animated text blocks

The new custom text path reuses the picture geometry and compositing logic in clock/pictures.py and assets/pictures.js. The text engine measures the original tile once for a stable block. The current frame always comes from the original, including during zoom and rotation. At most four animated widgets are allowed, and a travel tile uses up to 65,536 pixels. One-word mode changes the displayed word on its own timer. The editor offers a centered entry preset and vertical writing for short signs. Hidden layers no longer schedule browser animation.

Changed clock/config.py, pictures.py, render.py, assets/editor.js and renderer.js. Added tests/test_text_travel.py and browser checks in tests/designer2.cjs. Local discovery ran 289 tests with two PHP skips. All four motion tests passed, including frame-rate independence, timing, reversals, all modes, invalid input and tile reuse. Retested the private 9-scene layout with 58 widgets and six assets. Three unavailable font identities fell back locally. The six-scene simulated switch test with animated picture travel delivered 19.71 accepted fps at a target of 20. Median gap 49.28 ms, 95th percentile 60.76 ms, maximum 100.46 ms. Pause sent no frames and returned after 3.75 s including status polling. No physical measurements. [Integration passed](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50418708182) and main advanced to 62ebce2.

### E · canvas and reusable groups

The geometry in assets/layout-tools.js works on panel coordinates and never runs on the controller. The selected set can be grouped without changing drawing order. A group uses a validated optional ID, with no change to the FPP compositing logic. New copies receive separate group IDs. Playback commands are stripped before insertion. In assets/editor.js, templates.js, editor.css and editor.php, added group handles, folding, snapping, equal spacing, keyboard moves, text editing and cross-scene clipboard operations. Numeric fields edit a member while dragging changes the selection. A locked member prevents moving the group. Copies remain in the current browser tab until it closes. Templates use existing local storage.

Tests in tests/layout-tools.cjs passed for 800 geometry combinations plus distribution, order, panel and neighbor snapping. tests/test_layer_groups.py verified the same rendered bytes before and after grouping with a blend layer in the middle. The browser test in tests/workspace.cjs checks persistence, moving, folding, copying to a third scene and undo/redo. Browser verification pending.

The [initial group test](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50418979177) caught a fold control that recorded true instead of the selected group ID. All other suites passed. Corrected the key in assets/editor.js. Retest pending before main.

### F · media library

In clock/storage.py, images.py, video.py, service.py and image.php, the content ID stays fixed across metadata edits, and a reupload preserves assigned titles, categories and favorites. Index replacement is atomic. FPP-managed files remain read-only. New animated images and large stills get a first-frame PNG during upload. Existing media can still use the full sheet for the grid. New video dimensions and duration use the existing probe. The media browser uses the same silent decoder as panel preview, only on explicit request, closing on page hide, scroll away or after 30 seconds. Up to eight 128 × 64 thumbnails remain in browser memory. There is no scheduled media scan.

In editor.php and assets/editor.js, media-library.js and editor.css, added multi-file drop, per-file progress and errors, filters, sorting, configurable card sizes, metadata editing, move and protected deletion. Replacement edits references in the current design, supports Undo and needs Save. Multi-file operations run one by one. A later failure does not roll back earlier file operations. The 48 recent IDs stay in this browser. No new upload size limit or changes to global FPP media.

Six storage tests passed, including folder filters, reimport, atomic failure, read-only FPP files and thumbnail removal. Fifteen GIF and eighteen update tests also passed with the real local decoder. Added PHP and Chromium cases for metadata editing, mixed-success uploads, replacing a background and undo, and explicit video preview. Integration pending.
