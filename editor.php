<?php
if (!isset($settings)) { http_response_code(403); exit; }
$tcVersion = trim(file_get_contents(__DIR__ . '/VERSION'));
$tcAsset = 'plugin.php?plugin=clock-plugin-fpp&amp;nopage=1&amp;v=' . rawurlencode($tcVersion) . '&amp;file=';
?>
<link rel="stylesheet" href="<?= $tcAsset ?>assets/editor.css">
<div id="turtle-clock" class="tc-app" data-version="<?= htmlspecialchars($tcVersion, ENT_QUOTES) ?>">
  <div class="tc-toolbar">
    <div class="d-flex align-items-center gap-2"><img src="<?= $tcAsset ?>icon.png" alt="" width="48" height="48" style="border-radius:9px"><div><strong class="fs-4">ShellGlow</strong><div class="small text-body-secondary">Signage designer · <span id="tc-dimensions">Detecting displays…</span></div></div></div>
    <div class="tc-actions">
      <label class="tc-check small" title="Show the widget list, layers and all settings together. Uncheck to use tabs."><input id="tc-stacked" type="checkbox" class="form-check-input" aria-describedby="tc-view-mode"> Show all controls</label>
      <small id="tc-view-mode" role="status"></small>
      <span id="tc-unsaved" class="text-warning" hidden>Unsaved changes</span>
      <button type="button" id="tc-save" class="btn btn-primary">Save layout</button>
      <button type="button" id="tc-start" class="btn btn-success">Start clock</button>
      <button type="button" id="tc-stop" class="btn btn-outline-danger">Stop</button>
    </div>
  </div>
  <div id="tc-message" role="status" class="alert alert-secondary py-2">Loading clock service…</div>
  <details class="tc-settings border rounded p-3 mb-3" open>
    <summary class="fw-semibold">Display and clock settings</summary>
    <div class="tc-settings-grid mt-3">
      <div><label for="tc-model">Display model</label> <button type="button" id="tc-detect" title="Refresh display detection" aria-label="Refresh display detection" class="btn btn-link btn-sm py-0">Refresh</button>
        <select id="tc-model" class="form-select mt-1"></select></div>
      <label title="Applies on model change or import">Resize widgets on model change or import<select id="tc-resize-mode" class="form-select"><option value="stretch">Stretch to panel</option><option value="fit">Fit proportionally · center</option><option value="fixed">Keep pixels · clamp to panel</option></select></label>
      <label>Time zone<input id="tc-timezone" class="form-control" placeholder="system or America/New_York"></label>
      <label>Clock brightness <span id="tc-brightness-value"></span><input id="tc-brightness" type="range" min="1" max="100" class="form-range"></label>
      <label>Background color<input id="tc-background" type="color" class="form-control form-control-color"></label>
      <label>Background image<select id="tc-background-image" class="form-select"></select></label>
      <label>Background image fit<select id="tc-background-fit" class="form-select"><option value="cover">Fill / crop</option><option value="contain">Fit inside</option><option value="stretch">Stretch</option></select></label>
      <label>Background image opacity<input id="tc-background-opacity" class="form-control" type="number" min="0" max="100"></label>
      <label>Animation rate<select id="tc-animation-fps" class="form-select"><option value="2">2 fps · lighter load</option><option value="5">5 fps · smoother</option><option value="10">10 fps · faster</option><option value="20">20 fps · highest target</option></select></label>
      <label class="tc-check"><input id="tc-day-night" type="checkbox" class="form-check-input"> Use day/night scene cycles</label>
      <label class="tc-check"><input id="tc-pause" type="checkbox" class="form-check-input"> Pause during sequences, playlists, tests and bridge input</label>
      <label class="tc-check"><input id="tc-pause-background" type="checkbox" class="form-check-input"> Pause background work during shows</label>
      <label>Prepare next scene (seconds before switch)<input id="tc-preload-seconds" class="form-control" type="number" min="0" max="5"></label>
      <label>Return delay (seconds)<input id="tc-return-delay" type="number" min="0" max="600" step="1" class="form-control" aria-describedby="tc-return-delay-help"><span id="tc-return-delay-help" class="small text-body-secondary d-block mt-1">Wait after playback ends. Each new song restarts the delay. 0 = immediate return.</span></label>
    </div>
    <div id="tc-solar-settings" class="mt-3" hidden>
      <div class="tc-settings-grid">
        <label>Day starts at<select id="tc-day-start" class="form-select"><option value="Dawn">Dawn · civil twilight</option><option value="SunRise">Sunrise</option><option value="time">Clock time</option></select></label>
        <label id="tc-day-time-wrap" hidden>Day clock time<input id="tc-day-time" type="time" class="form-control"></label>
        <label>Day offset (minutes)<input id="tc-day-offset" type="number" min="-720" max="720" class="form-control"></label>
        <label>Night starts at<select id="tc-night-start" class="form-select"><option value="Dusk">Dusk · civil twilight</option><option value="SunSet">Sunset</option><option value="time">Clock time</option></select></label>
        <label id="tc-night-time-wrap" hidden>Night clock time<input id="tc-night-time" type="time" class="form-control"></label>
        <label>Night offset (minutes)<input id="tc-night-offset" type="number" min="-720" max="720" class="form-control"></label>
      </div>
      <p class="small mt-2 mb-1">Play scenes cycles enabled Day scenes during the day and enabled Night scenes at night. A scene may join both. Solar times use FPP’s Latitude/Longitude, system time zone and scheduler calculation.</p>
      <p id="tc-solar-status" class="small text-body-secondary"></p><button id="tc-refresh-solar" type="button" class="btn btn-outline-secondary">Refresh FPP solar times</button>
    </div>
    <p class="small text-body-secondary mb-0 mt-2">Display names and dimensions come from FPP. Configure physical panels and virtual matrices in FPP, then refresh here. ShellGlow does not change output settings.</p>
    <p id="tc-detect-warning" class="small text-warning mb-0 mt-2" hidden></p>
  </details>
  <details class="border rounded p-3 mb-3" id="tc-birthday-calendar"><summary class="fw-semibold">Birthday calendar</summary><p class="small text-body-secondary">Birthdays repeat every year in the clock time zone. Add a Birthday widget, or mark a scene Show only on birthdays. Birth year is optional.</p><div id="tc-birthdays"></div></details>
  <section class="tc-scenes border rounded p-3 mb-3" aria-label="Clock scenes">
    <div id="tc-scene-tabs" class="tc-scene-tabs" role="tablist" aria-label="Scene previews"></div>
    <div class="tc-actions mt-2">
      <button id="tc-browse-scenes" type="button" class="btn btn-outline-secondary">Browse scenes</button>
      <dialog id="tc-scene-browser" aria-label="Browse scenes" class="border rounded">
        <div class="tc-actions mb-2">
          <input type="search" placeholder="Find a scene" aria-label="Find a scene" id="tc-scene-search" class="form-control">
          <select id="tc-scene-filter" aria-label="Filter scenes" class="form-select">
            <option value="all">All scenes</option><option value="personal">My scenes</option>
            <option value="game">Automatic games</option><option value="on">Enabled</option><option value="off">Disabled</option>
          </select>
          <button type="button" class="btn btn-sm btn-outline-secondary" id="tc-close-scenes">Close</button>
        </div>
        <p class="small text-body-secondary">Select to edit. Thumbnails use cached art and sample weather.</p>
        <div id="tc-scene-results"></div>
        <div class="tc-actions mt-2">
          <button type="button" class="btn btn-sm btn-outline-primary" id="tc-scenes-back">Previous</button>
          <span id="tc-scenes-count" aria-live="polite"></span>
          <button type="button" class="btn btn-sm btn-outline-primary" id="tc-scenes-next">Next</button>
        </div>
      </dialog>
      <button id="tc-add-scene" type="button" class="btn btn-outline-primary">Add scene</button>
      <button id="tc-duplicate-scene" type="button" class="btn btn-outline-secondary">Duplicate scene</button>
      <button id="tc-delete-scene" type="button" class="btn btn-outline-danger">Delete scene</button>
  <div class="tc-actions tc-desktop-options">
    <button class="btn btn-sm btn-outline-secondary" aria-controls="tc-library" aria-expanded="true" type="button" id="tc-collapse-library">Hide sidebar</button>
    <label class="small">Sidebar width <input type="range" id="tc-sidebar-width" min="10" max="21" value="14"></label>
    <label class="small">Inspector width <input type="range" id="tc-inspector-width" min="17" max="26" value="20"></label>
    <button class="btn btn-sm btn-outline-secondary" type="button" id="tc-default-widths">Reset widths</button>
  </div>
    </div>
    <div class="tc-settings-grid mt-3">
      <label>Scene name<input id="tc-scene-name" class="form-control" maxlength="80"></label>
      <label>Duration (seconds)<input id="tc-scene-duration" class="form-control" type="number" min="1" max="86400" step="1"></label>
      <label class="tc-check"><input id="tc-scene-enabled" type="checkbox" class="form-check-input"> Enabled</label>
      <label class="tc-check"><input id="tc-scene-day" type="checkbox" class="form-check-input"> Day</label>
      <label class="tc-check"><input id="tc-scene-night" type="checkbox" class="form-check-input"> Night</label>
      <label class="tc-check"><input id="tc-scene-birthdayOnly" type="checkbox" class="form-check-input"> Show only on birthdays</label>
      <label class="tc-check"><input id="tc-scene-keep" type="checkbox" class="form-check-input"> Keep scene permanently</label>
    </div>
    <div class="tc-actions mt-3">
      <button id="tc-play-scene" type="button" class="btn btn-success">Play scene</button>
      <button id="tc-play-scenes" type="button" class="btn btn-outline-success">Play scenes</button>
      <label class="tc-check"><input id="tc-follow-scenes" type="checkbox" class="form-check-input"> Follow playback in preview</label>
      <label class="tc-actions small">Include in Play scenes<select style="width:auto" id="tc-scene-availability" class="form-select">
        <option value="always">Always</option><option value="weather">When weather is available</option>
        <option value="game">When a scoreboard has a game</option><option value="live">Only during a live game</option>
        <option value="fallback">Only if no other scene qualifies</option>
      </select></label>
    </div>
    <p id="tc-scene-status" class="small text-body-secondary mt-2 mb-1"></p>
    <p class="small text-body-secondary mb-0">Drag tab grips to set playback order. Play scene holds one scene; Play scenes honors durations and day/night settings. Click a tab to edit without switching the panels. Disabled scenes pause their countdown actions.</p>
  </section>
    <details id="tc-live-scenes-settings" class="border rounded p-3 mb-3">
      <summary class="fw-semibold">Live-game scenes</summary>
      <label class="tc-check mt-2"><input id="tc-live-scenes-enabled" type="checkbox" class="form-check-input"> Automatically manage today’s game scenes while the clock is on</label>
      <div id="tc-live-scenes-leagues" class="tc-actions mt-2" aria-label="Live-game scene leagues"></div>
      <label class="mt-2">New scene duration (seconds)<input id="tc-live-scenes-duration" class="form-control" type="number" min="1" max="86400" step="1" value="15"></label>
      <button id="tc-create-live-scenes" type="button" class="btn btn-outline-primary mt-2">Create today’s game scenes now</button>
      <p id="tc-live-scenes-status" class="small text-body-secondary mt-2 mb-1" role="status"></p>
      <p class="small text-body-secondary mb-0">Scheduled games appear on their game day in the clock time zone, then switch to live tracking. Automatic scenes expire 24 hours after the final result. User-created or permanently kept scenes remain. Create restores dismissed games. Up to 80 scenes total, including up to 64 automatic games. Widget and layout limits still apply. Scoring actions and streaming delay start off. Save settings, then use Play scenes to cycle.</p>
    </details>
  <div class="tc-workspace" id="tc-workspace">
    <nav id="tc-jump" aria-label="Designer sections">
      <button type="button" class="btn btn-sm btn-outline-secondary" data-jump="add-widgets">Add</button>
      <button type="button" class="btn btn-sm btn-outline-secondary" data-jump="layer-panel">Layers</button>
      <button type="button" class="btn btn-sm btn-outline-secondary" data-jump="preview-tools">Preview</button>
      <button type="button" class="btn btn-sm btn-outline-secondary" data-jump="inspector">Edit</button>
    </nav>
    <aside class="tc-library tc-scroll-panel border rounded p-3" id="tc-library" aria-label="Add widgets and scene layers">
      <div id="tc-library-tabs" class="tc-tabs"></div>
      <details id="tc-add-widgets">
        <summary class="fw-semibold">Add a widget</summary>
        <input type="search" class="form-control my-2" id="tc-widget-search" placeholder="Find a widget" aria-label="Find a widget">
        <label class="tc-check small"><input type="checkbox" class="form-check-input" id="tc-widget-samples"> Preview on hover</label>
        <canvas id="tc-widget-example" class="tc-example" aria-label="Widget sample" hidden></canvas>
        <div id="tc-palette" class="tc-palette"></div>
      </details>
      <details id="tc-templates" class="mt-2"><summary class="fw-semibold">Templates</summary>
        <label class="w-100 mt-2">Template name<input id="tc-template-name" class="form-control" type="text" maxlength="80" placeholder="Optional name"></label>
        <div id="tc-template-capture" class="tc-actions my-2"></div>
        <select id="tc-saved-templates" aria-label="Saved visual templates" class="form-select"></select>
        <canvas id="tc-template-example" class="tc-example" aria-label="Selected template preview" hidden></canvas>
        <div id="tc-template-actions" class="tc-actions my-2"></div>
        <label class="btn btn-sm btn-outline-secondary">Import template<input type="file" hidden accept=".json" id="tc-template-import"></label>
        <p class="small text-body-secondary">Saved in this browser. Templates reference local media and omit playback commands. Inserting a scene creates a new tab.</p>
        <hr>
        <label class="w-100">Starter layout<select id="tc-preset" class="form-select mt-1"><optgroup label="Clocks"><option value="bank">Bank wall clock</option><option value="modern">Modern weather</option><option value="flip">Flip clock</option><option value="analog">Analog clock</option></optgroup><optgroup label="Holidays"><option value="countdown">Christmas countdown</option><option value="countdown-newyear">New Year countdown</option><option value="countdown-halloween">Halloween countdown</option></optgroup><optgroup label="Sports"><option value="pro-football">NFL broadcast</option><option value="college-football">College football broadcast</option></optgroup><option value="blank">Blank canvas</option></select></label>
        <label class="w-100 mt-1">Destination<select id="tc-preset-mode" class="form-select">
          <option value="replace">Replace widgets in this scene</option><option value="new">Create a new scene</option><option value="merge">Add layers to this scene</option>
        </select></label>
        <canvas id="tc-preset-example" class="tc-example" aria-label="Starter layout preview" hidden></canvas>
        <button type="button" id="tc-preview-preset" class="btn btn-outline-secondary w-100 mt-2">Preview layout</button>
        <button type="button" id="tc-apply-preset" class="btn btn-outline-secondary w-100 mt-2">Apply layout</button>
        <p class="small text-body-secondary mt-2 mb-0">Previews use cached media. Choose Save layout to update the panels.</p>
      </details>
      <button type="button" class="btn btn-outline-secondary w-100 mt-2" id="tc-open-media">Media library</button>
      <section id="tc-layer-panel" class="tc-layer-library mt-3" aria-label="Layers used in this scene">
        <h2 class="h6">Layers used <span id="tc-layer-count" class="small text-body-secondary">0</span></h2>
        <input type="search" id="tc-layer-search" class="form-control mb-2" placeholder="Find a layer" aria-label="Find a layer">
        <label class="tc-check small"><input type="checkbox" class="form-check-input" id="tc-layer-previews"> Show text and pictures</label>
        <div id="tc-order" class="tc-order"></div>
        <details class="small tc-selection">
          <summary id="tc-selection-caption">Select, group and copy</summary>
          <div id="tc-selection-controls" class="tc-actions mt-2"></div>
          <p class="small mt-2 mb-0">Check layers or Shift-click the preview. Drag a selection to move it. Use its outer handles to resize. Click a layer name to edit one member. Unlock all members before moving.</p>
        </details>
        <div class="tc-stack-label">Front · top</div>
        <div id="tc-layers"></div>
        <div class="tc-stack-label">Back · bottom</div>
        <details class="small text-body-secondary mt-2"><summary>Layer help</summary><p>Click a border’s edge to move it; its middle selects widgets inside. Alt-click cycles overlapping widgets. Hidden layers pause their visuals and actions. Drag numbers or use arrow keys to reorder.</p></details>
      </section>
    </aside>
    <main class="tc-center">
      <div id="tc-show-notice" class="border rounded p-2 mb-2 small" hidden>
        <strong>Show in progress · panel output paused</strong>
        <div>Try the layout in this browser with cached data. Missing media may be blank. Live feeds and video stay paused.</div>
        <button id="tc-draft" type="button" class="btn btn-sm btn-outline-primary mt-1">Preview in browser</button>
      </div>
      <div id="tc-preview-tools" class="tc-preview-tools">
        <button id="tc-replay-preview" type="button" class="btn btn-sm btn-outline-secondary">Replay scene preview</button>
        <label class="small">Preview time <input id="tc-preview-time" type="range" min="0" max="15" step="0.1" value="0" aria-label="Scene preview time"><span id="tc-preview-seconds">0.0 s</span></label>
        <label class="tc-check fw-semibold"><input id="tc-show-preview" type="checkbox" class="form-check-input" checked> Show preview</label>
        <select id="tc-zoom" class="form-select form-select-sm" aria-label="Preview zoom"><option value="1">Fit panel</option><option value="1.5">150%</option><option value="2">200%</option><option value="4">400%</option><option value="px1">1:1 pixels</option><option value="px2">2× pixels</option><option value="px4">4× pixels</option><option value="px8">8× pixels</option><option value="px16">16× pixels</option></select>
        <label class="tc-check"><input id="tc-pan" type="checkbox" disabled class="form-check-input"> Pan</label>
        <button type="button" id="tc-wide-preview" class="btn btn-sm btn-outline-secondary" aria-pressed="false" aria-controls="tc-workspace" title="Use the full editor width and move the side panels below">Wide preview</button>
        <button type="button" id="tc-focus" class="btn btn-sm btn-outline-secondary">Full screen</button>
        <label class="tc-check"><input id="tc-grid" type="checkbox" class="form-check-input"> Pixel grid</label>
        <label class="tc-check"><input id="tc-sample" type="checkbox" class="form-check-input"> Sample weather</label>
      </div>
      <dialog id="tc-focus-dialog" aria-label="Full screen panel preview"></dialog>
      <div id="tc-preview-wrap" class="tc-preview-wrap border rounded">
        <button type="button" id="tc-focus-close" class="btn btn-sm btn-dark" hidden>Exit full screen</button>
        <div id="tc-viewport"><div id="tc-stage" class="tc-stage" aria-label="Panel preview. Select a widget to move or resize it.">
          <canvas id="tc-canvas" width="128" height="64" aria-label="Live panel preview"></canvas>
          <div id="tc-guide-x" class="tc-guide" hidden></div><div id="tc-guide-y" class="tc-guide" hidden></div>
          <div id="tc-multi" class="selected" hidden></div>
          <div id="tc-bounds" class="tc-bounds"></div>
          <div id="tc-periods"></div>
          <output id="tc-angle-readout" hidden></output>
          <div id="tc-highlight" aria-hidden="true" hidden></div>
        </div></div>
        <div id="tc-arrange" role="group" aria-label="Arrange widgets" hidden>
          <div id="tc-arrange-icons"></div>
          <label id="tc-space-choice" hidden><input type="checkbox" id="tc-space-panel" class="form-check-input"> Space across panel</label>
          <small id="tc-arrange-hint" role="status"></small>
        </div>
        <section id="tc-plays" aria-label="Football play previews" hidden>
          <div class="tc-play-line">
            <strong>Preview a play</strong>
            <span id="tc-play-status" role="status">Editor only</span>
            <button type="button" id="tc-play-clear" class="btn btn-sm" hidden>Back to live data</button>
          </div>
          <div id="tc-play-choices" class="tc-play-line">
            <button type="button" class="btn btn-sm" data-play="kickoff">Touchback</button>
            <button type="button" class="btn btn-sm" data-play="kickReturn">Kick return</button>
            <button type="button" class="btn btn-sm" data-play="fieldGoal">Field goal</button>
            <button type="button" class="btn btn-sm" data-play="rush">Run</button>
            <button type="button" class="btn btn-sm" data-play="pass">Pass</button>
            <button type="button" class="btn btn-sm" data-play="puntReturn">Punt return</button>
            <button type="button" class="btn btn-sm" data-play="penalty">No-play penalty</button>
            <button type="button" class="btn btn-sm" data-play="playPenalty">Pass + penalty</button>
            <button type="button" class="btn btn-sm" data-play="interception">Interception</button>
            <button type="button" class="btn btn-sm" data-play="touchdown">Touchdown</button>
            <button type="button" class="btn btn-sm" data-play="timeout">Timeout</button>
            <button type="button" class="btn btn-sm" data-play="gameWeather">Game weather</button>
            <button type="button" class="btn btn-sm" data-play="half">Halftime</button>
            <select id="tc-play-receiver" class="form-select form-select-sm" aria-label="Halftime receiver" hidden>
              <option value="confirmed">Confirmed</option><option value="likely">Likely</option><option value="unknown">Unknown</option>
            </select>
          </div>
        </section>
        <div id="tc-context" hidden>
          <div><small id="tc-context-layer"></small><strong id="tc-context-part"></strong></div>
          <button id="tc-box-edit" class="btn btn-sm" type="button"></button>
          <button id="tc-studio-open" class="btn btn-sm" type="button">Text studio</button>
          <button id="tc-show-stats" class="btn btn-sm" type="button">Game stats</button>
        </div>
        <button type="button" id="tc-font-retry" class="btn btn-sm btn-outline-warning mt-1" hidden>Preview paused while a font is unavailable. Retry fonts</button>
        <div id="tc-font-substitution" class="small text-warning mt-1" hidden></div>
        <p id="tc-preview-caption" class="small text-body-secondary mb-0 mt-3">Live preview · drag a widget to move it; drag its corner to resize.</p>
        <div class="tc-actions small mt-2">
          <span id="tc-selection-position"></span>
          <details class="tc-snap-options">
            <summary>Move and resize</summary>
            <div class="tc-actions mt-2">
              <label>Grid step (px) <input type="number" class="form-control" min="1" max="128" id="tc-snap-step" value="1"></label>
              <label><input type="checkbox" id="tc-snap-objects"> Snap to panel and layers</label>
              <label><input type="checkbox" id="tc-ratio"> Keep proportions</label>
              <label><input type="checkbox" id="tc-scale-text"> Scale fixed text with box height</label>
              <label><input type="checkbox" id="tc-around-center"> Resize from center</label>
              <label><input type="checkbox" id="tc-outlines" checked> Widget boundaries</label>
              <label><input type="checkbox" id="tc-guides" checked> Alignment guides</label>
              <span>Pan with the middle mouse button or turn on Pan and drag. Pixel zoom uses screen pixels.</span>
            </div>
          </details>
        </div>
        <details id="tc-timeline" class="mt-2">
          <summary class="small fw-semibold">Animation timeline</summary>
          <button type="button" id="tc-time-toggle" class="btn btn-sm btn-outline-secondary">Pause</button>
          <span id="tc-time-value" class="small"></span>
          <small>Yellow shows the preview time. Each bar shows when a layer is visible. Drag a bar to move it, or drag an end to change its length. Green bars move a whole group.</small>
          <div id="tc-tracks"></div>
        </details>
      </div>
      <details id="tc-performance" class="small mt-2">
          <summary>Output performance</summary>
          <div id="tc-output-chart" class="mt-2"></div>
          <p id="tc-performance-summary" class="mb-1 mt-2">Waiting for a performance sample.</p>
          <p class="text-body-secondary mb-1">Output counts updates accepted by FPP. The panel has its own scan rate. Gaps cover the last five seconds. At 20 fps a frame takes 50 ms, at 10 fps it takes 100 ms. Static or repeated pixels can leave longer gaps between updates.</p>
          <div class="tc-actions">
            <button id="tc-measure-output" type="button" class="btn btn-sm btn-outline-primary">Measure 30 seconds</button>
            <button id="tc-copy-performance" type="button" class="btn btn-sm btn-outline-secondary">Copy performance details</button>
            <button id="tc-clear-output" type="button" class="btn btn-sm btn-outline-secondary" hidden>Clear samples</button>
          </div>
          <p class="small mb-1 mt-2" role="status" id="tc-measurement-status"></p>
          <small>Keep this section open and visible. Samples use the saved player settings and include scene names. They stay in this tab and work with Show preview off.</small>
          <details><summary>Technical details</summary><pre id="tc-performance-details" class="mt-2 mb-0" style="max-height:140px;overflow:auto;white-space:pre-wrap"></pre></details>
      </details>
      <div id="tc-preview-off" class="border rounded p-4 text-body-secondary" hidden>Preview is off. Preview rendering and requests are stopped. Your panel clock keeps running.</div>
      <div class="tc-actions mt-3">
        <button type="button" id="tc-undo" class="btn btn-outline-secondary" disabled>Undo</button>
        <button type="button" id="tc-redo" class="btn btn-outline-secondary" disabled>Redo</button>
        <button type="button" id="tc-output-preview" class="btn btn-outline-secondary">Check output preview</button>
        <button type="button" id="tc-backup" title="Pack this layout and its uploaded pictures, GIFs and videos. Verified DejaVu copies included when available. Shared FPP videos and other OS fonts remain linked." class="btn btn-outline-secondary">Back up project</button>
        <button type="button" id="tc-export" class="btn btn-outline-secondary">Export layout</button>
        <label class="btn btn-outline-secondary mb-0">Import layout<input id="tc-import" type="file" accept=".tar,.json,application/json,application/x-tar" hidden></label>
      </div>

      <details class="border rounded p-2 mt-2 small" id="tc-sim">
        <summary class="fw-semibold">Try a date, weather or game</summary>
        <p class="mb-2">Preview only. Apply freezes the clock in the panel time zone. Animations keep running until you move the Preview time slider. Samples never save or send commands.</p>
        <div class="tc-sim-grid">
          <label>Clock time<select id="tc-sim-date" class="form-select form-select-sm">
            <option value="now">Freeze now</option><option value="custom">Choose date and time</option>
            <option value="12-25">Christmas</option><option value="01-01">New Year’s Day</option>
            <option value="10-31">Halloween</option><option value="birthday">Next birthday</option>
            <option value="countdown">Countdown finishes</option>
          </select></label>
          <label id="tc-sim-local-wrap" hidden>Local date and time<input type="datetime-local" step="1" id="tc-sim-local" class="form-control form-control-sm"></label>
          <label>Weather<select id="tc-sim-weather" class="form-select form-select-sm">
            <option value="">Use preview weather</option><option value="missing">Unavailable</option>
            <option value="0">Clear</option><option value="2">Partly cloudy</option><option value="3">Overcast</option>
            <option value="45">Fog</option><option value="63">Rain</option><option value="73">Snow</option><option value="95">Thunderstorm</option>
          </select></label>
          <label>Scoreboards<select id="tc-sim-game" class="form-select form-select-sm">
            <option value="">Use actual games</option><option value="opener">Season opener</option>
            <option value="upcoming">Upcoming</option><option value="live">Live</option><option value="half">Half / intermission</option>
            <option value="fieldGoal">Football · field goal</option><option value="kickoff">Football · touchback</option>
            <option value="pass">Football · Pass</option>
            <option value="puntReturn">Football · Punt return</option>
            <option value="penalty">Football · No-play penalty</option>
            <option value="playPenalty">Football · Pass + penalty</option>
            <option value="interception">Football · Interception</option>
            <option value="touchdown">Football · Touchdown</option>
            <option value="timeout">Football · Timeout</option>
            <option value="gameWeather">Football · Game weather</option>
            <option value="kickReturn">Football · kick return</option><option value="rush">Football · run</option>
            <option value="final">Final</option><option value="idle">No schedule</option><option value="offseason">Offseason · season card</option><option value="missing">Feed unavailable</option>
          </select></label>
        </div>
        <div id="tc-sim-conditions" class="tc-sim-grid mt-2" hidden>
          <label>Temperature <span id="tc-sim-unit"></span><input type="number" min="-150" max="160" id="tc-sim-temp" value="72" class="form-control form-control-sm"></label>
          <label>Humidity (%)<input type="number" min="0" max="100" id="tc-sim-humidity" value="61" class="form-control form-control-sm"></label>
          <label>Wind speed<input type="number" min="0" max="300" id="tc-sim-wind" value="4" class="form-control form-control-sm"></label>
          <label class="tc-check"><input type="checkbox" id="tc-sim-night" class="form-check-input"> Night sky</label>
        </div>
        <div id="tc-sim-game-fields" class="tc-sim-grid mt-2" hidden>
          <label>Away score<input type="number" min="0" max="999" id="tc-sim-away" value="14" class="form-control form-control-sm"></label>
          <label>Home score<input type="number" min="0" max="999" id="tc-sim-home" value="7" class="form-control form-control-sm"></label>
          <label>Period / inning<input type="number" min="1" max="20" id="tc-sim-period" value="2" class="form-control form-control-sm"></label>
          <label>Game clock<input type="text" maxlength="5" id="tc-sim-clock" value="04:20" class="form-control form-control-sm"></label>
          <label>Away timeouts<input type="number" min="0" max="9" id="tc-sim-away-to" value="2" class="form-control form-control-sm"></label>
          <label>Home timeouts<input type="number" min="0" max="9" id="tc-sim-home-to" value="3" class="form-control form-control-sm"></label>
        </div>
        <div class="tc-actions mt-2">
          <button type="button" id="tc-sim-apply" class="btn btn-sm btn-primary">Apply to preview</button>
          <button type="button" id="tc-sim-clear" class="btn btn-sm btn-outline-secondary">Return to live data</button>
          <span id="tc-sim-status" aria-live="polite"></span>
        </div>
      </details>
    </main>
    <aside class="tc-inspector tc-scroll-panel border rounded p-3" id="tc-inspector" aria-label="Widget settings">
      <div class="tc-inspector-title"><h2 class="h6" id="tc-editing">Widget settings</h2><div id="tc-property-tabs" class="tc-tabs"></div></div><div id="tc-properties"><p class="text-body-secondary">Select a widget.</p></div>
    </aside>
  </div>
  <div id="tc-actual-wrap" class="border rounded p-3 mt-3" hidden>
    <div class="tc-actions"><strong>Compare one frame</strong><button id="tc-actual-close" type="button" class="btn btn-sm btn-outline-secondary">Close</button></div>
    <p class="small text-body-secondary" id="tc-actual-info"></p>
    <div class="tc-compare">
      <figure><figcaption>Browser estimate</figcaption><canvas id="tc-estimate" aria-label="Browser comparison frame"></canvas></figure>
      <figure><figcaption>Native renderer · panel pixels</figcaption><img id="tc-actual" alt="Output frame from the FPP clock renderer"></figure>
    </div>
  </div>
  <dialog id="tc-import-review" aria-labelledby="tc-import-title" class="border rounded p-3">
    <h2 id="tc-import-title" class="h5">Review layout</h2>
    <p id="tc-import-summary" class="fw-semibold"></p>
    <div id="tc-import-issues"></div>
    <label id="tc-import-favorites-wrap" hidden class="small mb-2"><input type="checkbox" id="tc-import-favorites"> Add favorite teams to this browser</label>
    <hr>
    <p class="small mb-2">Replace loads the project into the editor with the clock off. Save layout applies the change to the player. Undo restores your previous layout. Uploaded files stay in the media library.</p>
    <label id="tc-import-actions-wrap" class="small mb-2"><input type="checkbox" id="tc-import-keep-actions"> Keep enabled countdown and score commands when replacing</label>
    <p class="small" id="tc-import-merge-note"></p>
    <div class="tc-actions">
      <button id="tc-import-cancel" autofocus class="btn btn-sm btn-outline-secondary" type="button">Cancel</button>
      <button id="tc-import-merge" class="btn btn-sm btn-outline-primary" type="button">Merge scenes</button>
      <button id="tc-import-replace" class="btn btn-sm btn-primary" type="button">Replace layout</button>
    </div>
  </dialog>
  <div class="tc-tabs mt-3" id="tc-data-tabs"></div>
  <details class="border rounded p-3 mt-3" id="tc-image-library">
    <summary class="fw-semibold">Media library · images, GIFs and video</summary>
    <div class="tc-media-toolbar mt-3">
      <input type="search" id="tc-media-search" class="form-control" aria-label="Search media" placeholder="Search images, GIFs and videos" maxlength="100">
      <select id="tc-media-kind" class="form-select" aria-label="Media type"><option value="all">All media</option><option value="image">Images</option><option value="gif">GIFs</option><option value="video">Videos</option></select>
      <select id="tc-media-sort" class="form-select" aria-label="Sort media"><option value="name">Name</option><option value="size">Largest first</option><option value="date">Newest first</option><option value="kind">Type</option></select>
      <select id="tc-media-folder" class="form-select" aria-label="Media folder"><option value="">All folders</option></select>
      <select id="tc-media-view" class="form-select" aria-label="Media view"><option value="grid">Grid</option><option value="list">List</option></select>
      <select id="tc-media-size" class="form-select" aria-label="Thumbnail size"><option value="14">Medium cards</option><option value="10">Small cards</option><option value="20">Large cards</option></select>
      <label class="tc-check"><input type="checkbox" id="tc-media-checkers"> Show transparency</label>
      <button type="button" class="btn btn-outline-secondary" id="tc-media-refresh">Refresh</button>
    </div>
    <p class="small text-body-secondary mt-2">Tap a thumbnail to preview it. Use on panel updates a selected matching widget or adds a new one. Folders and display names organize your uploads here. Files in FPP Videos stay under FPP control.</p>
    <details><summary>GIF preparation settings</summary>
    <label class="d-block mb-2">GIF resizing<select id="tc-gif-rendering" class="form-select mt-1"><option value="panel">Panel pixels · xLights style</option><option value="led">Bright trails · LED detail</option><option value="smooth">Smooth · keep proportions</option></select><span class="small text-body-secondary">Panel pixels prepares the GIF at your display’s resolution. Bright trails emphasizes fine lights. Smooth keeps original proportions. Re-upload an older GIF to use the new resizing.</span></label>
    <p class="small">GIFs up to 8 MiB are prepared at the selected frame rate, with up to 100 frames and 20 seconds per clip. Large clips may be reduced or shortened.</p></details>
    <div id="tc-upload-zone" class="tc-actions mt-2 mb-2 border rounded p-2">
      <label class="btn btn-outline-secondary">Upload files<input id="tc-upload" type="file" accept="image/png,image/jpeg,image/webp,image/gif,.gif,video/*,.ts,.mkv" multiple hidden></label>
      <span class="small">Drop images, GIFs or videos here. Uploads run one at a time.</span>
      <progress id="tc-upload-total" aria-label="Overall file progress" hidden></progress>
    </div>
    <div id="tc-upload-log" class="small"></div>
    <div id="tc-media-tools" class="tc-actions my-2"></div>
    <div id="tc-media-replace" class="tc-actions my-2"></div>
    <span id="tc-upload-status" role="status" class="small"></span>
    <div id="tc-media-viewer" hidden></div>
    <div class="tc-media-grid" id="tc-images"></div>
    <div class="tc-actions my-3">
      <button type="button" id="tc-media-prev" class="btn btn-outline-secondary" disabled>Previous</button>
      <span class="small" role="status" id="tc-media-count"></span>
      <button type="button" id="tc-media-next" class="btn btn-outline-secondary" disabled>Next</button>
    </div>
    <h3 class="h6">FPP storage</h3><div id="tc-media-space"></div>
    <label class="mt-2">Keep free for FPP (MiB)<input type="number" min="32" max="1048576" id="tc-reserve" class="form-control"></label>
    <small>Save layout to change the reserve. Delete unused media only after saving your edits.</small>
  </details>
  <details id="tc-data-sports" class="border rounded p-3 mt-3">
    <summary class="fw-semibold">Sports ticker information</summary>
    <p class="small text-body-secondary mt-2 mb-0">Add a Scrolling ticker and choose ESPN scores. Choose NFL, college football, NBA, NHL or MLB. Pick favorites, individual live games, or Include live. Add Sports scoreboard for team logos, scores and optional scoring playback/streaming delay. Live scoreboard scenes check every 15 seconds; text tickers every 30 seconds. Finals stop frequent polling. Idle checks wait for upcoming starts. Fetch status appears in widget settings. Use only with permission for automated feed access and display of team logos. Review the <a href="https://disneytermsofuse.com/english/" target="_blank" rel="noopener noreferrer">provider terms</a> before enabling. ShellGlow is independent of ESPN.</p>
  </details>
  <details id="tc-data-weather" class="border rounded p-3 mt-3">
    <summary class="fw-semibold">Weather location</summary>
    <div class="tc-settings-grid mt-3">
      <label class="tc-check"><input id="tc-weather-enabled" type="checkbox" class="form-check-input"> Enable weather</label>
      <label>Keep last weather (minutes)<input type="number" min="15" max="60" class="form-control" id="tc-weather-age"><small>~ marks readings older than 15 minutes. After this limit the unavailable settings apply.</small></label>
      <label>Temperature<select id="tc-units" class="form-select"><option value="fahrenheit">Fahrenheit · mph</option><option value="celsius">Celsius · km/h</option></select></label>
      <label>City or postal code<input id="tc-city" class="form-control" placeholder="Jefferson, GA"></label>
      <div class="align-self-end"><button type="button" id="tc-search" class="btn btn-outline-secondary">Find location</button></div>
    </div>
    <div class="tc-actions mt-2">
      <button id="tc-location-fpp" type="button" class="btn btn-outline-primary">Use FPP location</button>
      <button id="tc-location-map" type="button" class="btn btn-outline-secondary" aria-expanded="false">Open world map</button>
      <span class="small">Opening the map loads OpenStreetMap tiles. Choosing a point checks its time zone with Open-Meteo.</span>
    </div>
    <div id="tc-map-tools" hidden>
      <div class="tc-actions my-2">
        <button id="tc-map-plus" type="button" class="btn btn-sm btn-outline-secondary">Zoom in</button>
        <button id="tc-map-minus" type="button" class="btn btn-sm btn-outline-secondary">Zoom out</button>
        <button id="tc-map-pin" type="button" class="btn btn-sm btn-outline-secondary">Use map center</button>
        <span class="small">Drag or use arrow keys to move. Click to place the pin.</span>
      </div>
      <div id="tc-map" role="group" tabindex="0" aria-label="Weather location map"><div id="tc-map-tiles"></div><i></i>
        <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>
      </div>
    </div>
    <div id="tc-locations" class="mt-2" role="status"></div>
    <div class="tc-actions mt-2"><span id="tc-zone-match" class="small"></span><button type="button" id="tc-apply-zone" class="btn btn-sm btn-outline-primary" hidden>Use for clock</button></div>
    <div class="tc-settings-grid mt-2">
      <label>Location name<input id="tc-location-label" class="form-control"></label>
      <label>Latitude<input id="tc-latitude" type="number" min="-90" max="90" step="any" class="form-control"></label>
      <label>Longitude<input id="tc-longitude" type="number" min="-180" max="180" step="any" class="form-control"></label>
    </div>
    <button type="button" id="tc-refresh-weather" class="btn btn-outline-secondary mt-2">Refresh saved weather location</button>
    <p class="small text-body-secondary mb-0 mt-2">Optional weather from <a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Open-Meteo</a>, under CC BY 4.0. The <a href="https://open-meteo.com/en/terms" target="_blank" rel="noopener noreferrer">free service</a> is for non-commercial use. City searches send the search text. Time zone lookup uses the selected point. Weather requests use your enabled weather location or a game’s published venue when selected. Updates run every ten minutes while the clock is on. Stale readings disappear after one hour.</p>
  </details>
  <details id="tc-data-clock" class="border rounded p-3 mt-3">
    <summary class="fw-semibold">Countdown trigger status and help</summary>
    <div id="tc-events" class="mt-2"></div>
    <p class="small text-body-secondary mt-2">Add a countdown widget, choose its date/time, select a sequence or playlist, and enable “Run at zero.” Saving arms it once. Clock time and target time use the selected time zone. Keep the clock on for the trigger to run. Targets missed while stopped or offline are not replayed. Triggers run on a one-second timer; use FPP’s scheduler for show-critical timing.</p>
    <p class="small text-body-secondary">A sequence action plays a lights-only .fseq. Use a playlist for synchronized music/video. “Skip if FPP is busy” protects current playback. “Replace current playback” intentionally starts the countdown’s selection instead.</p>
    <p class="small text-body-secondary mb-0">Text widgets support {time}, {date}, {weekday}, {temp}, {weather}, {humidity}, {wind}, and {ampm}. Pixel fonts use uppercase; installed sans, mono, and serif fonts preserve case. Log: plugin-clock-plugin-fpp.log in FPP’s log viewer.</p>
  </details>
</div>
<script defer src="<?= $tcAsset ?>assets/widget-effects.js"></script>
<script defer src="<?= $tcAsset ?>assets/layer-effects.js"></script>
<script defer src="<?= $tcAsset ?>assets/clock-widgets.js"></script>
<script defer src="<?= $tcAsset ?>assets/celebrations.js"></script>
<script defer src="<?= $tcAsset ?>assets/pictures.js"></script>
<script defer src="<?= $tcAsset ?>assets/renderer.js"></script>
<script defer src="<?= $tcAsset ?>assets/sort.js"></script>
<script defer src="<?= $tcAsset ?>assets/workspace.js"></script>
<script defer src="<?= $tcAsset ?>assets/viewport.js"></script>
<script defer src="<?= $tcAsset ?>assets/team-picker.js"></script>
<script defer src="<?= $tcAsset ?>assets/media-library.js"></script>
<script defer src="<?= $tcAsset ?>assets/resolution.js"></script>
<script defer src="<?= $tcAsset ?>assets/timeline.js"></script>
<script defer src="<?= $tcAsset ?>assets/templates.js"></script>
<script defer src="<?= $tcAsset ?>assets/layout-tools.js"></script>
<script defer src="<?= $tcAsset ?>assets/output-monitor.js"></script>
<script defer src="<?= $tcAsset ?>assets/preview.js"></script>
<script defer src="<?= $tcAsset ?>assets/project-backup.js"></script>
<script defer src="<?= $tcAsset ?>assets/layout-import.js"></script>
<script defer src="<?= $tcAsset ?>assets/keyframes.js"></script>
<script defer src="<?= $tcAsset ?>assets/location.js"></script>
<script defer src="<?= $tcAsset ?>assets/widget-library.js"></script>
<script defer src="<?= $tcAsset ?>assets/designer-tabs.js"></script>
<script defer src="<?= $tcAsset ?>assets/text-studio.js"></script>
<script defer src="<?= $tcAsset ?>assets/editor.js"></script>
