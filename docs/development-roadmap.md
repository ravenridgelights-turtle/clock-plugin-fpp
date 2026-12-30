# Development checkpoints

Read [the verification log](development-log.md) first. Continue on the first open task in Part Q, then check the detailed requirements and linked tests. Preserve partial work. Use the original design file only in private local tests.

- [x] Review the 2.0.2 source, supplied plan, design references and both demonstrations.
- [x] Run the native baseline, reproduce the ticker and type problems and measure the private layout.
- [x] Record the complete scope, phase order and resumption instructions.
- [x] Verify media, scaling, template and timeline changes across both renderers.
- [x] Verify font browsing, team transitions and 2.1 designer behavior with the FPP emulator.
- [x] Record upgrade notes, hardware checks and remaining limitations in the [2.1 guide](update-2.1.md).
- [x] Release 2.1.0 to the FPP update branch after the [full test run](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50355439782).
- [x] [Measure scene changes at 10 and 20 fps](development-log.md#210--final-output-and-handoff-checks) with the original and moving GIF in simulated FPP. Verify show pause and delayed return.
- [x] Verify overhangs, tracking and partial bitmap fallback in [89bff8d](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50416760037).
- [x] Compare printable coverage with Fontconfig across 108 local face entries and check fallback in the native renderer.
- [x] Test the original problem OTF if available.
- [x] Check [browser glyph substitution and font retry](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50448662518) over the PHP bridge.
- [x] Verify [new outline masks and per-section effects](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50417378376) in both renderers.
- [x] Check [calendar, weather, event labels and dynamic text](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50418034489) in both renderers.
- [x] Verify [independent text block motion](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50418708182) with the emulator.
- [x] Run 800 group geometry cases covering all resize handles, aspect lock, center resize, snapping and boundaries.
- [x] Verify [groups, reusable selections and copying across scenes](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50419479462) with the real editor.
- [x] Verify [media organization, replacement, batch uploads and on-demand preview](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50419775944).
- [x] Compare 125 game state, statistic and rotation outputs locally across Python and JavaScript.
- [x] Verify the sports row controls with Chromium and PHP.
- [x] Repeat 10 cycles of six scenes in simulated FPP and verify show pause and return.
- [x] Recheck long-range schedules, changes and cancellations locally.
- [x] Verify [dated team cards and schedule fallback in the browser](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50449227124).
- [x] Benchmark 64 managed scenes and 8,000 scoring events. Check delayed scores, isolated snapshots, cancellation during show takeover and the timing of queued wins.
- [x] Verify [performance gap readouts over PHP](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50449875577) and repeat the simulated show cycle.
- [x] Test 35 simulated scoreboard states, independent pinned and followed boards, sample weather and preview isolation in Python.
- [x] Check the side-by-side comparison, frozen clock and discarded responses in Chromium.
- [x] Reproduce the legacy Sample weather error across the PHP bridge. Pass explicit weather fields.
- [x] Test the original nine-scene layout through the new import parser and verify restoration, scaling and merge behavior using synthetic files.
- [x] Recheck [the older preview toggle, GIF restoration, review dialog and merge](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50513820174) with the real PHP bridge.
- [x] Check timeline group offsets, minimum display duration, proportional resize and locked members in Node.
- [x] Verify [the mobile shortcuts, pixel zoom, panning, full-window fallback and group timing](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50514319052) in the browser.
- [x] Compare 2,010 motion samples across the two renderers and test idle scheduling at the end of a one-shot path.
- [x] Verify the keyframe controls and rendered pixel comparisons over the PHP bridge.
- [x] [Recheck cancel and same-file import](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50515512968).
- [x] Scale the nine-scene project through 12 panel sizes and verify that each widget's saved values survive the round trip.
- [x] Compare 120 simulated birthday, holiday and countdown timestamps with the native calendar in four time zones.
- [x] Verify that the team picker requests only visible rows, puts selected teams first and cancels hidden work in the visibility test.
- [x] Test show interruption, rejected team IDs, capped logo retries and recovery using local images.
- [x] Verify [team logos, paging, keyboard selection and native fullscreen](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50516044912) with the browser and PHP.
- [x] Compare venue clocks, date changes and weather options across 363 cases in JavaScript and Python.
- [x] [Save venue options through the editor and compare all 363 cases in Chromium](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50516612974).
- [x] Check a three-minute simulation of the 2.6.3 player with the six non-sports scenes and show takeover.
- [x] Reproduce and fix top- and bottom-aligned natural label sizing jumps in the native renderer.
- [x] Compare 80 clipped composites and both ticker directions across every strip boundary and wrap.
- [x] [Verify natural text sizing, long ticker pixels and constrained performance after clipping](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50547786697).
- [x] Repeat the private three-minute playback test after the visible-area optimization.
- [x] Exercise a full 30-second sample history, hidden section, cancellation and show pause with a deterministic browser clock.
- [x] Check that the output sample reads no weather, sports, media or FPP HTTP data.
- [x] Run the 30-second sample across six scenes at 10 and 20 fps in simulated FPP, including pause and return.
- [x] Recheck import and scaling in 2.6.5 across 12 panel sizes and repeat the calendar and venue comparisons.
- [x] [Check measurement and copying with the preview off in Chromium and PHP](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50548321589).
- [x] Reproduce cumulative rounding and italic overhang drift at long ticker joins.
- [x] Compare whole and divided ticker widths and inspect joins moving past both panel edges.
- [x] Measure an isolated 128 × 64 clock and 40 px/s ticker at 10 and 20 fps with a simulated local FPP consumer.
- [x] Check the order, bounds, text and sampled strip sizes of 441 ticker layouts across 21 font choices.
- [x] Change metadata 600 times with scoring enabled on synthetic pinned and followed boards. Confirm zero triggers, then one score and one win per board.
- [x] Reopen cached logos with empty schedules at simulated ages of 1, 30, 90 and 180 days for all five leagues.
- [x] Repeat six-scene playback with the joined ticker build at 10 and 20 fps. Check pause, resume, all scene names and 540 frames over 12 panel sizes.
- [x] [Check browser and output agreement for split ticker text using PHP](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/50549231065).
- [x] Publish verified 2.6.6 to main. Leave installation to the controller owner after the show.
- [x] Review all four follow-up walkthroughs, including the commentary on the football board and the editor during a show.
- [x] Validate location coordinates, city results and time zones with offline tests.
- [x] Check tabbed tools, map selection, timeline and a browser-only draft during a paused show in Chromium.
- [x] Check a one-second game clock, a quarter-by-team strip, a field marker and independent scoreboard labels.
- [x] Add direct section selection, focused Text studio controls, seven-day sizing and one-step matching across selected scenes.
- [x] Sanitize custom TTF and OTF faces, load them from player storage and preserve the editable widget when exporting pixel paths.
- [x] Add sport-specific Game day settings, team timeouts, possession, field position, final winner and paged period scores.
- [x] Exercise the private layout and inspect simulated 128 × 64 live and overtime frames. See [2.9 verification](development-log.md#ar--290-designer-and-game-stats).
- [x] Give AM/PM its own placement, size, styling and direct preview selection. Add clock caption positions and a date code guide.
- [x] Exercise font sizes, ticker movement, clock part persistence and real FPP virtual models. See [3.0.1 verification](development-log.md#as--301-clock-and-small-text).
- [x] Show recent plays in the football footer with halftime information and preview samples. See [3.0.2 coverage](development-log.md#at--302-football-plays).
- [x] Add selection tools, whole-widget rotation, scheduled matchup rows and direct football previews. See [3.0.3 checks](development-log.md#au--303-widget-tools-and-football-previews).
- [ ] Measure physical PocketBeagle playback through scene changes and show takeover.

This is a phased update. The requirements below include overlapping acceptance checks and unimplemented features. Use the [resume instructions](development-log.md#resume) and compare the current revision with [automated checks](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/workflows/checks.yml) before continuing.

An empty box means remaining work or unverified behavior. The log separates work in progress, implemented changes, tests and blockers. Only check a box after verification. The findings in Part B are historical reports, not acceptance results.

---

# TURTLE CLOCK FPP — COMPLETE DEVELOPMENT MASTER PLAN

## Project information

**Project:** Turtle Clock FPP

**Reviewed version:** 2.0.2

**Repository:**
https://github.com/ravenridgelights-turtle/clock-plugin-fpp

**Plugin information:**
https://raw.githubusercontent.com/ravenridgelights-turtle/clock-plugin-fpp/main/pluginInfo.json

**FPP releases:**
https://github.com/FalconChristmas/fpp/releases

**Primary reference application:**
https://github.com/xLightsSequencer/xLights

---

# PART A — PROJECT OBJECTIVES AND DEVELOPMENT INSTRUCTIONS

## 1. Overall project objective

Develop Turtle Clock into a professional, highly customizable, real-time LED matrix designer combining the capabilities of:

- xLights text effects.
- xLights picture effects.
- Digital signage software.
- Advertising display software.
- Professional visual widget and layer editing.
- Live clocks and calendars.
- Weather displays.
- Stadium-style sports scoreboards.
- Year-round team information displays.
- Sports celebrations.
- Holiday countdowns.
- Birthday announcements.
- Images and animated GIFs.
- Video playback.
- FPP sequence and playlist integration.

Unlike xLights, Turtle Clock should continuously generate and update content through FPP without requiring users to create and render traditional lighting sequences.

The application must remain efficient enough to operate on PocketBeagle, Raspberry Pi and other supported FPP controllers.

**The primary design principle is that everything displayed on the LED matrix should be customizable through the designer, regardless of whether it originates from a widget, template, preset, live data source or animation.**

Users should not need to edit Python, JavaScript or configuration files manually to customize displayed content.

Do not unnecessarily rewrite the entire plugin. Improve, consolidate and extend the existing architecture.

## 2. Development and progress management instructions

This document is the complete development roadmap and supersedes all previous versions.

Before beginning implementation:

- Inspect the current repository and recent changes.
- Identify features that already exist and only require improvement.
- Review the current architecture.
- Reproduce reported problems.
- Establish baseline performance.
- Establish baseline test results.
- Identify dependencies between development tasks.

Create a persistent development checklist, such as `docs/development-roadmap.md`, containing all requirements in this document.

Maintain the checklist throughout development.

For each task, record:

- Not started.
- In progress.
- Implemented.
- Tested.
- Blocked.
- Remaining work.

Do not mark tasks complete simply because UI controls exist. Verify functionality through the editor, configuration validation, native renderer and simulated FPP output.

Work through the development phases in order.

Complete as much as possible without requiring repeated instructions from the user.

Make reasonable implementation decisions independently when they do not introduce destructive operations, compromise existing features or fundamentally change the project without justification.

If a task cannot be completed, document the reason and continue with other available tasks.

If a Codex session ends or reaches its usage limit, the next session should be able to read the persistent development checklist and continue without requiring the user to paste this entire roadmap again.

Do not publish private test configurations, media or personal information to the public repository without permission.

---

# PART B — EXISTING TEST RESULTS AND CONFIRMED PROBLEMS

## 3. Findings from previous source review and emulator testing

ChatGPT previously reviewed the source code and tested a temporary local copy using the existing FPP development emulator.

The supplied real-world configuration contained:

- 128 × 64 LED matrix.
- Nine scenes.
- 58 widgets.
- Six embedded image assets.
- 10 FPS animation target.
- Clocks.
- Weather information.
- Holiday countdowns.
- Sports scoreboards.
- Advertising content.
- Animated GIFs.
- Scrolling text.
- Marquee borders.
- Various transitions and effects.

Previously reported testing results:

- All nine scenes imported and rendered.
- All 58 widgets validated.
- All six embedded image assets imported.
- Simulated Santa scene achieved its 10 FPS output target.
- Average Santa scene render time was approximately 0.40 ms.
- Average frame processing time was approximately 2.32 ms.
- Five widgets silently substituted their selected OS fonts with DejaVu Sans.
- The Python test suite executed 254 tests and reported four assertion failures and eight subtest errors associated with an installed font.
- GFSPolyglot.otf produced extreme font measurements, including a reported width of 229,152 pixels.
- The supplied ticker's font size was reduced by outline and shadow effects.
- Image movement was limited by the widget's fitted raster and clipping boundaries.
- Layout resolution changes introduced cumulative rounding errors.
- Browser integration testing could not be completed because Chromium blocked access to the local fixture.

Independently reproduce and verify these findings.

The emulator's performance measurements are not representative benchmarks for actual PocketBeagle or Raspberry Pi hardware.

## 4. Additional findings from the latest screenshots and source inspection

The latest screenshots demonstrate several additional problems.

### Left sidebar

The available widget list, starter layout controls and active scene layers are stacked inside the same long scrolling sidebar.

This makes it difficult to locate widgets and difficult to access layers.

The user likes drag-and-drop layer ordering but cannot easily determine which layer is in front or behind another layer.

Relevant source:

- editor.php, particularly the widget library and layer sections.
- assets/editor.js, particularly layers().
- assets/editor.css.
- assets/workspace.js.

### Live scoreboard footer

The existing scoreboard footer generates scheduled start time, matchup and league/status information.

It does not adequately change the displayed information depending on whether the game is upcoming, live or completed.

Relevant source:

- clock/scoreboard.py.
- assets/renderer.js.
- clock/sports.py.

The Python scoreboard renderer currently generates the scheduled starting time regardless of game state when the footer is enabled.

The default live scoreboard should prioritize actual game information instead of continuing to display scheduled kickoff information.

### Team loading

The existing scoreboard and sports team selection interfaces require clicking a Load Teams button when a team catalog is not already available.

Relevant source:

- assets/editor.js, teamPicker().
- assets/editor.js, scoreboardControls().
- clock/sports.py, team_list().

Replace this manual loading requirement with automatic, cached, asynchronous team loading.

### Team searching

The existing sports ticker team search primarily performs basic substring matching.

The scoreboard team selector also presents a large team list that is difficult to navigate.

Implement a unified intelligent team picker supporting partial names, spelling mistakes, abbreviations and local team prioritization.

### Year-round team displays

A followed team can currently fall back to a generic league-name display with NO CURRENT GAME if the team profile is missing or unavailable.

The Georgia Tech screenshot demonstrates this problem.

A permanently followed team should retain its identity, colors, logo and relevant team information even when there are no currently scheduled games.

## 5. Supplied regression materials

When available, use:

- the private nine-scene layout.
- Private recording A — text rendering demonstration.
- Private recording B — xLights picture movement demonstration.
- Embedded Santa and reindeer GIF.
- Original radio announcement ticker.
- Latest sidebar screenshot.
- Latest Georgia Tech scoreboard screenshot.
- Latest Load NFL Teams screenshot.
- Existing repository test fixtures.

Keep private testing materials outside publicly committed fixtures unless permission is provided.

---

# PART C — TEXT RENDERING ENGINE

## 6. Fix and centralize the text rendering system

**Critical priority.**

Investigate:

- clock/render.py
- clock/fonts.py
- clock/text_effects.py
- assets/renderer.js
- assets/editor.js
- assets/glyphs.json
- tools/build_pixel_fonts.py

Specifically review:

- outline_metrics()
- font_for_height()
- text_height()
- text_font()
- plain_measure()
- plain_raster()
- text_image()
- paint_text()
- _paint_text()
- ticker_layout()
- ticker_strip()
- paint_mixed()
- Corresponding JavaScript implementations.

### Required fixes

- [x] Correct stretched, distorted and malformed characters.
- [x] Correct inconsistent font proportions.
- [x] Correct uneven character widths.
- [x] Correct excessive character spacing.
- [x] Correct inconsistent glyph height.
- [x] Preserve natural uppercase and lowercase proportions.
- [x] Preserve lowercase descenders.
- [x] Correct clipping of letters.
- [x] Correct clipping of punctuation.
- [x] Correct italic character overhangs.
- [x] Correct baseline alignment.
- [x] Preserve proper kerning.
- [x] Separate glyph advance width from visible glyph bounds.
- [x] Prevent font size from changing based solely on displayed characters.
- [x] Prevent punctuation from generating extreme font sizes.
- [x] Prevent changing clocks from unexpectedly resizing.
- [x] Prevent changing temperatures from unexpectedly resizing.
- [x] Prevent changing scores from unexpectedly resizing.
- [x] Improve consistency between static and scrolling text.
- [x] Improve consistency between static and animated text.
- [x] Preserve mixed-case readability.
- [x] Preserve intentional leading and trailing spaces.
- [x] Preserve intentional internal spaces.
- [x] Improve Unicode handling.
- [x] Improve emoji rendering.
- [x] Improve long ticker chunking.
- [x] Prevent gaps between ticker chunks.
- [x] Prevent missing characters in long tickers.
- [x] Support multiline text.
- [x] Support line breaks.
- [x] Support word wrapping.

### Correct the underlying font-sizing architecture

The current outline-font implementation measures the supplied string, adjusts internal font size, rasterizes the string and may crop and resize it again.

This can cause font sizing to depend on the characters currently displayed.

Investigate replacing content-dependent sizing with stable font metrics based on:

- Cap height.
- Ascent.
- Descent.
- Baseline.
- Glyph advance.
- Character bounds.
- Font line height.

The words HELLO, hello and gyp should retain their natural proportions when rendered at the same selected font size.

Do not repeatedly stretch individual strings simply to force them to occupy identical visible ink heights.

Preserve backward compatibility through explicit legacy sizing behavior where necessary.

### Centralized text architecture

Create a shared subsystem for:

1. Font selection.
2. Font loading.
3. Glyph measurement.
4. Text shaping.
5. Text layout.
6. Alignment.
7. Spacing.
8. Rasterization.
9. Text effects.
10. Text movement.
11. Final compositing.

Every text-based widget should use this subsystem rather than implementing incompatible sizing behavior.

## 7. Improve bitmap and LED pixel fonts

- [x] Preserve existing bitmap fonts.
- [x] Preserve saved font IDs.
- [x] Improve bitmap font quality at small resolutions.
- [x] Add optional integer-only bitmap scaling.
- [x] Improve selection of suitable native font grids.
- [x] Prevent missing strokes when downscaling.
- [x] Improve fractional scaling.
- [x] Preserve consistent stroke thickness.
- [x] Improve narrow characters.
- [x] Improve punctuation.
- [x] Improve bold bitmap fonts.
- [x] Improve seven-segment fonts.
- [x] Improve dot-matrix fonts.
- [x] Add additional LED-optimized fonts.
- [x] Add useful native bitmap font sizes.
- [x] Provide readable fonts for 32×32 matrices.
- [x] Provide readable fonts for 64×32 matrices.
- [x] Preserve smooth outline fonts.
- [x] Investigate xLights bitmap font designs.

Do not silently change the selected font design simply because another font fits better.

Make fallback behavior predictable and visible.

## 8. Fix installed OS font validation

Investigate GFSPolyglot.otf specifically.

The existing font catalog can accept installed fonts that Pillow opens successfully but cannot render required characters correctly.

- [x] Validate actual glyph coverage.
- [x] Test uppercase characters.
- [x] Test lowercase characters.
- [x] Test numbers.
- [x] Test punctuation.
- [x] Validate glyph dimensions.
- [x] Validate glyph advance widths.
- [x] Reject or flag invalid font measurements.
- [x] Prevent extreme font dimensions.
- [x] Prevent excessive raster allocations.
- [x] Detect fonts producing invisible text.
- [x] Distinguish specialized fonts from generally usable fonts.
- [x] Add reliable missing-character fallback.
- [x] Prevent malformed fonts from crashing the renderer.
- [x] Add regression tests for problematic fonts.

## 9. Improve font portability and font selection

Five widgets reportedly changed fonts during the supplied configuration import because their selected OS fonts were unavailable.

- [x] Preserve font family metadata.
- [x] Preserve font style metadata.
- [x] Improve font identification across installations.
- [x] Improve font identification across operating systems.
- [x] Warn when saved fonts are unavailable.
- [x] Do not silently substitute fonts.
- [x] Provide a missing-font replacement interface.
- [x] Display the original font selection.
- [x] Display the replacement font.
- [x] Provide visual font previews.
- [x] Add searchable font selection.
- [x] Organize fonts into families.
- [x] Distinguish pixel fonts from OS fonts.
- [x] Add font favorites.
- [x] Add recently used fonts.
- [x] Support regular fonts.
- [x] Support bold fonts.
- [x] Support italic fonts.
- [x] Support bold italic fonts.
- [x] Investigate user-uploaded TTF fonts.
- [x] Investigate user-uploaded OTF fonts.
- [x] Support portable fonts in project backups where licensing permits.
- [x] Prevent temporary fallback fonts from appearing as final previews.
- [x] Improve asynchronous font loading.
- [x] Invalidate caches when fonts change.

Validate uploaded fonts securely and preserve bounded rendering memory.

## 10. Fix text outlines, shadows and depth effects

The supplied layout includes a 16-pixel-high ticker using a 2-pixel outline and shadow.

Previous testing reported:

- Original effects: approximately 12 pixels available for text.
- Reduced effects: approximately 14 pixels.
- No effects: 16 pixels.

This causes text size to change when users adjust appearance settings.

- [x] Separate requested font size from effect padding.
- [x] Allow glyph size to remain fixed when adding effects.
- [x] Provide optional fit-including-effects behavior.
- [x] Provide optional clipping of effects.
- [x] Improve outlines around small characters.
- [x] Prevent outlines from destroying character interiors.
- [x] Prevent shadows from unexpectedly shrinking text.
- [x] Improve crisp outlines.
- [x] Preserve smooth outlines.
- [x] Provide independent outline color.
- [x] Provide independent outline thickness.
- [x] Provide independent shadow color.
- [x] Provide independent shadow X offset.
- [x] Provide independent shadow Y offset.
- [x] Preserve existing 3D effects.
- [x] Correct 3D depth clipping.
- [x] Improve effects applied to emoji.
- [x] Improve mixed text effects.
- [x] Display actual effective text height.
- [x] Warn when effects consume excessive available space.
- [x] Prevent animation effects from repeatedly distorting text rasters.

## 11. Universal text formatting controls

Every widget displaying text should have consistent formatting controls.

- [x] Font family.
- [x] Font style.
- [x] Native font size.
- [x] Exact pixel height.
- [x] Automatic fit-to-widget sizing.
- [x] Minimum automatic font size.
- [x] Maximum automatic font size.
- [x] Optional independent font width adjustment.
- [x] Character spacing.
- [x] Line spacing.
- [x] Word spacing where supported.
- [x] Horizontal alignment.
- [x] Vertical alignment.
- [x] Text padding.
- [x] Independent text X offset.
- [x] Independent text Y offset.
- [x] Text rotation.
- [x] Multiline text.
- [x] Word wrapping.
- [x] Overflow clipping.
- [x] Overflow scrolling.
- [x] Automatic shrinking.
- [x] Text color.
- [x] Background color.
- [x] Outline color and thickness.
- [x] Shadow color and offsets.
- [x] Opacity.
- [x] Crisp rendering.
- [x] Smooth rendering.
- [x] Independent text animation.
- [x] Existing 3D effects.
- [x] Existing perspective effects.

Clearly distinguish:

- Widget dimensions.
- Actual font size.
- Displayed text dimensions.
- Text position.
- Animation movement.
- Clipping boundaries.

Disable settings that do not apply to the current sizing mode.

Replace single-line text inputs with proper multiline editors where appropriate.

---

# PART D — EVERYTHING DISPLAYED MUST BE EDITABLE

## 12. Universal individual text component editing

**Critical user requirement.**

No text displayed on the LED panel should require editing Python or JavaScript source code.

Audit every widget, clock face, calendar, countdown, scoreboard, celebration, ticker, template, preset, starter layout, animation and fallback message.

Existing textStyles and scoreboardText overrides provide a foundation but are not consistently applied across all rendering paths.

### Every applicable component should support

- [x] Custom content.
- [x] Automatic dynamic content.
- [x] Hide/show.
- [x] Independent font.
- [x] Independent font style.
- [x] Independent font size.
- [x] Independent colors.
- [x] Independent alignment.
- [x] Independent position.
- [x] Independent dimensions.
- [x] Independent spacing.
- [x] Independent effects.
- [x] Independent movement.
- [x] Inherit parent widget settings.
- [x] Override parent widget settings.
- [x] Reset to default.

Allow users to select individual components through the inspector and directly from the canvas where practical.

Complex widgets and templates should behave like editable compositions rather than locked designs.

## 13. Clock widget customization

Make every applicable component independently editable:

- Hours.
- Minutes.
- Seconds.
- AM.
- PM.
- Colon.
- Other separators.
- Date.
- Weekday.
- Month.
- Year.
- Weather caption.
- Temperature.
- Word-clock text.
- Analog clock numbers and labels.

Audit all clock styles:

- Digital.
- Flip.
- Analog.
- Stacked.
- Diagonal.
- Words.
- Dot matrix.
- Ring.

Fix rendering paths that ignore text templates, font overrides, leading-zero settings, seconds settings, individual text styles, colors or alignment.

The dot clock currently forces a font in its renderer. Ensure style defaults do not override explicit user customization unnecessarily.

Allow independent positioning, sizing and styling of individual clock components.

## 14. Calendar and weekday customization

- [x] Editable weekday names.
- [x] Editable weekday abbreviations.
- [x] Editable month names.
- [x] Editable month abbreviations.
- [x] Custom date formatting.
- [x] Configurable separators.
- [x] Independent current-day color.
- [x] Independent inactive-day color.
- [x] Configurable weekday order.
- [x] Horizontal weekday layout.
- [x] Vertical weekday layout.
- [x] Independent text sizing.
- [x] Independent component positioning.

## 15. Countdown and holiday customization

Make these components editable:

- Event title.
- Countdown value.
- Days label.
- Hours label.
- Minutes label.
- Seconds label.
- Singular and plural captions.
- DAYS TO GO.
- TIME TO GO.
- SET DATE.
- CHOOSE A TARGET.
- Completed countdown messages.
- Christmas greetings.
- New Year greetings.
- Halloween greetings.
- Custom holiday messages.
- Icons.
- Emoji.
- Separators.
- Unit abbreviations.

Fix countdown paths where numbers, badge captions or completed messages bypass individual styling.

Allow separate formatting and positioning for countdown numbers, titles, units, captions, completion messages and icons.

Preserve holiday rollover and FPP trigger behavior.

## 16. Weather widget customization

Make the following customizable:

- Temperature.
- Temperature unit.
- Weather condition description.
- Humidity.
- Wind speed.
- Wind unit.
- Location name.
- Prefixes.
- Suffixes.
- Weather-unavailable messages.
- Weather icons.
- Fallback icons.

Allow multiple weather values inside one editable template.

When data is missing, allow users to display alternate text, alternate icons, hide components, retain the last valid value with a stale-data indication or use a fallback scene.

## 17. Birthday widget customization

Make the following independently editable:

- Birthday greeting.
- Person's name.
- Age.
- Days until birthday.
- Prefixes.
- Suffixes.
- Separators.
- No upcoming birthdays message.
- Custom birthday messages.

Allow independent formatting and positioning.

Preserve the existing birthday calendar and birthday-only scenes.

## 18. Tune-to, advertising and ticker customization

Allow independent formatting and editing of:

- TUNE TO label.
- Radio frequency.
- FM/AM band.
- Advertising headline.
- Advertising body text.
- Promotional captions.
- Website addresses.
- Show schedules.
- Business announcements.
- Sports ticker content.
- Custom scrolling messages.

Support static text mixed with live dynamic content.

Support multiline messages and individually styled components.

## 19. Centralized dynamic text template engine

Create one consistent template engine shared across widgets and both rendering environments.

- [x] Preserve existing supported variables.
- [x] Add a visual variable picker.
- [x] Display variables relevant to the selected widget.
- [x] Support static text mixed with live data.
- [x] Support multiple variables in one message.
- [x] Support multiline templates.
- [x] Support prefixes and suffixes.
- [x] Support custom separators.
- [x] Support singular and plural labels.
- [x] Support configurable fallback text.
- [x] Display resolved text in the editor.
- [x] Distinguish automatic text.
- [x] Distinguish custom text.
- [x] Distinguish hidden text.
- [x] Validate variables safely.
- [x] Warn about unsupported variables.
- [x] Prevent arbitrary code execution.
- [x] Ensure identical behavior in Python and JavaScript.
- [x] Load emoji from nested text sections.
- [x] Load emoji from custom templates.
- [x] Load emoji from celebration messages.

Proposed examples:

TIME: {time}

{hour}:{minute} {ampm}

TUNE TO {station} {band}

{temp} — {weather}

{days} DAYS UNTIL CHRISTMAS

{awayTeam} {awayScore} - {homeScore} {homeTeam}

HAPPY BIRTHDAY {name}!

Use existing variable names where possible and provide backward-compatible aliases.

---

# PART E — COMPLETE SPORTS SCOREBOARD OVERHAUL

## 20. Create professional stadium-style sports scoreboards

**Critical new requirement.**

The sports scoreboard should look like a real scoreboard someone would see while sitting in a stadium, arena or ballpark.

The existing scoreboard is a useful foundation but currently displays limited information.

Improve the default templates for:

- NFL.
- College football.
- NBA.
- NHL.
- MLB.
- Future supported sports where appropriate.

Each sport should have layouts appropriate to its rules and available game data.

Do not use one generic layout for every sport if sport-specific information can make the scoreboard more useful.

Retain the existing scoreboard as a legacy layout for backward compatibility.

## 21. Expand live sports data collection

Review the existing sports parser:

- clock/sports.py, games_from().
- clock/sports.py, summary_from().
- clock/sports.py, scoreboard_game().
- Existing ESPN scoreboard, summary and team schedule integrations.

The current parser primarily retains team identity, score, game state, game clock, period, scheduled date and basic status.

Expand the normalized game data model to include additional fields when available.

### General game information

- [x] Home team.
- [x] Away team.
- [x] Team logos.
- [x] Team primary colors.
- [x] Team secondary colors.
- [x] Total scores.
- [x] Current game clock.
- [x] Current quarter, period or inning.
- [x] Game status.
- [x] Scheduled start time.
- [x] Actual start time, when provided.
- [x] Game location.
- [x] Stadium or arena name.
- [x] Venue city.
- [x] Venue timezone.
- [x] Broadcast network.
- [x] Team records.
- [x] Team rankings.
- [x] Attendance, when available.
- [x] Scoring summary.
- [x] Most recent scoring event.
- [x] Game weather.
- [x] Game temperature.
- [x] Last updated timestamp.

### Data handling requirements

Inspect actual provider responses before implementing fields.

Not every league or game will expose every statistic.

Do not fabricate unavailable data.

Distinguish missing data from a legitimate value of zero.

Do not assume missing timeout information means a team has no timeouts remaining.

Normalize supported fields consistently and omit unavailable sections gracefully.

Maintain compatibility with existing cached data.

## 22. Football-specific scoreboard improvements

For NFL and college football, support:

- [x] Total home score.
- [x] Total away score.
- [x] Current quarter.
- [x] Game clock.
- [x] Overtime.
- [x] Individual first-quarter scores.
- [x] Individual second-quarter scores.
- [x] Individual third-quarter scores.
- [x] Individual fourth-quarter scores.
- [x] Overtime scoring.
- [x] Home team remaining timeouts.
- [x] Away team remaining timeouts.
- [x] Possession indicator.
- [x] Down.
- [x] Distance.
- [x] Yard line.
- [x] Field position.
- [x] Red zone indicator.
- [x] Last play description.
- [x] Last scoring play.
- [x] Halftime status.
- [x] Final status.
- [x] Team records.
- [x] Team rankings where applicable.

Where available, represent remaining timeouts visually using small illuminated indicators similar to a stadium scoreboard.

Make timeout indicator count configurable or based on the sport's actual rules and data.

Allow users to enable or disable each statistic individually.

### Proposed football scoreboard arrangement

The default layout should prioritize:

- Away team logo and abbreviation.
- Home team logo and abbreviation.
- Large total scores.
- Current quarter and game clock.
- Possession and timeout indicators.
- Lower information area showing quarter-by-quarter scores, down and distance or other relevant information.

For small matrices, provide a compact version or rotate secondary information rather than making everything unreadably small.

## 23. Basketball-specific scoreboard improvements

For NBA and future supported basketball leagues:

- [x] Total scores.
- [x] Current quarter or half.
- [x] Game clock.
- [x] Individual quarter or half scores.
- [x] Overtime scoring.
- [x] Remaining timeouts.
- [x] Possession indicator, where available.
- [x] Shot clock, where available.
- [x] Team fouls.
- [x] Bonus indicator.
- [x] Last scoring play.
- [x] Team records.
- [x] Halftime status.
- [x] Final status.

Provide layouts suitable for basketball rather than adapting football labels incorrectly.

## 24. Hockey-specific scoreboard improvements

For NHL:

- [x] Total goals.
- [x] Current period.
- [x] Game clock.
- [x] Individual period scores.
- [x] Overtime status.
- [x] Shootout status.
- [x] Shootout scores, where available.
- [x] Shots on goal.
- [x] Power-play indicator.
- [x] Penalty information.
- [x] Penalty time remaining.
- [x] Empty-net indicator, where available.
- [x] Last goal information.
- [x] Team records.
- [x] Final status.

## 25. Baseball-specific scoreboard improvements

For MLB:

- [x] Total runs.
- [x] Current inning.
- [x] Top or bottom of inning.
- [x] Individual inning scores.
- [x] Extra innings.
- [x] Hits.
- [x] Errors.
- [x] Balls.
- [x] Strikes.
- [x] Outs.
- [x] Base runner indicators.
- [x] Current batter, where available.
- [x] Current pitcher, where available.
- [x] Last scoring play.
- [x] Weather.
- [x] Temperature.
- [x] Final status.

Create optional stadium-style baseball line scores.

For example, the lower section could display inning numbers and each team's runs per inning, followed by totals.

Do not force a nine-inning scoreboard to fit into an unreadable 128-pixel area.

Support paging, scrolling or displaying selected innings when necessary.

## 26. Make scoreboard layouts change automatically with game state

The default scoreboard should not display the same footer information throughout every game state.

Create separate default layouts or state-aware components for:

- Upcoming games.
- Live games.
- Halftime.
- Intermissions.
- Overtime.
- Delayed games.
- Suspended games.
- Postponed games.
- Canceled games.
- Completed games.
- No scheduled games.
- Offseason.
- Unavailable data.

### Upcoming game defaults

Display:

- Team logos.
- Team names or abbreviations.
- VS.
- Scheduled date.
- Scheduled start time.
- Venue.
- Broadcast information where available.
- Weather or forecast where appropriate.
- Time until the game begins.
- Team records.

### Live game defaults

Display:

- Current total scores.
- Team logos.
- Game clock.
- Current quarter, period or inning.
- Possession or sport-specific indicators.
- Remaining timeouts where applicable.
- Quarter, period or inning scoring.
- Relevant game statistics.
- NFL LIVE, NCAA LIVE, NBA LIVE, NHL LIVE or MLB LIVE as appropriate.
- Game location weather or temperature where available.

The scheduled game starting time should not remain the primary information in the live scoreboard footer.

Retain scheduled start time as an optional editable component.

### Halftime or intermission defaults

Display:

- Current score.
- HALFTIME or INTERMISSION.
- Scoring breakdown.
- Relevant game statistics.
- Game location information.

### Completed game defaults

Display:

- Final score.
- Winning team indication.
- FINAL.
- Final scoring breakdown.
- Team records where available.
- Next scheduled game where appropriate.

Preserve the existing final-score retention behavior, with configurable duration.

## 27. Improve scoreboard footer information

Replace the limited fixed footer with a flexible information area.

Allow users to choose which information appears at the bottom of the scoreboard.

Supported footer components should include:

- [x] League and game status.
- [x] Game clock.
- [x] Current quarter.
- [x] Current period.
- [x] Current inning.
- [x] Quarter-by-quarter scores.
- [x] Period-by-period scores.
- [x] Inning-by-inning scores.
- [x] Timeouts.
- [x] Possession.
- [x] Down and distance.
- [x] Yard line.
- [x] Shots on goal.
- [x] Hits and errors.
- [x] Ball, strike and out counts.
- [x] Team records.
- [x] Team rankings.
- [x] Last scoring event.
- [x] Game location.
- [x] Stadium name.
- [x] Game temperature.
- [x] Game weather.
- [x] Local time at the game location.
- [x] Scheduled game starting time.
- [x] Broadcast network.
- [x] Custom messages.

Allow the user to:

- Enable or disable each component.
- Rearrange component order.
- Select independent fonts.
- Select independent colors.
- Resize individual components.
- Reposition components.
- Choose static, scrolling or rotating information.
- Set information rotation intervals.
- Configure display priority.
- Set different information for upcoming, live and completed games.

Do not display duplicate information unnecessarily.

On small panels, rotate secondary information while keeping primary scores and game status stable.

## 28. Add game-location weather and temperature

The game location should have its own weather information, separate from the FPP controller's local weather widget.

For example, if the user lives in Georgia and is displaying a game in California, the scoreboard should optionally show California stadium weather.

- [x] Retrieve venue location when available.
- [x] Retrieve venue coordinates when available.
- [x] Determine venue timezone.
- [x] Obtain weather at the actual game location.
- [x] Display current outdoor temperature.
- [x] Display weather condition.
- [x] Display weather icon.
- [x] Display wind speed.
- [x] Display precipitation information where available.
- [x] Display humidity where available.
- [x] Support Fahrenheit.
- [x] Support Celsius.
- [x] Support upcoming game forecasts when available.
- [x] Distinguish forecasts from current conditions.
- [x] Support indoor or dome venue indicators when known.
- [x] Do not misrepresent outside weather as indoor stadium conditions.
- [x] Allow venue weather to be hidden.
- [x] Allow independent venue weather formatting.
- [x] Allow custom weather captions.

Investigate whether ESPN provides usable weather and venue metadata.

Where necessary, reuse the existing Open-Meteo integration to obtain weather from verified venue coordinates.

Avoid unnecessary geocoding or repeated weather requests.

Cache venue coordinates and weather.

Weather should update at an appropriate weather-data interval, not every time scores update.

## 29. Add local time at the game location

Provide an optional stadium-local clock.

- [x] Determine the actual venue timezone.
- [x] Display current local time at the venue.
- [x] Display optional timezone abbreviation.
- [x] Support 12-hour formatting.
- [x] Support 24-hour formatting.
- [x] Support AM/PM.
- [x] Support custom time templates.
- [x] Display optional venue date.
- [x] Handle daylight saving time correctly.
- [x] Distinguish venue-local time from the user's local time.
- [x] Allow scheduled starting time to be displayed in either timezone.
- [x] Provide optional dual-time display.

Keep the actual game clock separate from real-world stadium-local time.

The game clock and score must respect configured sports streaming delay.

## 30. Make every scoreboard component independently editable

Apply all universal text and formatting requirements to every sports scoreboard component.

This includes:

- Team names.
- Team abbreviations.
- Team scores.
- Team logos.
- VS.
- Score separators.
- Game clock.
- Quarter labels.
- Period labels.
- Inning labels.
- Overtime labels.
- Possession indicators.
- Timeout indicators.
- Down and distance.
- Yard line.
- Team records.
- Team rankings.
- Score breakdowns.
- Venue.
- Weather.
- Temperature.
- Stadium-local time.
- League information.
- Upcoming game information.
- LIVE labels.
- HALFTIME labels.
- FINAL labels.
- Postponed messages.
- Delayed messages.
- Canceled messages.
- Fallback messages.
- Offseason messages.

Each component should support independent positioning, dimensions, color, font, font size, alignment, visibility and applicable movement.

Do not unnecessarily discard text effects when rendering individual scoreboard labels.

Users should be able to customize the complete scoreboard template without changing source code.

## 31. Add scoreboard layout presets appropriate for different panel sizes

Provide several fully editable starting layouts.

Suggested presets:

- Classic stadium scoreboard.
- Compact scoreboard.
- Large score scoreboard.
- Detailed game statistics.
- Quarter-by-quarter football scoreboard.
- Basketball arena scoreboard.
- Hockey arena scoreboard.
- Baseball line scoreboard.
- Upcoming matchup.
- Final score.
- Team identity card.
- Offseason team display.
- Next game countdown.
- Game-day weather display.

Optimize default layouts for common resolutions.

For a 128×64 matrix:

- Keep team logos recognizable.
- Keep the total score readable.
- Keep game clock and game state readable.
- Avoid excessive text.
- Use a rotating lower information section when necessary.
- Avoid distorting fonts to force information into small spaces.

Larger panels should be able to display additional information simultaneously.

Provide visual previews when selecting scoreboard presets.

All presets must remain editable.

---

# PART F — YEAR-ROUND TEAM DISPLAYS AND OFFSEASON BEHAVIOR

## 32. Improve permanent followed-team displays

**Critical new requirement.**

The user has several sports teams they want to display throughout the year, regardless of whether games are currently scheduled.

A followed-team scene should not become unattractive or unusable during the offseason.

The supplied Georgia Tech screenshot shows a large NCAAF label and NO CURRENT GAME message despite Georgia Tech Yellow Jackets being selected.

This is unacceptable as the default permanent team display.

When a specific team is selected, retain that team's identity even if no current game is available.

- [x] Always retain the followed team's name.
- [x] Always retain the followed team's abbreviation.
- [x] Retain the team's logo.
- [x] Retain primary and secondary team colors.
- [x] Persist team profile information.
- [x] Persist usable cached logos.
- [x] Restore team identity after restarting FPP.
- [x] Restore team identity without an active game.
- [x] Restore team identity when ESPN is temporarily unavailable.
- [x] Do not fall back unnecessarily to a generic league-name display.
- [x] Do not require manual team loading to render the team identity.
- [x] Preserve followed-team displays across seasons.

Keep existing automatically generated individual-game scenes separate from permanent followed-team scenes.

Do not expire or delete a user-created permanent team scene simply because a game finishes or the season ends.

## 33. Add attractive offseason and waiting-card templates

When no game is available, display a professionally designed team information card rather than simply showing NO CURRENT GAME.

Possible display states:

### Offseason

- Team logo.
- Team name.
- Team colors.
- OFFSEASON.
- Next season year.
- Next scheduled game if known.
- Season-start countdown if known.

### Season completed

- Team logo.
- Team name.
- SEASON COMPLETE.
- Final season record.
- Final ranking where available.
- Conference or division standing where available.
- Most recent result.
- Next season information if available.

### Schedule not yet released

- Team logo.
- Team name.
- NEXT SEASON.
- SCHEDULE NOT ANNOUNCED.
- Previous season record if available.
- Custom team message.

### Upcoming season

- Team logo.
- Team name.
- SEASON OPENER.
- First scheduled opponent.
- First game date.
- First game starting time.
- Countdown to the first game.

### Between games

- Team logo.
- Team name.
- Next opponent.
- Next game date.
- Next game time.
- Venue.
- Countdown to next game.
- Recent result.
- Current team record.

### Bye week

Where verified by schedule data:

- Team logo.
- Team name.
- BYE WEEK.
- Next scheduled game.
- Countdown to next game.

### Data unavailable

- Retain cached team logo.
- Retain cached team name.
- Retain team colors.
- Display a configurable unavailable-data message.
- Optionally display last updated information.

Do not present a temporary API failure as proof that the team is in the offseason.

Do not invent a season start date or announce a schedule that has not been released.

## 34. Add team season information

Investigate available ESPN team, schedule, standings and season data.

Retain and normalize useful information when available.

- [x] Current season year.
- [x] Season type.
- [x] Preseason status.
- [x] Regular-season status.
- [x] Postseason status.
- [x] Offseason status.
- [x] Team record.
- [x] Wins.
- [x] Losses.
- [x] Ties.
- [x] Conference.
- [x] Division.
- [x] Conference record.
- [x] Conference standing.
- [x] Division standing.
- [x] League standing.
- [x] Current ranking.
- [x] Previous season record.
- [x] First scheduled game of the season.
- [x] Next scheduled game.
- [x] Most recent completed game.
- [x] Last game score.
- [x] Season opener date.
- [x] Season opener opponent.
- [x] Season schedule availability.
- [x] Verified season completion status.

Keep older season statistics clearly identified by season year.

Do not treat a partial schedule as a complete season schedule.

Avoid guessing season completion when data is incomplete.

## 35. Automatically discover newly scheduled games

A permanently followed team must automatically pick up newly announced games and the next season's first game.

The user should not have to recreate the scene, reload the team or manually search for games every season.

Review:

- Existing team schedule fetching.
- Existing nextEvent handling.
- Existing schedule fallback logic.
- Existing game caching.
- Existing automatic sports scene generation.
- Existing team-follow behavior.

Expand schedule discovery beyond the current short-term league scoreboard window.

- [x] Check team schedules automatically.
- [x] Discover future scheduled games.
- [x] Discover newly published schedules.
- [x] Discover newly announced season openers.
- [x] Detect schedule changes.
- [x] Detect game time changes.
- [x] Detect opponent changes.
- [x] Detect postponed games.
- [x] Detect canceled games.
- [x] Detect games added to the schedule.
- [x] Handle season transitions.
- [x] Handle calendar-year transitions.
- [x] Automatically replace an offseason card with an upcoming matchup when a game becomes available.
- [x] Automatically transition from upcoming to live.
- [x] Automatically transition from live to final.
- [x] Automatically return to next-game or team information afterward.

Use adaptive polling.

Live games may need frequent updates.

Teams with no scheduled games should use a much slower polling interval, such as several hours or daily, depending on provider capabilities and current scheduling conditions.

Increase polling frequency as a scheduled game approaches.

Preserve existing API backoff and rate-limit protections.

## 36. Add configurable permanent team display modes

Allow users to choose from:

- Automatic — follow current game.
- Automatic — retain final, then show next game.
- Permanent team information.
- Always show next scheduled game.
- Season countdown.
- Offseason card.
- Team standings.
- Team schedule rotation.
- Most recent game result.
- Specific pinned game.
- Custom state-aware template.

Allow users to configure:

- How long completed games remain visible.
- Whether offseason information is displayed.
- Whether next-game information is displayed.
- Whether season statistics are displayed.
- Whether game-day weather is displayed.
- Whether venue-local time is displayed.
- Whether the card rotates through information.
- Whether unavailable data hides a component.
- Which template is used for each state.

The default Automatic mode should provide useful year-round behavior without requiring manual intervention.

---

# PART G — AUTOMATIC TEAM LOADING AND INTELLIGENT TEAM SEARCH

## 37. Remove the manual Load Teams requirement

The current scoreboard interface requires the user to click Load NFL Teams, Load College Football Teams or similar buttons before team selections appear.

Replace this with automatic loading.

When the user selects a sports league:

- [x] Automatically request its team catalog.
- [x] Immediately display cached teams when available.
- [x] Fetch fresh information asynchronously when required.
- [x] Automatically display team logos.
- [x] Show a loading indicator while retrieving data.
- [x] Keep the interface responsive.
- [x] Display useful error messages.
- [x] Retain cached teams when refreshing fails.
- [x] Provide an optional retry button.
- [x] Provide an optional refresh button.
- [x] Do not require manual loading during normal operation.

Apply this behavior to:

- Sports scoreboards.
- Sports tickers.
- Automatic sports scene creation.
- Sports celebration configuration.
- Team-follow settings.
- Other team selection interfaces.

Prevent duplicate simultaneous team catalog requests.

If the user changes leagues while a request is running, do not allow the old response to overwrite the newly selected league.

Do not repeatedly reload team catalogs when the inspector rebuilds.

Preserve existing team catalog caching.

## 38. Automatically load and cache team logos

- [x] Display team logos inside the team picker.
- [x] Display the selected team's logo.
- [x] Fetch logos on demand.
- [x] Cache logos locally.
- [x] Reuse existing logo cache infrastructure.
- [x] Preserve logos across FPP restarts where appropriate.
- [x] Display meaningful placeholders when unavailable.
- [x] Automatically retry failed logo downloads using backoff.
- [x] Avoid downloading every college team logo simultaneously.
- [x] Prioritize visible team search results.
- [x] Prioritize selected teams.
- [x] Preserve existing logo security validation.
- [x] Preserve bounded runtime cache behavior.

Users should not need to start a game or manually load teams before a permanently selected team's logo becomes visible.

## 39. Replace large team dropdowns with a searchable team picker

College football has a particularly large team list.

A standard dropdown containing hundreds of teams is not sufficient.

Create a shared searchable team picker.

Each team result should display:

- Team logo.
- Full team name.
- Abbreviation.
- School or franchise name.
- City or location where available.
- Conference or division where available.
- Favorite indicator.
- Followed-team indicator.

Provide:

- [x] Search input.
- [x] Instant filtered results.
- [x] Keyboard navigation.
- [x] Scrollable search results.
- [x] Clear selected team.
- [x] Recently selected teams.
- [x] Favorite teams.
- [x] Nearby teams.
- [x] Conference filtering.
- [x] Division filtering.
- [x] Alphabetical sorting.
- [x] Appropriate grouping.
- [x] Virtualized results where necessary.

Avoid large, slow, fully populated dropdowns.

Use a single-selection picker for individual followed-team scoreboards.

Use a multi-selection picker where sports tickers support following multiple teams.

## 40. Add intelligent typo-tolerant team search

The current basic substring search is insufficient.

Implement fuzzy matching.

Users should be able to find teams using:

- Partial team names.
- Partial school names.
- Mascot names.
- City names.
- State names.
- Team abbreviations.
- Common nicknames.
- Alternate spellings.
- Minor spelling mistakes.
- Multiple search words in different orders.

Examples:

Searching for Georgia Tech Yellow Jackets should work using:

- Georgia Tech.
- Georgia.
- Tech.
- Jackets.
- Yellow Jackets.
- GT.
- GA Tech.
- Georga Tech.
- Gorgia Tech.
- Georg Tech.

Similar matching should work for other teams.

Search normalization should account for:

- Uppercase and lowercase.
- Punctuation.
- Hyphens.
- Multiple spaces.
- Accents.
- Common abbreviations.
- Common aliases.
- Minor typographical errors.

Investigate a lightweight fuzzy-search implementation or suitable small JavaScript library.

Rank results by:

1. Exact abbreviation or exact name.
2. Exact normalized alias.
3. Name prefix.
4. Partial word matches.
5. Fuzzy spelling similarity.
6. Favorite or local-team relevance where appropriate.

Do not allow location ranking to override a clearly stronger text match.

Do not automatically select the wrong team because it has a similar name.

The user should confirm the desired result.

## 41. Prioritize local teams in the team picker

The user wants nearby teams to appear first instead of scrolling through hundreds of unrelated college teams.

Reuse the existing FPP location settings or the configured weather location where appropriate.

Do not require external browser geolocation.

Allow the user to specify or override their preferred sports location.

- [x] Determine configured local city.
- [x] Determine configured local state.
- [x] Use configured latitude and longitude where available.
- [x] Identify local teams using verified location metadata.
- [x] Identify nearby colleges.
- [x] Identify nearby professional teams.
- [x] Rank nearby teams by distance where reliable coordinates exist.
- [x] Provide a Nearby Teams section.
- [x] Display Favorite Teams near the top.
- [x] Display Recently Used Teams.
- [x] Display all other teams afterward.
- [x] Allow location prioritization to be disabled.
- [x] Allow the user to manually choose preferred local teams.
- [x] Preserve preferences across sessions.

For example, a local college could appear before a distant one in an unfiltered list.

For NFL, nearby or regional teams may appear first.

Apply equivalent behavior to other leagues.

Do not assume a nearby team is automatically the user's favorite team.

When team location metadata is unavailable, fall back gracefully to state, region, favorites and alphabetical sorting.

## 42. Preserve sports celebrations and scoring actions

Make all celebration text editable:

- Touchdown.
- Field goal.
- Goal.
- Home run.
- Score.
- Win.
- Team name.
- Final score.
- Custom scoring messages.
- Custom winning messages.

Allow customized celebrations to use normal editable widgets.

Allow independent customization of:

- Text.
- Fonts.
- Colors.
- Images.
- Logos.
- Movement.
- Effects.
- Position.
- Timing.

Preserve:

- Existing scoring events.
- Existing remote FPP actions.
- Existing local FPP actions.
- Existing score streaming delay.
- Existing duplicate-event protections.
- Existing durable event claims.
- Existing baseline behavior.

Additional statistics must not accidentally trigger scoring animations or FPP playback actions.

Schedule changes, timeout changes, weather updates, team catalog updates and offseason transitions must not generate false scoring events.

## 43. Sports data performance and reliability requirements

Additional scoreboard information must not overwhelm FPP hardware or external providers.

- [x] Reuse existing ESPN requests wherever possible.
- [x] Parse additional fields from responses already being retrieved.
- [x] Avoid separate requests for each individual statistic.
- [x] Share game data between widgets.
- [x] Share team profile data between scenes.
- [x] Share venue information between scenes.
- [x] Cache weather by venue.
- [x] Cache venue coordinates.
- [x] Cache venue timezones.
- [x] Cache season metadata.
- [x] Use adaptive polling.
- [x] Preserve show-priority behavior.
- [x] Preserve background sleep behavior.
- [x] Preserve retry backoff.
- [x] Preserve streaming delay.
- [x] Keep score, game clock, period, possession, timeouts and scoring breakdown synchronized.
- [x] Avoid revealing newer scores through statistics when streaming delay is enabled.
- [x] Retain useful cached information during provider outages.
- [x] Clearly distinguish stale information.
- [x] Avoid fabricating missing statistics.
- [x] Limit unnecessary history retention.
- [x] Preserve resource limits.

---

# PART H — XLIGHTS-STYLE IMAGE AND TEXT MOVEMENT

## 44. Implement a dedicated image movement engine

**Critical feature demonstrated in the Santa and reindeer video.**

Use the xLights Pictures effect as the primary reference.

The existing Turtle Clock implementation fits images into widget-sized rasters before applying general layer transformations.

This can limit movement and prematurely clip or resize images.

The desired behavior:

- The GIF animates independently.
- The entire animated picture moves across the matrix.
- The picture retains its selected dimensions.
- Movement speed does not affect GIF playback.
- The picture can begin completely off-screen.
- The picture can finish completely off-screen.
- Movement can repeat continuously.

Separate:

1. Original image dimensions.
2. Displayed image dimensions.
3. Widget viewport dimensions.
4. Physical matrix dimensions.
5. GIF playback timing.
6. Movement position.
7. Movement timing.
8. Clipping area.

Users should not need to resize the entire widget to resize the artwork inside it.

## 45. Image movement modes

Implement or adapt:

- [x] Stationary.
- [x] Move left.
- [x] Move right.
- [x] Move up.
- [x] Move down.
- [x] Move diagonally up-left.
- [x] Move diagonally up-right.
- [x] Move diagonally down-left.
- [x] Move diagonally down-right.
- [x] Custom vector movement.
- [x] Move once.
- [x] Move once and hold.
- [x] Up once.
- [x] Down once.
- [x] Bounce.
- [x] Ping-pong.
- [x] Peekaboo.
- [x] Peekaboo 90 degrees.
- [x] Peekaboo 180 degrees.
- [x] Peekaboo 270 degrees.
- [x] Wiggle.
- [x] Flag wave.
- [x] Zoom in.
- [x] Zoom out.
- [x] Tile left.
- [x] Tile right.
- [x] Tile up.
- [x] Tile down.
- [x] Rotation.
- [x] Combined movement, scaling and rotation.

Some are direct xLights movement modes, while others are proposed extensions.

## 46. Image appearance and movement controls

- [x] Native image size.
- [x] Preserve aspect ratio.
- [x] Fit inside.
- [x] Fill and crop.
- [x] Stretch.
- [x] Independent image width.
- [x] Independent image height.
- [x] Image anchor point.
- [x] Horizontal image alignment.
- [x] Vertical image alignment.
- [x] Image X offset.
- [x] Image Y offset.
- [x] Start X coordinate.
- [x] Start Y coordinate.
- [x] End X coordinate.
- [x] End Y coordinate.
- [x] Start scale.
- [x] End scale.
- [x] Movement speed in pixels per second.
- [x] Movement duration.
- [x] Movement easing.
- [x] Independent GIF playback speed.
- [x] Loop GIF playback.
- [x] Loop movement.
- [x] Reverse movement.
- [x] Ping-pong movement.
- [x] Start hold time.
- [x] End hold time.
- [x] Spacing between repeated images.
- [x] Move completely off-screen before repeating.
- [x] Automatically calculate off-screen starting positions.
- [x] Automatically calculate off-screen ending positions.
- [x] Automatically calculate travel distance.
- [x] Optional transparent-margin trimming.
- [x] Transparent black.
- [x] Adjustable transparent-black threshold.
- [x] Preserve PNG transparency.
- [x] Preserve GIF transparency.
- [x] Preserve existing crop controls.
- [x] Preserve horizontal flipping.
- [x] Preserve vertical flipping.
- [x] Clip movement to widget viewport.
- [x] Optional movement across the entire matrix.

Define one authoritative timing mode when supporting both duration and pixels-per-second controls.

Transparent-margin trimming must preserve consistent frame alignment and must not cause GIF frames to jump.

## 47. Media compatibility and Santa regression test

Support the movement system with:

- Static images.
- Transparent PNGs.
- Animated GIFs.
- Uploaded backgrounds.
- Logos.
- Other supported image formats.

Investigate extending the system to video widgets without unnecessary decoding overhead.

Use the supplied Santa and reindeer GIF to test:

- Small Santa moving across a full 128×64 matrix.
- Left-to-right movement.
- Right-to-left movement.
- Vertical movement.
- Diagonal movement.
- Completely off-screen entry.
- Completely off-screen exit.
- Independent GIF playback.
- Continuous looping.
- Moving while scaling.
- Moving over a clock.
- Moving over other widgets.
- Transparent backgrounds.
- Browser/native consistency.

A small image must be able to travel across a large matrix without being enlarged to fill it.

## 48. Improve text movement and scrolling

Use xLights TextEffect as a reference.

- [x] Smooth horizontal scrolling.
- [x] Smooth vertical scrolling.
- [x] Diagonal scrolling.
- [x] Custom vector movement.
- [x] Start X/Y coordinates.
- [x] End X/Y coordinates.
- [x] Independent text position.
- [x] Move to center and hold.
- [x] Move once and hold.
- [x] Continuous looping.
- [x] Back-and-forth movement.
- [x] Ping-pong movement.
- [x] Word-by-word movement.
- [x] Vertical text orientation.
- [x] Text rotation.
- [x] Adjustable scroll gap.
- [x] Adjustable movement speed.
- [x] Configurable starting position.
- [x] Configurable off-screen entry.
- [x] Configurable off-screen exit.
- [x] Preserve train perspective effects.
- [x] Preserve approach effects.
- [x] Preserve recede effects.
- [x] Preserve existing 3D motion.
- [x] Preserve natural font proportions.
- [x] Keep movement independent of achieved FPS.

The supplied ticker contains a normal ticker speed of 30 and separate text motion speed of 42.

Consolidate these controls or clearly distinguish their purposes.

Users should not have to determine which hidden speed setting overrides another.

---

# PART I — COMPLETE DESIGNER AND SIDEBAR REDESIGN

## 49. Completely reorganize the left sidebar

**Critical new usability requirement.**

The current left sidebar combines:

- Available widgets.
- Starter layouts.
- Instructions.
- Widgets used in the current scene.
- Layer ordering.
- Layer help.

All of this is stacked vertically in a single scrolling area.

The user dislikes having to scroll through the entire widget library to reach active layers.

Completely separate the available widget library from the active scene layer list.

### Recommended workspace arrangement

Left side:

- Dedicated widget library tab or drawer.
- Dedicated active scene layers tab or panel.
- Dedicated templates tab or drawer.
- Dedicated media library access.

Center:

- Main LED matrix canvas.
- Preview controls.
- Zoom controls.
- Optional alignment guides.
- Optional animation timeline.

Right side:

- Selected widget properties.
- Individual component properties.
- Appearance and animation controls.

The active scene layer list should be the primary easily accessible section while editing.

Adding a new widget should not require permanently displaying the complete widget library above the layers.

Possible implementation:

- An Add Widget button opens a categorized widget picker.
- The Layers panel remains visible.
- A separate Templates button opens starter and saved templates.
- A separate Media button opens the media browser.

Alternatively, use clear tabs for Layers, Widgets, Templates and Media.

Choose the implementation that works best within the existing FPP interface.

### Sidebar requirements

- [x] Separate widget library from active layers.
- [x] Keep layers accessible without scrolling through available widgets.
- [x] Separate starter templates from layer management.
- [x] Remove unnecessary instructional paragraphs.
- [x] Replace lengthy help with tooltips.
- [x] Provide a collapsible sidebar.
- [x] Provide adjustable sidebar width where practical.
- [x] Preserve sidebar state.
- [x] Allow individual panel scrolling.
- [x] Avoid scrolling the whole editor to reach essential controls.
- [x] Keep the canvas visible while editing.
- [x] Improve use of available screen space.
- [x] Support smaller screens.
- [x] Maintain FPP theme compatibility.

## 50. Make layer ordering visually obvious

The user likes drag-and-drop ordering but cannot easily determine what is above or below other widgets.

Use the conventional design-software layer arrangement:

**The top visible row represents the frontmost layer. The bottom visible row represents the backmost layer.**

Clearly display:

- FRONT / TOP.
- BACK / BOTTOM.

The editor's visible ordering can be reversed relative to the internal drawing array if necessary.

Do not reverse existing saved scene compositing.

Preserve every existing scene's visual appearance during migration.

### Layer panel example

FRONT — drawn on top

01 — Scrolling announcement

02 — Clock

03 — Weather

04 — Santa animation

05 — Background

BACK — drawn behind everything above

### Required improvements

- [x] Clearly identify frontmost layer.
- [x] Clearly identify backmost layer.
- [x] Display meaningful layer order numbers.
- [x] Preserve drag-and-drop ordering.
- [x] Provide visible drop indicators.
- [x] Update canvas order immediately when dragging.
- [x] Provide move-to-front control.
- [x] Provide move-to-back control.
- [x] Provide move-forward control.
- [x] Provide move-backward control.
- [x] Clearly highlight the selected layer.
- [x] Select the matching canvas widget when clicking a layer.
- [x] Highlight the corresponding layer when selecting a canvas widget.
- [x] Show full layer names.
- [x] Allow layer names to be renamed easily.
- [x] Avoid excessively truncated widget names.
- [x] Display an appropriate icon for each widget type.
- [x] Display thumbnails for image layers.
- [x] Display optional text previews for text layers.
- [x] Display visibility controls.
- [x] Display locking controls.
- [x] Display group expansion controls.
- [x] Provide duplicate and delete actions.
- [x] Provide a contextual layer menu.
- [x] Provide layer search and filtering.
- [x] Provide multi-selection.
- [x] Preserve undo and redo.

Selecting a layer must not unintentionally bring it to the front.

Locked layers should remain selectable from the layer panel.

## 51. Improve overlapping-widget selection

The user can have full-size images, borders, clocks and scoreboards overlapping each other.

Selecting the correct underlying widget should be easy.

- [x] Select overlapping widgets through the layer panel.
- [x] Provide a way to cycle through overlapping widgets.
- [x] Provide an optional selection menu showing widgets beneath the pointer.
- [x] Preserve actual layer order during selection.
- [x] Clearly outline the selected widget.
- [x] Allow temporarily hiding an upper layer.
- [x] Allow locking background layers.
- [x] Distinguish full-canvas background layers from foreground content.
- [x] Preserve transparent-layer compositing.
- [x] Avoid accidental movement of locked backgrounds.

## 52. Reorganize the widget properties inspector

The current properties() function contains a large collection of controls.

Refactor it into reusable, widget-specific inspector sections.

### Content and data source

- Widget name.
- Text or template.
- Data source.
- Media selection.
- Widget-specific content.
- Dynamic variable picker.

### Position and size

- X position.
- Y position.
- Width.
- Height.
- Anchor point.
- Aspect ratio lock.
- Position lock.
- Alignment.

### Typography

- Font family.
- Font style.
- Font sizing.
- Character spacing.
- Line spacing.
- Alignment.
- Wrapping.
- Padding.

### Individual text components

- Editable component list.
- Select component.
- Edit content.
- Override formatting.
- Position.
- Dimensions.
- Show/hide.
- Reset.

### Colors and appearance

- Foreground color.
- Background color.
- Opacity.
- Outline.
- Shadow.
- Depth.

### Image appearance

- Media thumbnail.
- Larger media preview.
- Source dimensions.
- Displayed dimensions.
- Image fit.
- Crop.
- Anchor.
- GIF playback.

### Sports information

Show only for applicable sports widgets.

- League.
- Searchable team picker.
- Game selection.
- Follow-team mode.
- Scoreboard template.
- Live game components.
- Footer information.
- Game location weather.
- Venue-local time.
- Timeout indicators.
- Scoring breakdown.
- Season information.
- Offseason behavior.
- Waiting-card customization.

### Movement and animation

- Movement preset.
- Speed.
- Duration.
- Start position.
- End position.
- Start scale.
- End scale.
- Repeat.
- Easing.

### Transitions and timing

- Entrance transition.
- Exit transition.
- Start delay.
- Display duration.
- Hold timing.

### Advanced layer effects

- Rotation.
- Flip.
- Blend mode.
- Chroma key.
- Color palette.
- Brightness.
- Contrast.
- Saturation.
- Hue.

### Widget-specific actions

- Sports scoring actions.
- Countdown triggers.
- Local FPP commands.
- Remote FPP commands.
- Existing specialized actions.

### Inspector behavior

- [x] Show only applicable controls.
- [x] Hide irrelevant settings.
- [x] Place common controls near the top.
- [x] Collapse advanced settings by default.
- [x] Use consistent labels.
- [x] Use consistent terminology.
- [x] Reduce excessive explanatory paragraphs.
- [x] Use concise tooltips.
- [x] Provide contextual help.
- [x] Provide property reset buttons.
- [x] Provide section reset buttons.
- [x] Preserve expanded and collapsed states.
- [x] Preserve scroll position.
- [x] Prevent unnecessary inspector rebuilding.
- [x] Prevent inputs from losing focus.
- [x] Synchronize displayed numeric values with internally clamped values.
- [x] Provide useful sliders alongside precise numeric inputs.
- [x] Maintain exact pixel entry.
- [x] Provide actual font previews.
- [x] Improve keyboard navigation.
- [x] Improve mobile usability.
- [x] Maintain compatibility with FPP themes.
- [x] Avoid unnecessarily heavy frontend frameworks.

## 53. Organize the available widget library

Create searchable and collapsible widget categories.

Suggested categories:

- Clocks and time.
- Calendars and dates.
- Weather.
- Text and advertisements.
- Images and video.
- Sports.
- Holidays and events.
- Birthdays.
- Shapes.
- Borders and marquee effects.
- Custom widgets.
- User templates.

- [x] Widget search.
- [x] Clear widget icons.
- [x] Consistent names.
- [x] Short descriptions.
- [x] Visual widget previews.
- [x] Recently used widgets.
- [x] Favorite widgets.
- [x] Collapsible categories.
- [x] Drag-and-drop placement where practical.

Do not place the entire widget library permanently above the active layer list.

## 54. Improve canvas editing

- [x] Eight resize handles instead of one bottom-right handle.
- [x] Rotation handle.
- [x] Resize from any side.
- [x] Resize from any corner.
- [x] Aspect ratio locking.
- [x] Resize around the center.
- [x] Optional grid snapping.
- [x] Optional widget snapping.
- [x] Alignment guides.
- [x] Centering guides.
- [x] Horizontal alignment tools.
- [x] Vertical alignment tools.
- [x] Equal spacing.
- [x] Distribution tools.
- [x] Keyboard nudging.
- [x] Multi-select widgets.
- [x] Group widgets.
- [x] Ungroup widgets.
- [x] Move groups together.
- [x] Resize groups together.
- [x] Animate groups together where practical.
- [x] Double-click text to edit.
- [x] Select individual text components.
- [x] Clearly identify selected widgets.
- [x] Clearly identify locked widgets.
- [x] Distinguish widget boundaries from image content boundaries.
- [x] Display movement paths.
- [x] Display widget dimensions.
- [x] Display position indicators.
- [x] Improve overlapping-widget selection.

Editor-only controls must not increase actual FPP rendering overhead.

## 55. Improve layer management and reusable groups

- [x] Layer visibility.
- [x] Layer locking.
- [x] Rename layers.
- [x] Duplicate layers.
- [x] Delete layers.
- [x] Drag-and-drop ordering.
- [x] Front/back controls.
- [x] Multi-select layers.
- [x] Grouped layers.
- [x] Expand and collapse groups.
- [x] Select individual text sections from the layer tree.
- [x] Copy and paste widgets.
- [x] Copy and paste between scenes.
- [x] Improve undo.
- [x] Improve redo.
- [x] Preserve blending.
- [x] Distinguish hidden, disabled and locked layers.

Hidden widgets should not consume unnecessary rendering resources.

## 56. Improve canvas zoom and preview navigation

- [x] Zoom in.
- [x] Zoom out.
- [x] Fit to screen.
- [x] True 1:1 pixel preview.
- [x] Integer pixel zoom.
- [x] Pan around larger canvases.
- [x] Full-screen preview.
- [x] Distraction-free preview.
- [x] Toggle widget boundaries.
- [x] Toggle pixel grid.
- [x] Toggle alignment guides.
- [x] Preserve zoom during editing.
- [x] Preserve zoom between scenes where appropriate.

Visual zoom must never change saved coordinates or output resolution.

---

# PART J — VISUAL MEDIA LIBRARY AND FPP STORAGE

## 57. Replace filename-only media selection

The user currently has difficulty identifying uploaded files and sometimes must rename images simply to determine their contents.

Replace filename-only selectors with a proper visual media browser.

- [x] Thumbnail for every image.
- [x] GIF thumbnails.
- [x] Animated GIF previews on hover or selection.
- [x] Video thumbnails.
- [x] On-demand video previews.
- [x] Larger preview when selecting media.
- [x] Full-size image preview.
- [x] Checkerboard transparency backgrounds.
- [x] Original filename.
- [x] Image dimensions.
- [x] File size.
- [x] File type.
- [x] GIF frame count.
- [x] GIF animation duration.
- [x] Video resolution.
- [x] Video duration.
- [x] Upload date.
- [x] Display scenes referencing the asset.
- [x] Display widgets referencing the asset.
- [x] Grid view.
- [x] List view.
- [x] Adjustable thumbnail sizes.
- [x] Media search.
- [x] Sort by filename.
- [x] Sort by size.
- [x] Sort by date.
- [x] Sort by type.
- [x] Filter images.
- [x] Filter GIFs.
- [x] Filter videos.
- [x] Folders and categories.
- [x] Optional favorites.
- [x] Recently used media.

When clicking a file, users should immediately see its contents before assigning it.

Use the same visual media browser for:

- Image widgets.
- GIF widgets.
- Video widgets.
- Scene backgrounds.
- Celebration animations.
- Custom templates.
- Reusable widgets.
- Other media references.

## 58. Improve media management

- [x] Rename media without breaking references.
- [x] Replace media while preserving widget settings.
- [x] Preserve media IDs where appropriate.
- [x] Organize media into folders.
- [x] Move media between categories.
- [x] Select multiple files.
- [x] Bulk upload.
- [x] Bulk deletion.
- [x] Drag-and-drop uploading.
- [x] Individual upload progress.
- [x] Overall upload progress.
- [x] Clear upload errors.
- [x] Clear decoding errors.
- [x] Identify missing assets.
- [x] Detect duplicate media where practical.
- [x] Warn before deleting referenced media.
- [x] Display references before deletion.
- [x] Allow replacement of referenced media.
- [x] Preserve widget settings when media is renamed.
- [x] Avoid storing duplicate copies unnecessarily.

## 59. Remove arbitrary media storage limits

Users should be able to upload as much media as actual FPP storage can reasonably accommodate.

Review every hardcoded restriction involving:

- Image count.
- GIF count.
- Video count.
- Individual file size.
- Combined media size.
- Scene count.
- Stored widget count.
- Template count.

The reviewed plugin information documents fixed video storage restrictions, including a 64 MiB individual clip limit and a twelve-file/256 MiB total limit.

Replace arbitrary fixed storage restrictions with capacity-aware management where practical.

- [x] Remove arbitrary maximum image counts.
- [x] Remove arbitrary maximum GIF counts.
- [x] Remove arbitrary maximum video counts.
- [x] Remove arbitrary total media quotas.
- [x] Replace unnecessary individual file limits.
- [x] Remove unnecessary media-related scene limits.
- [x] Allow large media libraries.
- [x] Allow large numbers of saved scenes.
- [x] Allow large numbers of templates.
- [x] Reuse media across scenes without duplicating files.
- [x] Investigate unnecessary widget-count restrictions.
- [x] Replace unnecessary restrictions with scalable resource management.
- [x] Clearly explain remaining technical limits.

Distinguish persistent storage from active rendering limits.

Someone with a large storage device should be able to maintain hundreds or thousands of stored assets without their controller having to decode or render those files simultaneously.

Do not remove necessary security, decoding, memory or active rendering safeguards.

## 60. Display actual FPP storage information

Investigate existing FPP storage APIs before implementing a separate reporting system.

If no suitable API exists, use safe filesystem capacity reporting for the actual mounted volume containing the plugin's media directory.

Display:

- [x] Total storage capacity.
- [x] Used storage.
- [x] Available storage.
- [x] Percentage used.
- [x] Turtle Clock total storage usage.
- [x] Image storage usage.
- [x] GIF storage usage.
- [x] Video storage usage.
- [x] Font storage usage where applicable.
- [x] Thumbnail storage usage.
- [x] Cache storage usage.
- [x] Number of stored images.
- [x] Number of stored GIFs.
- [x] Number of stored videos.
- [x] Total media file count.
- [x] Storage location.
- [x] Mounted device or volume.
- [x] Low-storage warnings.

Add a visual storage usage bar.

Refresh storage information after uploads, deletions, replacements, imports and cache clearing.

Support:

- SD cards.
- eMMC.
- Supported external USB storage.
- Other supported mounted volumes.

Do not assume operating-system storage and media storage are always on the same filesystem.

## 61. Storage-aware upload management

- [x] Check available space before accepting uploads.
- [x] Account for temporary files.
- [x] Account for processing requirements.
- [x] Maintain a configurable minimum free-space reserve for FPP.
- [x] Warn when storage is low.
- [x] Reject uploads gracefully when insufficient space remains.
- [x] Prevent uploads from completely filling FPP storage.
- [x] Clean up incomplete uploads.
- [x] Clean up failed uploads.
- [x] Support streaming uploads.
- [x] Investigate chunked or resumable uploads.
- [x] Avoid loading large files entirely into RAM.
- [x] Review PHP upload limits.
- [x] Review web-server upload limits.
- [x] Review socket request limits.
- [x] Review backend request limits.
- [x] Clearly explain failed uploads.
- [x] Preserve existing media during failed uploads.
- [x] Prevent corrupted partial files from entering the library.
- [x] Investigate supported external storage locations.
- [x] Preserve secure upload validation.

Do not automatically delete user media to make space.

Do not change unrelated FPP storage configuration without permission.

## 62. Maintain performance with large media libraries

- [x] Generate lightweight thumbnails.
- [x] Cache thumbnails.
- [x] Load thumbnails only when visible.
- [x] Paginate or virtualize large media lists.
- [x] Do not decode every GIF simultaneously.
- [x] Animate GIF previews only when hovered or selected.
- [x] Decode video previews only when requested.
- [x] Load full-resolution media only when required.
- [x] Preserve on-demand rendering.
- [x] Preserve bounded image caches.
- [x] Preserve bounded GIF decoding memory.
- [x] Preserve show-priority behavior.
- [x] Avoid excessive storage polling.
- [x] Separate persistent storage from runtime memory.
- [x] Test hundreds of assets.
- [x] Test thousands of assets.
- [x] Test low-storage conditions.
- [x] Test interrupted uploads.
- [x] Test media reuse across many scenes.
- [ ] Verify low-powered controller compatibility.

The number of stored files should not determine CPU usage of the currently active scene.

---

# PART K — TEMPLATES, SCENES AND ANIMATION

## 63. Make all built-in templates fully editable

Templates should be starting points rather than locked designs.

- [x] Audit every starter layout.
- [x] Audit every clock template.
- [x] Audit every holiday template.
- [x] Audit every sports template.
- [x] Make every displayed text component editable.
- [x] Allow individual component positioning.
- [x] Allow independent dimensions.
- [x] Allow independent fonts.
- [x] Allow independent font sizes.
- [x] Allow independent colors.
- [x] Allow individual components to be hidden.
- [x] Allow adding components.
- [x] Allow removing components.
- [x] Allow individual animations.
- [x] Provide visual template previews.
- [x] Organize templates into categories.
- [x] Apply templates to new scenes.
- [x] Merge templates into existing scenes.
- [x] Replace scenes only with appropriate confirmation.
- [x] Preserve customization when changing related styles where feasible.
- [x] Avoid silently overwriting edits.

## 64. Add reusable custom widgets and templates

- [x] Save customized widgets.
- [x] Save groups as reusable compositions.
- [x] Save complete scenes as templates.
- [x] Rename templates.
- [x] Duplicate templates.
- [x] Delete templates.
- [x] Export templates.
- [x] Import templates.
- [x] Preserve media references.
- [x] Preserve text styles.
- [x] Preserve movement.
- [x] Preserve timing.
- [x] Preserve colors.
- [x] Preserve effects.
- [x] Support different resolutions.
- [x] Generate template thumbnails.
- [x] Organize templates into categories.

## 65. Improve scene management

- [x] Improve scene naming.
- [x] Improve scene organization.
- [x] Add scene thumbnails.
- [x] Duplicate scenes.
- [x] Copy widgets between scenes.
- [x] Identify the currently playing scene.
- [x] Identify the currently edited scene.
- [x] Distinguish editing from live playback.
- [x] Improve scene reordering.
- [x] Preserve day/night scheduling.
- [x] Preserve birthday-only scenes.
- [x] Preserve automatic sports scenes.
- [x] Preserve permanent followed-team scenes.
- [x] Add optional fallback scenes.
- [x] Skip scenes when required data is unavailable if configured.
- [x] Warn about missing assets.
- [x] Warn about unavailable fonts.
- [x] Preview scenes without activating physical panels.
- [x] Support large numbers of saved scenes.
- [x] Avoid unnecessary background rendering.

## 66. Add a visual animation timeline

Implement after critical rendering, movement, sports and interface improvements are stable.

Build on existing scene duration, preview-time slider, widget start delay, display duration and transitions.

Initial functionality:

- [x] Visual timeline.
- [x] Separate row for each widget.
- [x] Separate row for each group.
- [x] Play.
- [x] Pause.
- [x] Replay.
- [x] Scrub through time.
- [x] Display playhead.
- [x] Display scene duration.
- [x] Display widget start time.
- [x] Display widget end time.
- [x] Display entrance duration.
- [x] Display exit duration.
- [x] Drag timing blocks.
- [x] Resize timing blocks.
- [x] Select widgets from timeline.
- [x] Preview simultaneous animations.
- [x] Maintain native-renderer synchronization.

Future enhancements:

- [x] Position keyframes.
- [x] Scale keyframes.
- [x] Rotation keyframes.
- [x] Opacity keyframes.
- [x] Color keyframes.
- [x] Easing.
- [x] Reusable animation presets.
- [x] Custom movement paths.

Compile timeline settings into efficient runtime data.

Do not introduce unnecessary FPP playback overhead.

---

# PART L — LAYOUT SCALING AND PREVIEW ACCURACY

## 67. Fix layout and resolution scaling

Review scaleWidgets() and scaleLayout() in assets/editor.js.

The existing scaling function directly rescales and rounds positions, dimensions and main font sizes.

Several nested properties are not scaled.

Previous isolated testing reported that scaling a layout down and back up changes its original coordinates.

- [x] Separate design resolution from output resolution.
- [x] Separate visual zoom from output resolution.
- [x] Preserve original design coordinates.
- [x] Prevent cumulative rounding errors.
- [x] Restore exact coordinates when returning to original resolution.
- [x] Scale nested text sections.
- [x] Scale scoreboard text sections.
- [x] Scale celebration fonts.
- [x] Scale text padding appropriately.
- [x] Scale outlines appropriately.
- [x] Scale shadows appropriately.
- [x] Scale text depth appropriately.
- [x] Scale marquee bulbs appropriately.
- [x] Scale marquee spacing appropriately.
- [x] Scale scrolling gaps appropriately.
- [x] Scale movement positions.
- [x] Scale movement distances.
- [x] Scale sports information components.
- [x] Preserve aspect ratios where requested.
- [x] Prevent unintended stretching when changing orientation.

Provide explicit scaling modes:

- Proportional scaling.
- Fixed-pixel positioning.
- Stretch to new resolution.
- Fit while maintaining aspect ratio.

Clearly define native-pixel properties versus scalable properties.

## 68. Improve browser and native-renderer consistency

The plugin uses Python/Pillow for native output and JavaScript Canvas for browser previews.

These implementations may produce different font metrics and pixel output.

- [x] Centralize shared layout rules.
- [x] Standardize font measurement.
- [x] Standardize character positioning.
- [x] Standardize baselines.
- [x] Standardize rounding.
- [x] Standardize clipping.
- [x] Standardize image scaling.
- [x] Standardize image positioning.
- [x] Standardize animation timing.
- [x] Standardize effects.
- [x] Reuse shared glyph data.
- [x] Use consistent font files.
- [x] Correct asynchronous font loading.
- [x] Load emoji from all editable fields.
- [x] Improve cache invalidation.
- [x] Prevent stale preview responses.
- [x] Ensure identical scoreboard game-state selection.
- [x] Ensure identical scoreboard footer information.
- [x] Ensure identical offseason behavior.

## 69. Add accurate native preview mode

Build upon the existing clock/service.py preview action.

- [x] Preserve lightweight local browser preview.
- [x] Add optional accurate native preview.
- [x] Investigate cached native text masks.
- [x] Investigate cached native widget rasters.
- [x] Debounce native requests.
- [x] Discard outdated requests.
- [x] Avoid continuous full-frame requests.
- [x] Respect preview visibility.
- [x] Respect show playback restrictions.
- [x] Match the editor's exact timestamp.
- [x] Match animation time.
- [x] Match sample weather.
- [x] Match sample sports data.
- [x] Indicate approximate versus native preview.
- [x] Preserve responsive editing.
- [x] Display native matrix pixels.
- [x] Keep preview zoom independent.

The native renderer remains authoritative for actual output.

## 70. Add better simulation and preview testing

- [x] Simulated weather.
- [x] Simulated temperatures.
- [x] Simulated weather conditions.
- [x] Simulated date and time.
- [x] Simulated holidays.
- [x] Simulated birthdays.
- [x] Simulated sports games.
- [x] Simulated upcoming games.
- [x] Simulated live games.
- [x] Simulated game clocks.
- [x] Simulated quarter changes.
- [x] Simulated inning changes.
- [x] Simulated timeout changes.
- [x] Simulated score changes.
- [x] Simulated scoring celebrations.
- [x] Simulated winning celebrations.
- [x] Simulated halftime.
- [x] Simulated final scores.
- [x] Simulated offseason.
- [x] Simulated season opener.
- [x] Simulated missing-data conditions.
- [x] Simulated countdown completion.
- [x] Freeze time for comparisons.
- [x] Use identical simulation data in Python and JavaScript.

Simulation controls must never accidentally trigger real FPP sequences, playlists or remote commands.

---

# PART M — IMPORT, EXPORT AND RELIABILITY

## 71. Improve import, export and project portability

- [x] Provide import summary.
- [x] Display scene count.
- [x] Display widget count.
- [x] Display media count.
- [x] List missing assets.
- [x] List missing fonts.
- [x] List substituted fonts.
- [x] List unsupported settings.
- [x] List incompatible settings.
- [x] Allow font replacement before completing import.
- [x] Validate media references.
- [x] Preserve formatting.
- [x] Preserve text overrides.
- [x] Preserve dynamic templates.
- [x] Preserve animation settings.
- [x] Preserve image movement.
- [x] Preserve scheduling.
- [x] Preserve followed-team settings.
- [x] Preserve custom scoreboard templates.
- [x] Preserve season-display preferences.
- [x] Preserve favorite teams.
- [x] Investigate top-level versus selected-scene widget conflicts.
- [x] Prevent stale widgets from overwriting edits.
- [x] Support merge imports.
- [x] Support replacement imports with confirmation.
- [x] Provide complete project backups.
- [x] Include supported local media.
- [x] Include portable fonts where permitted.
- [x] Provide clear migration behavior.

Large exports should avoid loading the entire media library into memory.

Investigate efficient archive-based backups instead of exclusively using large base64-encoded JSON files.

Preserve existing JSON import compatibility.

## 72. Improve configuration architecture

The supplied configuration contains many properties that do not apply to certain widget types.

Investigate a cleaner widget-specific schema.

- [x] Preserve saved configurations.
- [x] Preserve widget IDs.
- [x] Define common properties consistently.
- [x] Define widget-specific properties.
- [x] Centralize defaults.
- [x] Centralize validation.
- [x] Reduce duplicated defaults.
- [x] Ensure frontend and backend accept the same ranges.
- [x] Provide safe schema migrations.
- [x] Preserve forward-compatible settings appropriately.
- [x] Avoid unnecessary duplicate data.
- [x] Prevent controls from silently changing unrelated properties.
- [x] Preserve existing layer order.
- [x] Preserve existing scoreboard layouts.
- [x] Preserve explicitly selected legacy behavior.

Do not unnecessarily break backward compatibility.

## 73. Improve missing-data handling

- [x] Configurable weather-unavailable messages.
- [x] Configurable sports-unavailable messages.
- [x] Configurable missing-image behavior.
- [x] Configurable missing-font behavior.
- [x] Configurable video error messages.
- [x] Configurable unavailable-statistic behavior.
- [x] Optional fallback text.
- [x] Optional fallback image.
- [x] Optional fallback scene.
- [x] Optional hide-widget behavior.
- [x] Distinguish stale data from unavailable data.
- [x] Preserve last valid data when configured.
- [x] Avoid repeatedly interrupting scene playback.
- [x] Preserve team identity during temporary sports outages.
- [x] Do not confuse unavailable schedules with offseason status.

---

# PART N — PERFORMANCE AND FPP COMPATIBILITY

## 74. Preserve and improve controller performance

Preserve existing adaptive frame pacing, shared-buffer output, caching, scene preparation, on-demand decoding and show-priority behavior.

- [x] Preserve FPP shared-memory pixel overlay protocol.
- [x] Preserve atomic whole-frame publication.
- [x] Preserve acknowledgement handling.
- [x] Preserve HTTP output fallback.
- [x] Preserve remote FPP functionality.
- [x] Preserve adaptive 2/5/10/20 FPS targets.
- [x] Preserve CPU limits.
- [x] Preserve memory limits.
- [x] Preserve show-priority behavior.
- [x] Preserve pause during shows.
- [x] Preserve return delay.
- [x] Preserve background sleep.
- [x] Preserve active-scene-only rendering.
- [x] Preserve next-scene preparation.
- [x] Preserve static layer caching.
- [x] Cache reusable text rasters.
- [x] Cache reusable image rasters.
- [x] Bound decoded GIF caches.
- [x] Avoid repeatedly resizing unchanged artwork.
- [x] Avoid recalculating unchanged font metrics.
- [x] Avoid processing invisible widgets.
- [x] Avoid unnecessary preview rendering.
- [x] Avoid unnecessary video decoding.
- [x] Recognize moving images in the animation scheduler.
- [x] Prevent moving static images from being cached as stationary.
- [x] Recognize nested animations.
- [x] Maintain layer ordering.
- [x] Maintain alpha compositing.
- [x] Keep animation timing independent of FPS.
- [x] Prevent excessive allocations from malformed fonts.
- [x] Keep runtime caches bounded.
- [x] Preserve performance diagnostics.
- [x] Avoid heavy dependencies.
- [x] Avoid excessive sports requests.
- [x] Avoid downloading every college logo.
- [x] Avoid rendering every saved scene.
- [x] Avoid decoding every stored media file.

Persistent media storage is separate from runtime memory.

Removing arbitrary storage quotas must not remove runtime protections.

Actual output FPS, rendering attempts, GIF playback FPS and physical LED hardware refresh are different measurements.

Do not confuse them.

## 75. Preserve existing FPP and live-data functionality

Do not remove or weaken:

- FPP model discovery.
- Local panel output.
- Remote panel output.
- Clock enable/disable.
- Scene cycling.
- Day/night scheduling.
- Sunrise and sunset logic.
- Sequence triggers.
- Playlist triggers.
- Countdown actions.
- Remote sports actions.
- Sports polling.
- Scoreboard streaming delay.
- Scoring celebrations.
- Duplicate-event protection.
- Automatic sports scene creation.
- Automatic sports scene expiration.
- Permanent followed-team scenes.
- Birthday calendar.
- Weather polling.
- Video support.
- RTSP support.
- YouTube resolution support.
- Image support.
- GIF support.
- Layer blending.
- Chroma key.
- Existing text effects.
- Existing transitions.
- Import/export.
- Configuration preservation during updates.

Maintain compatibility with supported FPP versions, including 10.5 and 10.6.

Do not modify unrelated FPP core files, channel configurations, output settings or playlists.

---

# PART O — OPEN-SOURCE TECHNICAL REFERENCES

## 76. Primary reference — xLights

Repository:

https://github.com/xLightsSequencer/xLights

Text rendering:

https://github.com/xLightsSequencer/xLights/blob/master/src-core/effects/TextEffect.cpp

https://github.com/xLightsSequencer/xLights/blob/master/src-core/render/FreeTypeTextDrawingContext.cpp

https://github.com/xLightsSequencer/xLights/blob/master/src-core/graphics/xlFontInfo.cpp

https://github.com/xLightsSequencer/xLights/blob/master/src-ui-wx/effectpanels/TextPanel.cpp

Bitmap fonts:

https://github.com/xLightsSequencer/xLights/tree/master/resources/images/Fonts

Picture movement:

https://github.com/xLightsSequencer/xLights/blob/master/src-core/effects/PicturesEffect.cpp

https://github.com/xLightsSequencer/xLights/blob/master/src-ui-wx/effectpanels/PicturesPanel.cpp

Investigate:

- Stable text measurement.
- Baselines.
- Glyph advances.
- Bitmap fonts.
- Multiline text.
- Text positioning.
- Independent movement.
- Native image dimensions.
- Image scaling.
- Start/end positions.
- Direction presets.
- Vector movement.
- Tiling.
- Peekaboo.
- Wiggle.
- Flag wave.
- Transparent-black handling.
- Efficient pixel-buffer compositing.

Adapt useful techniques to the existing plugin.

Do not unnecessarily import the entire xLights rendering engine.

## 77. Additional reference projects

### Konva

https://github.com/konvajs/konva

https://github.com/konvajs/konva/blob/master/src/shapes/Text.ts

Investigate text layout, wrapping, padding, spacing, selection, resize handles, rotation controls, groups and professional canvas editing.

### RGB LED Matrix

https://github.com/hzeller/rpi-rgb-led-matrix

https://github.com/hzeller/rpi-rgb-led-matrix/tree/master/fonts

https://github.com/hzeller/rpi-rgb-led-matrix/blob/master/lib/bdf-font.cc

Investigate low-resolution fonts, glyph positioning, bitmap measurements and native rendering.

Do not replace FPP hardware output with this project's driver.

### Pillow

https://github.com/python-pillow/Pillow

https://github.com/python-pillow/Pillow/blob/main/src/PIL/ImageFont.py

Use existing Pillow and FreeType capabilities where appropriate.

### ScreenTinker

https://github.com/screentinker/screentinker

Investigate signage layouts, visual media libraries, widget organization, template systems and advertising features.

### Xibo

https://github.com/xibosignage/xibo-cms

https://github.com/xiboplayer/xiboplayer

Investigate signage layout management, proportional scaling, media organization, reusable compositions and visual media selection.

### Fuzzy search

https://github.com/krisk/Fuse

Investigate lightweight typo-tolerant searching for sports teams, fonts, widgets and media.

Use an existing dependency or simple internal implementation if preferable.

### FPP

https://github.com/FalconChristmas/fpp

Investigate existing storage reporting, media directories, API compatibility and supported storage locations.

### Sports and weather data

Review the existing ESPN integrations before adding alternative providers.

Use existing Open-Meteo functionality where appropriate for stadium-location weather.

Inspect actual supported data fields.

Do not introduce paid APIs or mandatory API keys without a clear reason and user agreement.

## 78. Licensing requirements

Before incorporating external source code, fonts or assets:

- [x] Verify repository licenses.
- [x] Verify individual file licenses.
- [x] Verify font and asset licenses.
- [x] Verify compatibility with the plugin license.
- [x] Preserve required attribution.
- [x] Document incorporated code.
- [x] Document incorporated assets.
- [x] Avoid incompatible code.
- [x] Prefer adapting techniques when direct copying introduces licensing or architectural problems.
- [x] Respect external data provider usage requirements.

---

# PART P — TESTING AND VERIFICATION

## 79. Use the existing FPP development emulator

Relevant files:

- tests/server.py
- tests/editor.cjs
- tests/gif.cjs
- tests/transitions.cjs
- tests/workspace.cjs
- tests/sports.cjs
- tests/designer2.cjs
- tests/scoreboard_visuals.cjs
- tests/run.cjs
- .github/workflows/checks.yml

Use the existing test infrastructure.

Exercise the actual browser interface and real PHP/socket bridge.

Existing commands include:

- python -m unittest discover -s tests -v
- python tests/server.py --php
- npm test

Follow documented CI dependency setup.

Complete browser integration tests that could not be completed during the earlier review.

## 80. Test the supplied real-world project

Use the exported nine-scene layout as a private local regression fixture when available.

Test all nine scenes at multiple animation times.

Test:

- Original clock.
- Original radio ticker.
- Original weather display.
- Original sports scoreboards.
- Original countdowns.
- Original marquee.
- Original backgrounds.
- Santa GIF.
- Existing fonts.
- Existing effects.
- Existing transitions.
- Existing layer ordering.

Ensure new migrations do not unexpectedly alter existing scenes.

## 81. Test multiple matrix resolutions

Test at least:

- 32×32.
- 64×32.
- 64×64.
- 128×64.
- 192×96.
- 256×128.
- 512×256.

Also test:

- Portrait layouts.
- Wide advertising displays.
- Unusual aspect ratios.
- One-pixel dividers.
- Very small text widgets.
- Full-canvas widgets.
- Overlapping widgets.
- Resolution changes in both directions.
- Existing maximum canvas dimensions.
- Existing runtime limits.

## 82. Font and text regression testing

- [x] Uppercase characters.
- [x] Lowercase characters.
- [x] Numbers.
- [x] Punctuation.
- [x] Narrow characters.
- [x] Wide characters.
- [x] Descenders.
- [x] Italic overhangs.
- [x] Mixed-case strings.
- [x] Spaces.
- [x] Long tickers.
- [x] Unicode.
- [x] Emoji.
- [x] Joined emoji sequences.
- [x] Multiline text.
- [x] Word wrapping.
- [x] Every sizing mode.
- [x] Every rendering mode.
- [x] Every alignment mode.
- [x] Dynamic clock changes.
- [x] Dynamic temperature changes.
- [x] Dynamic score changes.
- [x] Missing glyphs.
- [x] Missing fonts.
- [x] Invalid font measurements.
- [x] Font substitutions.
- [x] GFSPolyglot.otf regression.

Verify natural glyph proportions rather than requiring every string to have identical visible ink height.

Preserve intended legacy behavior through explicit legacy-mode tests.

## 83. Image and animation regression testing

- [x] Static images.
- [x] Transparent PNGs.
- [x] Animated GIFs.
- [x] Native dimensions.
- [x] Contain.
- [x] Cover.
- [x] Stretch.
- [x] Independent movement.
- [x] Independent GIF speed.
- [x] Off-screen movement.
- [x] Repeating movement.
- [x] One-time movement.
- [x] Ping-pong movement.
- [x] Diagonal movement.
- [x] Tile movement.
- [x] Scaling during movement.
- [x] Rotation during movement.
- [x] Transparency.
- [x] Clipping.
- [x] Layer ordering.
- [x] Scene transitions.
- [x] Paused playback.
- [x] Return from show playback.

## 84. Sports scoreboard regression testing

Test all supported leagues.

Use representative recorded or simulated provider responses.

- [x] Upcoming game.
- [x] Live game.
- [x] Halftime.
- [x] Intermission.
- [x] Overtime.
- [x] Extra innings.
- [x] Final game.
- [x] Postponed game.
- [x] Delayed game.
- [x] Suspended game.
- [x] Canceled game.
- [x] Quarter scoring.
- [x] Period scoring.
- [x] Inning scoring.
- [x] Remaining timeouts.
- [x] Zero remaining timeouts.
- [x] Missing timeout data.
- [x] Possession changes.
- [x] Down and distance.
- [x] Yard line.
- [x] Basketball-specific statistics.
- [x] Hockey-specific statistics.
- [x] Baseball-specific statistics.
- [x] Game location.
- [x] Venue temperature.
- [x] Venue weather.
- [x] Indoor venue handling.
- [x] Venue-local time.
- [x] Daylight saving time.
- [x] Different venue and user timezones.
- [x] Optional footer information.
- [x] Rotating footer information.
- [x] Readability on 128×64 matrices.
- [x] Detailed layouts on larger matrices.
- [x] Individual text customization.
- [x] Streaming delay.
- [x] No score spoilers through new statistics.
- [x] No false scoring events from metadata updates.

Verify that the default live footer no longer unnecessarily prioritizes scheduled starting time.

## 85. Year-round team display testing

Use Georgia Tech Yellow Jackets as one regression example.

Also test professional teams.

- [x] Team selected without a current game.
- [x] Team identity available without loading a league manually.
- [x] Team logo retained during offseason.
- [x] Team colors retained.
- [x] Team profile retained after restarting FPP.
- [x] Empty schedule.
- [x] Schedule not announced.
- [x] Verified offseason.
- [x] Verified season completion.
- [x] Previous season record.
- [x] Season opener announced.
- [x] Newly scheduled game discovered automatically.
- [x] Schedule date changed.
- [x] Game postponed.
- [x] Game canceled.
- [x] Upcoming-to-live transition.
- [x] Live-to-final transition.
- [x] Final-to-next-game transition.
- [x] Final-to-offseason transition.
- [x] Year rollover.
- [x] Season rollover.
- [x] Provider outage.
- [x] Cached team display.
- [x] Missing team logo.
- [x] Permanent team scene retained.
- [x] No manual intervention required when schedules become available.

The default permanent Georgia Tech scene must not simply display NCAAF and NO CURRENT GAME when a useful team profile is available.

## 86. Team picker and search testing

- [x] Automatic league catalog loading.
- [x] Automatic logo loading.
- [x] Cached catalogs.
- [x] Failed refresh.
- [x] Retry behavior.
- [x] Rapid league switching.
- [x] No outdated request overwrites.
- [x] Exact team names.
- [x] Partial team names.
- [x] Mascot names.
- [x] Abbreviations.
- [x] Alternate spellings.
- [x] Typographical errors.
- [x] City names.
- [x] School names.
- [x] State names.
- [x] Multiple search terms.
- [x] Nearby team prioritization.
- [x] Favorite teams.
- [x] Recently used teams.
- [x] Large college team catalogs.
- [x] Responsive search results.
- [x] Keyboard navigation.
- [x] Single selection.
- [x] Multiple selection.
- [x] Saved selections.
- [x] No unnecessary requests during inspector rebuilding.

## 87. Widget and template regression testing

Verify every exposed setting through:

1. Editor control.
2. Browser preview.
3. Saved configuration.
4. Backend validation.
5. Native renderer.
6. Simulated FPP output.
7. Export.
8. Import.
9. Restart.

Verify:

- Custom text renders.
- Hidden text is hidden.
- Fonts are respected.
- Font sizes are respected.
- Colors are respected.
- Positions are respected.
- Animations are respected.
- Dynamic variables remain functional.
- Settings survive duplication.
- Settings survive scene changes.
- Settings survive export/import.
- Settings survive restart.

## 88. Browser and interface testing

- [x] Separate widget and layer panels.
- [x] Layer panel accessible without scrolling through widgets.
- [x] Front/back ordering labels.
- [x] Drag-and-drop ordering.
- [x] Visible drop indicators.
- [x] Correct native compositing after reordering.
- [x] Existing scene layer order preserved.
- [x] Overlapping-widget selection.
- [x] Locked-widget selection.
- [x] Widget selection.
- [x] Individual text selection.
- [x] Text editing.
- [x] Numeric validation.
- [x] Inspector focus preservation.
- [x] Inspector scroll preservation.
- [x] Category persistence.
- [x] Font loading.
- [x] Image loading.
- [x] Media selection.
- [x] Media replacement.
- [x] Resizing.
- [x] Dragging.
- [x] Rotation.
- [x] Group editing.
- [x] Undo.
- [x] Redo.
- [x] Keyboard shortcuts.
- [x] Mobile layouts.
- [x] Canvas zoom.
- [x] Preview pause.
- [x] Native preview.
- [x] Browser/native comparison.
- [x] Template application.
- [x] Configuration save and reload.

## 89. Media library and storage testing

- [x] Image thumbnails.
- [x] GIF previews.
- [x] Video previews.
- [x] Larger media previews.
- [x] Transparency previews.
- [x] Filename search.
- [x] Sorting.
- [x] Filtering.
- [x] Folders.
- [x] Categories.
- [x] Renaming.
- [x] Replacement.
- [x] Multi-file uploads.
- [x] Drag-and-drop uploads.
- [x] Upload progress.
- [x] Hundreds of files.
- [x] Thousands of files.
- [x] Large individual files.
- [x] Storage capacity reporting.
- [x] Storage usage reporting.
- [x] Available-space reporting.
- [x] External storage reporting.
- [x] Low-storage warnings.
- [x] Insufficient-space handling.
- [x] Interrupted uploads.
- [x] Failed uploads.
- [x] Temporary-file cleanup.
- [x] Duplicate media handling.
- [x] Referenced-file deletion warnings.
- [x] Storage refresh after deletion.
- [x] Storage refresh after upload.
- [x] Media reuse.
- [x] Large project import/export.
- [x] Bounded RAM during uploads.
- [x] No unnecessary decoding of stored assets.
- [x] No increased scene-rendering load from unused stored files.

## 90. Performance and long-duration testing

Measure before and after changes:

- CPU usage.
- Memory usage.
- Render time.
- Frame processing time.
- Output FPS.
- Frame drops.
- Frame pacing.
- Font loading.
- Image decoding.
- GIF decoding.
- Scene preparation.
- Scene transitions.
- Cache usage.
- Browser responsiveness.
- Video decoding.
- Upload memory.
- Thumbnail generation.
- Storage polling.
- Sports polling.
- Team search responsiveness.
- Logo downloading.
- Weather requests.
- Show playback responsiveness.

Test under existing CPU and memory restrictions.

Run long-duration tests for:

- Memory leaks.
- Unbounded caches.
- Animation drift.
- Scene playback errors.
- Stale sports data.
- Weather failures.
- Media failures.
- Storage shortages.
- Season transitions.
- Team schedule changes.
- Controller restarts.
- FPP show interruptions.

Test actual PocketBeagle and Raspberry Pi hardware where available.

Do not claim hardware performance improvements based exclusively on emulator measurements.

---

# PART Q — IMPLEMENTATION ORDER

## 91. Development phases

This is a substantial development roadmap.

Implement it in manageable, independently testable stages instead of one uncontrolled rewrite.

### Phase 1 — Critical text rendering fixes

- [x] Reproduce font defects.
- [x] Fix content-dependent sizing.
- [x] Fix natural font proportions.
- [x] Fix baselines.
- [x] Fix clipping.
- [x] Fix invalid installed fonts.
- [x] Fix outlines and shadows.
- [x] Fix ticker inconsistencies.
- [x] Centralize measurement and rendering.
- [x] Run regression tests.

### Phase 2 — Fully editable text and templates

- [x] Unify individual text styles.
- [x] Fix ignored overrides.
- [x] Expose hardcoded displayed text.
- [x] Implement consistent templates.
- [x] Add universal formatting.
- [x] Add individual component editing.
- [x] Add multiline editing.
- [x] Verify existing widgets and templates.

### Phase 3 — xLights-style image and text movement

- [x] Separate image dimensions from widget dimensions.
- [x] Implement independent GIF playback.
- [x] Implement independent movement.
- [x] Implement picture movement presets.
- [x] Implement off-screen movement.
- [x] Improve text movement.
- [x] Test the Santa GIF.
- [x] Verify animation scheduling and caching.

### Phase 4 — Designer and sidebar cleanup

- [x] Separate widget library from active layers.
- [x] Make Layers the easily accessible editing panel.
- [x] Establish clear front/back ordering.
- [x] Preserve drag-and-drop ordering.
- [x] Improve overlapping-widget selection.
- [x] Reorganize the inspector.
- [x] Organize widget categories.
- [x] Improve font previews.
- [x] Improve canvas editing.
- [x] Improve resizing.
- [x] Improve alignment.
- [x] Improve zoom.
- [x] Improve mobile usability.

### Phase 5 — Sports scoreboard overhaul

- [x] Expand normalized game data.
- [x] Add stadium-style layouts.
- [x] Add sport-specific statistics.
- [x] Add timeout indicators.
- [x] Add possession indicators.
- [x] Add scoring breakdowns.
- [x] Add state-aware default layouts.
- [x] Improve live footer information.
- [x] Add stadium weather.
- [x] Add stadium temperature.
- [x] Add venue-local time.
- [x] Add fully editable sports components.
- [x] Preserve streaming delay.
- [x] Preserve scoring actions.

### Phase 6 — Permanent team displays and team picker

- [x] Remove manual team-loading requirements.
- [x] Add automatic catalog loading.
- [x] Add automatic logo loading.
- [x] Add intelligent searchable team picker.
- [x] Add typo-tolerant fuzzy search.
- [x] Add nearby-team prioritization.
- [x] Add favorites and recent teams.
- [x] Add year-round team information cards.
- [x] Add offseason templates.
- [x] Add season information.
- [x] Add schedule discovery.
- [x] Automatically detect newly scheduled season openers.
- [x] Verify permanent team scenes survive season transitions.

### Phase 7 — Media library and storage

- [x] Replace filename-only selectors.
- [x] Add thumbnails.
- [x] Add GIF and video previews.
- [x] Add larger previews.
- [x] Add search and sorting.
- [x] Add folders and categories.
- [x] Improve media management.
- [x] Remove arbitrary storage quotas.
- [x] Integrate actual FPP storage information.
- [x] Implement storage-aware uploads.
- [x] Test large media libraries.
- [x] Preserve runtime safeguards.

### Phase 8 — Scaling, preview and portability

- [x] Fix resolution scaling.
- [x] Fix nested property scaling.
- [x] Prevent cumulative rounding errors.
- [x] Improve native preview.
- [x] Add missing-font warnings.
- [x] Improve import/export.
- [x] Improve backups.
- [x] Add simulation controls.

### Phase 9 — Advanced designer functionality

After critical functionality is stable:

- [x] Widget groups.
- [x] Reusable custom widgets.
- [x] Reusable custom templates.
- [x] Advanced layer management.
- [x] Visual animation timeline.
- [x] Optional keyframes.

### Phase 10 — Final verification and optimization

- [x] Run all Python tests.
- [x] Run all browser integration tests.
- [x] Run the FPP emulator.
- [x] Test the supplied nine-scene project.
- [x] Test all embedded media.
- [x] Test sports and season transitions.
- [x] Test team searching.
- [x] Test layer ordering.
- [x] Test storage-aware uploads.
- [x] Verify existing functionality.
- [x] Benchmark resources.
- [ ] Perform hardware testing where available.
- [x] Update documentation.
- [x] Update changelog.
- [x] Update version information after verification.

---

# PART R — MANDATORY DEVELOPMENT RULES

## 92. Preservation, security and quality requirements

- Do not unnecessarily rewrite the entire plugin.
- Do not remove working features to simplify implementation.
- Do not sacrifice performance for visual features.
- Do not introduce heavy dependencies without justification.
- Do not break saved layouts.
- Do not silently discard customization.
- Do not silently substitute fonts.
- Do not silently substitute media.
- Do not unnecessarily duplicate rendering logic.
- Do not create controls that only affect browser preview.
- Do not mark tasks complete without native verification.
- Do not hide failing tests.
- Do not weaken existing tests merely to obtain passing results.
- Do not modify unrelated FPP configuration.
- Do not publish private configurations or media.
- Do not introduce unintended FPP commands.
- Do not automatically delete media to free storage.
- Do not allow uploads to completely fill FPP storage.
- Do not remove necessary memory protections.
- Do not remove security validation.
- Do not decode all stored media simultaneously.
- Do not render inactive scenes unnecessarily.
- Do not confuse storage capacity with rendering capability.
- Do not fabricate sports statistics.
- Do not fabricate season dates.
- Do not treat missing statistics as zero.
- Do not treat unavailable schedules as confirmed offseason.
- Do not generate false scoring events.
- Do not allow new statistics to bypass streaming delay.
- Do not expire permanent team-follow scenes.
- Do not require manual team loading during normal operation.
- Do not reverse existing scene compositing when reorganizing the layer panel.
- Preserve supported FPP versions.
- Preserve hardware integration.
- Preserve security protections.
- Preserve performance optimizations.
- Preserve backward compatibility wherever practical.

Before major architectural changes, identify actual root causes and document the implementation approach.

## 93. Required development completion report

At the end of each development phase, document:

1. Completed tasks.
2. Remaining tasks.
3. Bugs reproduced.
4. Root causes identified.
5. Changes implemented.
6. Modified files.
7. Tests added.
8. Tests executed.
9. Test failures and explanations.
10. Screenshots or rendered examples.
11. Browser/native comparisons.
12. CPU impact.
13. Memory impact.
14. Storage impact.
15. External API impact.
16. Backward compatibility.
17. Hardware testing required.
18. Known limitations.
19. Recommended next phase.

Maintain the persistent development checklist.

Do not claim the entire roadmap is complete unless every requirement has been implemented and appropriately verified.

Continue with the next available development phase when the current phase is stable, without requiring the user to repeatedly paste this roadmap.

---

# FINAL OBJECTIVE

Turtle Clock should provide the flexibility of an xLights-style LED effects designer combined with a professional real-time digital signage, advertising and sports scoreboard platform.

Every displayed text label, image, widget, template and animation should be easy to customize without editing source code.

Users should be able to:

- Select fonts and obtain accurate rendering.
- Resize text without unwanted distortion.
- Edit every displayed text component.
- Customize every template.
- Move images and GIFs like xLights.
- Independently control image dimensions and movement speed.
- Easily locate available widgets.
- Easily access the active scene's layers.
- Immediately understand which layers are in front and behind.
- Drag and drop layers without confusion.
- Visually identify media before selecting it.
- Organize large media libraries.
- Upload as much media as available FPP storage reasonably permits.
- View actual FPP storage usage.
- Create reusable scenes and templates.
- Display professional stadium-style sports scoreboards.
- Display live scores, clocks, timeouts and sport-specific statistics.
- Display quarter, period and inning scoring.
- Display stadium weather and temperature.
- Display local time at the game location.
- Follow favorite teams throughout the entire year.
- Display attractive offseason team information.
- Automatically discover newly scheduled games and season openers.
- Automatically load team catalogs and logos.
- Find teams using partial names and spelling mistakes.
- Easily locate nearby and favorite teams.
- Design complex animated advertising displays.
- Accurately preview what will appear on the physical LED matrix.

All of this must be accomplished while keeping the FPP runtime lightweight, efficient, secure and reliable on supported low-powered controllers.

Begin by reviewing the current repository, establishing the baseline, creating the persistent development checklist and implementing Phase 1.

Continue through the development roadmap in manageable, verified stages.
