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

Phases 1–4 have working changes. Check integration for the designer, then continue the sports data and team card work. Follow [Part Q](development-roadmap.md#part-q--implementation-order) in order. Unchecked items are still open unless marked implemented pending testing below.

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
