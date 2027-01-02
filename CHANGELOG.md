# Changes

## 3.0.14

- Keep a recent football play ID through a sparse summary at the same score, period and clock, including quarter breaks without a replay animation.
- Show the last successful ESPN check and the time a live football scoreboard has stayed unchanged. Keep failed requests separate and include game timing in performance details.

## 3.0.13

- Keep game details moving even when several slow leagues fill the polling interval. Check five leagues and eight games together in a repeatable offline test.
- Verify that the team picker draws the cached image on its thumbnail and that new scoreboards save extra stadium weather as off.

## 3.0.12

- Turn off extra stadium lookups unless explicitly enabled. Keep ESPN conditions, local weather and saved choices. Stop before fetching a forecast when the setting is turned off during a city lookup.
- Schedule the next league poll as soon as scores arrive. Let detail and team requests yield to live scores and include league timing and errors in the performance report.
- Reduce FPP web traffic by sharing two logo download slots per editor, skipping cached team catalogs and sending only missing automatic scenes during live updates.
- Batch logo index writes, keep cache writes outside reader locks and release the PHP session while waiting for the player. Keep the New Year ball and fireworks settings intact.

## 3.0.11

- Choose a sports team as the New Year ball. Use the same cached logo on the daytime tower and in the final minute, with the crystal ball as the default and offline fallback.
- Add optional team-shaped fireworks and a small launch flash with a rising trail for both regular and team bursts. Keep the daytime tower still.
- Cover the five leagues, saved selections, standalone logo loading, badge movement, launch timing and readable countdown digits across panel sizes.

## 3.0.10

- Enlarge the main editor preview, remove the desktop width cap and keep the panel size stable when controls below it change. Add a browser-local Wide preview toggle that keeps editing, zoom, pan and full screen available.
- Update the holiday rollover test to expect seconds in the final New Year minute.

## 3.0.9

- Let countdown title and caption row heights respond to fixed text and explicit row sizes. Clarify inner box dimensions and allow fitting letter width at the current height in Text Studio.

## 3.0.8

- Show both hours and minutes on New Year's Eve; omit zero hours and leading zeroes. Display unpadded seconds during the existing final-minute animation.

## 3.0.7

- On New Year's Eve, replace the card's emoji with a static crystal ball and tower, without fireworks. Use only the largest remaining unit (H, M, S).
- Preserve the 60-second ball-drop and midnight-fireworks frames unchanged. Keep all other holiday icons, settings and dates intact.

## 3.0.6

- Show hours, minutes and seconds on all New Year countdown presets during the final 24 hours.
- Render a synchronized final-minute crystal ball drop, lighted tower, large seconds and 90 seconds of midnight fireworks in native panel resolution; simplify for smaller widget boxes.
- Add editor-only ball-drop and fireworks simulations. Preserve configured time zone, scene layout and FPP playback ownership.

## 3.0.5

- Keep actual football plays and enforced penalties separate, including consecutive drive entries and late same-ID corrections. Show readable yellow-flag pages for team, foul, yardage, no play, declined or offsetting status and confirmed final ball spot.
- Recover recent drive entries from the selected game summary within the existing bounded polling queue. Do not invent missing paths or replay a nullified snap.
- Finish queued penalties before a timeout banner and add no-play and pass-plus-penalty preview samples with duration-aware controls.

## 3.0.4

- Look up game weather from the actual event venue, including a verified city fallback, and display it in the automatic Game day footer.
- Animate passes, punts, interceptions, returns, enforced penalties and touchdowns. Keep the timeout caller on screen while the feed reports a pause and recognize the opening kick after the clock has started.
- Restore the scoreboard at the end of a score animation even between frame deadlines. Retry transient live connection timeouts sooner.
- Exercise the new samples in the editor and through FPP's virtual display.

## 3.0.3

- Center, align, mirror and evenly space selections with a toolbar below the canvas. Copy and paste widgets with Ctrl or Cmd shortcuts.
- Turn complete widgets with four corner arrows, a live angle, Shift snapping and numeric entry. Preserve existing in-box animation and independent AM/PM placement.
- Try football plays and halftime receiver states directly under a scoreboard. Keep the rest of the scene on its own data and preserve streaming delays.
- Place a scheduled game’s network beside the date and time with a separate matchup row. Keep custom footers intact.

## 3.0.2

- Animate new football plays in the Game day footer, including kick distance, touchbacks, returns and available field position. Show the second-half receiver with explicit uncertainty. Add four football samples to the simulator.
- Respect delayed game updates, custom rows and the first snapshot. Play visuals do not launch sequences. Limit halftime detail checks to the existing bounded summary queue.
- Keep small team codes and game clocks readable. Protect the last row of short labels when a divider lands on the same pixel during downsizing.

## 3.0.1

- Give AM/PM an editable clock part with inline, side, corner and free panel positions. Preserve its own styling and placement through saving, reloading, resizing and toggling.
- Fit date and temperature separately on all four edges. Add date format help, direct selection and clearer inspector controls.
- Keep automatic effects from consuming tiny lettering. Detect missing or indistinguishable clock characters at small sizes and share fallback decisions with the browser and ticker.
- Add font and ticker audits, editor interaction tests and real FPP Virtual Display checks for clock parts, scrolling and sequence takeover.

## 3.0.0

- Rebrand Turtle Clock as ShellGlow with the Raven Ridge turtle and LED panel icon. Preserve plugin identity and user data.
- Discover physical panel, virtual matrix, framebuffer and RGB pixel-overlay targets through read-only FPP APIs. Validate compatible geometry and pixel format before rendering.
- Prepare public catalog metadata and document official submission and hardware testing steps.


## 2.9.0

- Select individual text regions on the panel. Open Text studio to compare seven weekdays, set fixed heights, adjust spacing, match selected scenes, upload validated outline fonts and export a still pixel SVG.
- Keep fixed text aligned inside a crop and optionally resize it with the layer. Group controls by selection and tuck long tips away.
- Add live football and final period displays to Game day with per-stat choices, team timeouts, a possession marker, winner and additional overtime columns.

## 2.8.0

- Share widget defaults, limits and raster rules. Preserve widget dimensions when moving, extension data on round trips and individual text styles on output.
- Add separate clock sections, AM/PM space, radio band controls, score separators, pregame labels, team variables and independent possession styles. Refresh visible seconds inside nested templates.
- Improve downscaled glyphs, emoji coverage, light and dark themes, and browser cache cleanup. Stream large uploads within the storage reserve and include approved DejaVu recovery files in backups.
- Record scene handoff gaps, paused frames and idle delay. Reset FPS history on pause. Back off on provider denials and rate limits. Document service restrictions.

## 2.7.0

- Add tabbed editing, a local draft during shows, map and FPP location choices, timing graphs and a separate live-game manager.
- Add Broadcast boards, game clocks, field position, optional stadium weather, season and team cards and independent text controls.
- Add conditional scenes, missing-data messages and stills. Allow up to 80 scenes within the existing memory and layout limits.
- Improve small LED digits and stacked accents. Add text opacity, overflow scrolling, picture trimming, transparent black and rotated peekaboo.
- Add reusable template previews and merge, searchable widget favorites, layer picking and portable project backups with referenced uploads.

- Add proportional panel fitting and fixed pixels, weather retention and stale sports labels, punctuation for small LED grids, and drop and scroll regression tests.

## 2.6.6

- Preserve kerning between ticker strips and carry fractional bitmap positions across a long message. Retain overhanging ink at the viewport edge in both scroll directions.

## 2.6.5

- Keep Output performance available when Show preview is off. Measure 30 seconds of output counters, copy the results with scene names or clear them. Sampling stops when hidden or paused.
- Use the running player's target for comparisons and skip building unused preview data when the editor is idle.

## 2.6.4

- Keep natural text height stable when clock, temperature or score digits change at top, middle and bottom alignment.
- Seek to the visible ticker chunks and clip moving art before blending. Preserve wrap spacing and timing.

## 2.6.3

- Choose panel time, venue time or both for scheduled starts. Add venue clocks to information rows and customize event weather, units and captions when supplied.

## 2.6.2

- Page and navigate team results by keyboard. Prioritize followed and visible logos, retry missed images within limits and suspend lookups during show playback.

## 2.6.1

- Reopen the same import file immediately after canceling review without starting a second import.

## 2.6.0

- Add reusable motion presets and editable keyframes for position, size, angle, opacity and tint. Share the scene clock with preview and custom scoring animations. Stop rendering completed one-shot transforms when the rest of the scene is still.

## 2.5.2

- Inspect exact panel pixels, pan and switch to a full-screen view. Add phone shortcuts and keep the preview usable with expanded controls.
- Shift or resize grouped layers’ display times together in the timeline. Respect locks and keep individual tracks editable.

## 2.5.1

- Review imports, replace missing fonts and merge scaled scenes and birthdays. Preserve editor state on cancellation, check limits before uploading media and keep triggers off by default.
- Send explicit weather fields for the original Sample weather toggle so the PHP bridge passes them intact.

## 2.5.0

- Freeze a preview in the panel time zone and simulate calendar events, weather, games, scoring animations and missing data. Compare one browser and native frame using identical inputs, with stale-response protection.

## 2.4.3

- Reduce copying for background game discovery and scoreboard playback. Keep streaming delays and scoring commands separate from preview.
- Hold queued wins and scores until the board is visible. Stop look-ahead between steps during a show and report recent render and output gaps.

## 2.4.2

- Refresh long-range team schedules and protect permanent scenes through postponements and outages. Add team colors, a dated record and a clearer waiting message.

## 2.4.1

- Compare installed font coverage on the player and editor, report substitutions and allow retrying a font. Label the game state selector.

## 2.4.0

- Choose and rotate scoreboard information by game state, including per-period scores, records, venue and custom messages. Protect score actions from incomplete results.

## 2.3.0

- Add file organization, multi-file uploads and replacement in layouts, protected cleanup, upload thumbnails and on-demand video previews.

## 2.2.2

- Group and resize widgets, align to guides, save reusable selections and copy across scenes with playback actions cleared.

## 2.2.1

- Animate whole text blocks along picture paths using elapsed scene time, custom endpoints and repeat controls.

## 2.2.0

- Add spacing, width, integer scaling, overhang and outline controls, plus calendar, weather, countdown and component formatting with live variable examples.

See the [verification log](docs/development-log.md) for test runs, limitations and hardware checks.

## 2.1.0

- Fix content-dependent OS font sizes with optional fixed baselines and stronger mask and metric checks. Retain legacy sizing, preserve missing font selections and support on-demand family previews and favorites.
- Add multiline and wrapped text, padding and placement controls, template variables and additional clock and countdown part styles.
- Separate picture size, movement path and GIF timing. Include full-panel travel, diagonals, custom endpoints, bounce, peek, wave, rotation, zoom, repeat and tiling.
- Show the front layer first with matching drag order, search, lock, visibility, side handles and alignment. Add a visual timeline, browser-local visual templates and preview zoom. Retain saved compositing order.
- Preserve team identity with an empty schedule. Load cached team lists automatically and support misspellings, favorites and recents. Add game-state footers and optional period, situation, venue and forecast data to the streaming-delayed snapshot.
- Add paginated visual media selection with on-demand usage reporting and low-space checks. Replace count and total clip limits with free-space protection while retaining processing budgets.
- Keep original geometry for scaled fields that lose precision on panel changes. Verify native save and render after model changes.
- See [upgrade notes and limits](docs/update-2.1.md), [development log](docs/development-log.md) and [roadmap](docs/development-roadmap.md).

## 2.0.0–2.0.2

- Restore manually dismissed games on explicit creation, reconcile leagues, and add birthday scenes, clock faces, video, layer effects, fonts, win and scoring visuals, and local or remote FPP event targets.
- Improve frame handoff, pacing, show priority, diagnostics, caption readability and footer sizing. See [2.0 notes](docs/update-2.0.md) and [output diagnostics](docs/performance.md).

## 1.10.0

- Automatically create scenes for scheduled games on their local game day, before kickoff, then follow live play. Keep independent league refresh deadlines so busy NFL polling cannot postpone NHL discovery.
- Remove only managed game scenes 24 hours after the confirmed final (plus streaming delay). Persist official last-play/first-observed final times across restarts and date changes; preserve user-created and permanently kept scenes.
- Add Keep scene permanently and promote a generated scene when switched to team-follow mode. Automatic favorite-team boards show the final for 24 hours, then the next game; fall back to team schedules when ESPN nextEvent is stale.
- Check live/near-kickoff scoreboard leagues every 15 seconds, with quiet adaptive discovery and local-date rollover checks. Stop frequent final detail polling and back off failed requests. Preserve background updates and show/Remote priority.
- Allow 64 automatic game scenes alongside 16 user scenes; retain 320 widgets, 448 KiB layouts, one-scene rendering and service limits. Extend the disk logo cache to 256 with unchanged decoded cache bounds.
- Reconcile automatic additions/expiry in the editor, preserve unsaved edits for review, and prevent stale Save requests from restoring expired scenes. Add multi-day, restart, pregame/live, independent timer, schedule fallback and browser retention/parity checks.

## 1.9.0

- Give scoreboard team labels, game status/clock, start time, matchup and league caption independent font, size, color, alignment and visibility controls. Clearly label the main Score / VS controls.
- Replace fixed five-pixel footer cells with readable seven-pixel rows on 128 × 64 panels. Reflow visible footer sections, shorten long captions and use team abbreviations when full names cannot fit readably.
- Use concise Upcoming and period/game-clock labels without changing ESPN timing or streaming delay.
- Add optional automatic scenes for selected leagues’ live games and a Create live-game scenes now button. Copy scoreboard styling, pin each game, preserve scene enable/disable choices and avoid duplicates. New scoring playback and streaming delay start off.
- Keep finished game scenes for manual review/removal; dismiss a deleted automatic game so it is not recreated. Preserve the 16-scene/320-widget limits and existing playback mode.
- Reuse shared ESPN caches and schedule checks; automatic creation runs only while the clock is enabled. Verify persistence, text rendering parity, fonts, visibility, creation and background updates.

## 1.8.0

- Refresh ESPN data for every enabled scene, including background scenes while a different scene is held. Add optional inline logos and full names to tickers.
- Accept empty settings objects after the PHP bridge’s empty-object/array round trip.
- Fix ESPN score loading when editing a scene while another scene plays or the clock is off. Show last successful fetch, next check and actual connection errors.
- Add current live-game checkboxes and Include live alongside favorites, with deduplicated selection. Add college football and MLB to NFL/NBA/NHL.
- Add a two-team scoreboard widget with optional cached logos, team labels, large scores, live/final status, start date and matchup. Follow a team automatically or pin a game.
- Add opt-in sequence/playlist actions for scores, sport-specific events and wins. Baseline existing scores, claim official event IDs before commands, and support skip, bounded idle queue or explicit replacement.
- Share adaptive polling: live league scores every 30 seconds, armed game details every 15 seconds, no detail polling after final, and next-game lookups with long idle waits. Preserve show/Remote priority and bounded resource use.
- Add I watch on a streaming service and a 0–600 second per-scoreboard delay. Delay game clock, score/status changes and actions together; zero added delay by default in local buffers.
- Add selection, parsing, polling, action/restart/deduplication, streaming-delay, logo, rendering and browser/PHP regression checks.

## 1.7.1

- Move scene layers into the left sidebar beneath a collapsible Add widget menu.
  Remember the menu preference in this browser and keep drag/grip reordering.
- Align the preview and two sidebars beneath shared scene controls. Fit the
  desktop preview below the fixed FPP header; independently scroll long layers
  and widget settings with extra bottom space for the final controls.
- Keep layer drag auto-scroll inside its sidebar, support long layer-name
  tooltips, and reset settings to the top when selecting a different widget.
- Stack the panels on small screens, cap the mobile layer list, and preserve
  preview-off behavior, native rendering, saved scenes and playback priority.

## 1.7.0

- Add left/right/up/down scrolling for 3D or flat text, with speed/gap controls,
  plus looping horizontal/vertical flips and spin. Retain Pop, Float and Tilt.
- Add independent In/Out transitions and fractional-second durations to every
  widget: Fade, four Slide and four Wipe directions, Zoom, 3D Fly/grow, two
  Flips, Spin/grow, Blinds, Dissolve, Circle/iris and Clock wipe. None preserves
  steady weather/text; no whole-scene fade or overlay clear is introduced.
- Add optional per-widget start delay and display time, smooth/linear pacing,
  and proportionate shortening when entrance and exit exceed the display window.
  A held scene has no automatic exit unless its widget has a display time.
- Track visible scene age in single and cycle modes. Pause it during shows,
  Remote/MultiSync playback and the idle return delay; reset on explicit Play.
  Start exits before a cycling scene ends without delaying show playback.
- Add local preview replay and a time scrubber. Check output preview uses the
  chosen scene time; scrubbing/replaying does not enable or change panel output.
- Schedule only active transitions at the existing 2/5 fps cap. Skip hidden
  widgets, cache completed static layers, and share three small bounded masks.
  Preserve once-per-second FPP checks, CPU/memory caps and four recurring movers.
- Verify independent timing, steady widgets through scene changes, all transition
  and text-motion pixel parity, save/reload, preview-off, pacing and show priority.

## 1.6.0

- Add independent Native font size and Exact pixel height modes. Exact size
  can extend beyond a smaller box and clip instead of shrinking the letters.
  Preserve Fit mode for existing layouts and make it available to tickers too.
- Add real local Sans bold/italic/bold italic, Monospace bold and Serif
  bold/italic styles, plus native 7x10 and 12x15 bold pixel fonts (26 choices).
  Normalize crisp letter height after removing antialiased edge pixels.
- Add optional extruded 3D text with adjustable depth, side color and direction,
  plus bounded Pop/grow, Float and Tilt/rock animation. Keep widget backgrounds
  stationary and render moving text only at the existing 2/5 fps setting.
  Count animated text in the existing four-moving-widgets-per-scene limit.
- Verify native/explicit font size, real local styles, depth directions,
  animation frames, validation, saved controls and browser/native pixel parity.

- Prepare large GIFs at the full panel dimensions by default, with filtered
  panel-pixel sizing similar to an xLights model export. Avoid reducing a
  square source to 64x64 before widening it onto a 128x64 display.
- Retain filtered RGB/RGBA edge colors in lossless PNG frame sheets. Use a
  palette only if needed for the encoded-byte cap, with improved opaque
  palette selection. This preserves faint fireworks trails and gradients.
- Choose one bounded preparation size up front. Earlier frames no longer
  receive extra blur from being repeatedly reduced as more frames arrive.
- Add GIF resizing choices: Panel pixels (default), optional Bright trails
  with linear-light reduction, and Smooth to retain source proportions.
- Share filtered image reduction between the browser preview and native
  player, including still PNG/JPEG/WebP images, crop/fit modes and transparent
  edges. Keep point sampling for enlargement and bounded raster caches.
- Retain existing animation, decoded-pixel, upload, CPU and memory limits.
  Re-upload original GIFs to replace images prepared by earlier versions.
- Verify full matrix resolution, preservation of more than 256 edge colors,
  equal detail in repeated early/late frames, transparent trail processing,
  bounded palette fallback and export/import of the preparation choice.

## 1.5.0

- Add animated GIFs as scene backgrounds and resizable/layered Image widgets,
  including New Year fireworks behind the clock and countdown.
- Prepare GIF palettes, transparency and disposal once during upload into a
  local indexed PNG frame sheet. No runtime GIF decoding, extra packages or
  external GIF/font/video services. Static PNG/JPEG/WebP support is preserved.
- Accept GIFs up to 8 MiB using bounded chunks and one preparation worker, so
  large files fit the existing PHP/socket request limits and the control loop
  remains available. Clean temporary uploads after preparation or cancellation.
- Cap prepared animations to 100 frames, 20 seconds and a 1,048,576-pixel sheet;
  resize or shorten larger sources. Bound source dimensions and decode work.
  Allow six GIF assets total and count GIF backgrounds/widgets in each scene's
  four-moving-layer limit. Keep existing CPU/memory and 2/5 fps limits.
- Preserve long pauses and loop animations, slowing fast frame delays to the
  selected rate. Animate GIF-only scenes, reset playback with scene changes,
  and retain show/Remote/return-delay priority and once-per-second status checks.
- Preview the same frames/timing locally, with no secure-context codec API
  requirement. Show preview off stops GIF rendering and new image loads.
- Preserve animated frames, timing and transparency through export/import,
  saved scenes, service restarts and plugin reinstalls. Enlarge contain-fit
  images consistently with the preview when their widget is resized.
- Verify GIF disposal, timing, layering, upload bounds, transparency, resource
  caps and show priority, plus browser/native frame parity and install lifecycle.

## 1.4.0

- Add scene tabs, add/duplicate/delete, individual durations, enabled flags,
  manual Play scene and ordered Play scenes. Migrate existing designs to Scene 1.
- Allow multiple Day and Night scenes, including scenes in both groups. Filter
  automatic cycles by FPP location and scheduler Dawn/Dusk/Sunrise/Sunset math,
  or fixed clock times, with minute offsets and the FPP system time zone.
- Count scene duration only while displayed, preserving show/Remote/test/bridge
  priority and the return delay. Render only one scene; report it on Status.
- Add preview following, drag ordering for tabs/layers, marquee edge picking
  with click-through interiors, and Alt-click for overlapping widgets.
- Hide irrelevant accent/dial controls and label colors by actual widget use.
  Add text outline/shadow with colors, widths and offsets in both renderers.
- Make Sans/Monospace/Serif crisp by default, retaining smooth edges as an
  option and readable pixel fallback for very short text. Add Keep text height
  to clip long fixed labels instead of shrinking them to fit the width.
- Preserve all-scene image references, import/export, countdown one-shot
  outcomes and disabled-scene timer behavior. Duplicate scenes with new IDs
  and playback actions off. Bound scenes to 16, widgets to 320 total/40 per
  scene, and normalized layouts to 448 KiB; retain service resource limits.
- Verify scheduler math against FPP 10.5 C++ source across seasons/DST/polar
  dates, and cover scene timing, priority, migration, font sizing and effects.

## 1.3.1

- Rebuild the complete Bold Pixel 7 × 9 alphabet to match its full-height clock
  digits, with readable diagonals, open counters and consistent letter spacing.
- Rebuild the larger bitmap fonts around their actual capital height, remove
  blank side margins and correct word spacing. Keep lowercase descenders on a
  common baseline instead of reserving unused space above/below every letter.
- Use one visible-height rule for fixed labels, countdowns, Tune To and scrolling
  text. Stop rounding bitmap enlargement down to whole multiples: a 21-pixel
  ticker can use its full height. Normalize DejaVu outline font height as well.
- Pick a matching smaller source grid when a detailed bitmap face is used in a
  short widget, avoiding lost strokes caused by shrinking a large raster.
- Keep pixel-center sampling aligned between native and browser rendering,
  including awkward scale ratios on long scrolling strips.
- Keep long scrolling messages complete, preserve baseline/spacing across
  cached chunks, and load countdown caption fonts when those are selected.
- Fix custom ticker text being cut to 500 characters on save. The editor and
  saved layout now both support up to 6,000 characters.
- Explain font style versus displayed pixel height in the inspector. Existing
  font IDs and layout fields are preserved; review text sizing after updating.
- Check actual visible height, alphabet geometry, measured widths, long-message
  bounds, and exact browser/native pixels for static and moving text at short,
  21-pixel, large and mixed-case settings. Rendering caches, animation limits,
  playback priority and service CPU/memory limits remain in place.

## 1.3.0

- Add Christmas, New Year and Halloween countdown presets and starter layouts,
  with local holiday dates, matching tree/fireworks/pumpkin icons and greetings.
- Add a holiday card with title, large number and days-to-go caption, plus a
  compact two-line badge. Resize the whole card, choose number and title fonts,
  and set number/caption/background colors. Keep existing timers classic by default.
- Offer holiday icons, a current-month icon, custom emoji or no icon, using the
  existing offline artwork and bounded caches. No new feed, font package or
  runtime conversion is needed.
- Count calendar dates by default for holiday presets, so December 12 to
  December 25 stays thirteen days throughout the evening. Complete 24-hour
  periods and the four original time formats remain available.
- Roll yearly displays to the following holiday after showing the greeting for
  the holiday itself. Playback actions always use a fixed date and one attempt;
  enabling an action disables annual display rollover. Styling does not rearm it.
- Refresh days-only cards at the target second while caching unchanged frames.
  Keep playback pause, return delay, preview toggle and CPU/memory limits.
- Cover local dates, DST, year boundaries, greetings, one-shot persistence and
  exact native/browser card and badge pixels, including large panels and icons.

## 1.2.0

- Render Unicode emoji pasted from the Windows emoji picker in tickers, custom
  text, Tune To labels and other text fields, using any of the eighteen fonts.
  Fix snowmen, Christmas trees and similar symbols falling back to question marks.
- Bundle 3,953 offline color emoji from Noto/Unicode Emoji 17.0. Use identical
  prebuilt 32-pixel artwork on the player and in the browser, with local lazy
  loading and bounded caches. No emoji font, shaping engine, added Debian
  package, external emoji request or per-frame conversion is needed on FPP.
- Keep variation selectors, flags, skin tones and joined emoji together during
  sizing and scrolling. Preserve the original Unicode text in saved/exported
  layouts. Emoji retain their own colors alongside the chosen text color.
- Fit static mixed text before allocating a raster; long moving messages still
  use bounded chunks. Preview Off also prevents new emoji image loads.
- Add Windows picker/help text and checks for all fonts, native/browser color
  parity, persistent Unicode, combined sequences and memory bounds. Existing
  playback priority, return delay and CPU/memory limits are unchanged.

## 1.1.1

- Add Return delay (seconds) under Panel and clock settings: defaults to 10,
  adjustable from 0 (immediate) to 600 seconds. Existing layouts get the default.
- Keep the entire layout and its animations off the overlay until FPP stays idle
  for the full delay. Every new song, sequence, test or bridge input restarts it.
  Works with the local playback status on both Players and MultiSync Remotes.
- Use monotonic elapsed time so clock corrections cannot shorten the delay.
  Missing playback status does not count as idle; enabled service restarts also
  observe the delay to avoid appearing between songs during a restart.
- Show the remaining idle wait on the editor and main Status card. Manual Start
  from off on an idle player remains immediate. Armed countdown actions continue
  to be checked while only the display is waiting.
- Re-read model state after releasing the clock's overlay lease, preventing stale
  active state from making the clock wait for an overlay it already released.
- Uses the existing once-per-second playback checks; no additional polls, timers,
  rendering or per-second disk writes while waiting.

## 1.1.0

- Add Tune To station widgets with editable label, frequency, band, layout and colors.
- Add scrolling custom-text and ESPN score tickers, NFL/NBA/NHL league and team
  selectors, shared two-minute score caches, seven-day team caches and stale-feed expiry.
- Add local image upload, per-widget images, whole-display image backgrounds,
  fit/crop/stretch and opacity, and image-inclusive layout export/import.
- Add chase, blink and solid marquee borders with one to six custom colors,
  bulb length/gap, border thickness and speed controls.
- Both weekday widgets now offer today only/all seven days and full/short names.
- Expand to eighteen fonts, including nine larger bitmap faces up to 24x32,
  a proper 7x9 bold font with open counters/spacing, and joined seven-segment digits.
- Fix dark segments overwriting lit beveled tips. Browser and native renderer
  now share exact pixel segment masks and deterministic pixel-center scaling. Text-height limit rises to 2048 pixels.
- Cache static layer runs between moving widgets to preserve overlap order.
  Animation defaults to 2 fps, with a 5 fps option; FPP playback polling stays once per second.
  Long ticker text uses bounded cached chunks rather than cropping at large font sizes.
  Four moving widgets maximum; CPU/memory limits are unchanged.
- Show the running clock card outside FPP’s mode panels, so it stays visible
  in Remote and Player modes even though both panels exist in the DOM.
- Replace the app icon with a turtle whose segmented shell is an analog clock.
- Includes the 1.0.3 Panels configuration lookup fix; no core FPP files are changed.

## 1.0.3

- Read the Panels tab's channeloutputs.json through FPP's channelOutputsJSON
  API, with its config-file API as a 404 fallback. The prior lookup incorrectly
  requested co-other, which belongs to Other Outputs and may not exist on a
  panel-only PocketScroller, causing the yellow panel-settings 404 warning.
- Keep live overlay names/dimensions authoritative and match panel metadata by
  start channel and channel count. No FPP output settings are changed.
- Test panel-only players without co-other, config-file fallback, unavailable
  optional panel configuration, denied reads and live model dimensions.

## 1.0.2

- Fix the service startup failure reported in the install log: WorkingDirectory
  takes a single unquoted path. Quoting it like an ExecStart argument made
  systemd treat the quotation mark as the first path character and reject it.
- Validate the generated unit with systemd-analyze before enabling/starting it.
- Add tests using systemd's real parser for standard and relocated media paths.
- Includes the FPP-wide API-discovery fix from 1.0.1. Update/reinstall to 1.0.2
  after disabling the faulty 1.0.0 API handler.

## 1.0.1

- Critical fix: the reserved root api.php now contains declarations only. FPP
  auto-includes it inside core API discovery on every request. Version 1.0.0
  incorrectly handled a request there and exited with an empty HTTP 403,
  blocking FPP file lists, configuration, settings and plugin management.
- Move the actual clock request handler to clock-api.php and update all callers.
- Cover FPP's include scope and unrelated core file/settings/plugin requests in
  regression checks, including when the clock service is not running.
- Version 1.0.0 installations can recover core APIs by renaming the plugin's
  api.php to api.php.disabled. This preserves sequences and configuration.

## 1.0.0

- Initial panel widget designer for FPP 10.5 and later.
- Detect panel geometry and overlay names through FPP APIs.
- Drag, resize, layer, duplicate, lock and style every widget; undo/redo and JSON import/export.
- Clock, weekday strip, date, temperature, weather icon/text, humidity, wind, countdown, text, dividers and borders.
- Eight font styles and digital, seven-segment, flip and analog clock looks.
- Bank-style, modern weather, flip, analog and countdown starters.
- Optional browser preview and a manual frame preview from the background renderer.
- Low-priority, bounded background service; unchanged frame suppression and optional ten-minute weather updates.
- Main Status page controls and playback-aware overlay release.
- Persisted one-shot countdown events with missed-event protection and busy-playback policy.
