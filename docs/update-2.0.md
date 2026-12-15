# Turtle Clock 2.0

## Update and use

Update or reinstall **Turtle Clock** in FPP Plugin Manager, then open the panel designer. Existing layouts, uploads and consumed score-command records are preserved. The plugin now declares FFmpeg, yt-dlp, DejaVu Extra and Liberation font packages in addition to Pillow and DejaVu Core. No FPP core files or output/channel configurations are edited.

For a PocketBeagle 2, start with **10 fps** in **Panel and clock settings**. Try 20 fps on the desired layout and watch the preview caption's accepted Output rate. The setting is a target: the CPU budget and measured render/transport time can lower it. Existing layouts keep their saved 2 or 5 fps setting until changed. The editor prepares GIFs at a minimum of 5 fps, or at 10/20 fps when selected. Re-upload an original GIF at the higher target to prepare additional frames; raising the playback target cannot reconstruct frames discarded during an earlier upload.

## Sports scenes

Unchecking an automatic-scene league removes its managed scenes immediately in the editor; Save applies that choice to the running clock. User-created and permanently kept scenes remain. Checking it again searches that league and restores today's eligible games. **Create today's game scenes now** explicitly restores eligible games that you deleted; ordinary background discovery continues respecting dismissals.

Games are added on their game day in the clock's time zone, with their start time, then switch to live status. Confirmed finals expire after 24 hours, plus a configured streaming delay. User-created, kept and favorite-team scenes are preserved. A permanent Steelers or Georgia Tech board follows that team automatically: live game, final for 24 hours, then the next announced matchup. When no future matchup has been announced, it shows the selected team's identity and a customizable waiting message.

NFL, college football, NBA, NHL and MLB share per-league score caches. Live boards check on a 15-second schedule; an upstream feed can publish later. These are API snapshots, not a frame-accurate television clock. No clock interpolation or intentional delay is added at zero streaming delay. Schedule-aware checks slow down away from games and finish tracking completed games. Favorites in enabled scenes stay current without opening their editor or pressing Refresh.

## Scoring and winning animations

A scoreboard has **Scoring and winning animations** with built-in sport scenes, team choice, caption font/height/color, separate score/win durations and center/full-board placement. Touchdowns scroll with confetti and a team logo. Football kicks, baseball, hockey, basketball and a trophy win have original procedural graphics. Preview buttons draw only in the browser and never send commands. Touchdowns, kicks, home runs and shot types use official scoring-play details; unavailable detail falls back to a generic score, goal or run. Drawn graphics scale to the widget, including larger panels.

**Edit animation with widgets** opens a mockup of the area between the logos, or the full board. Use up to eight widgets, then Save animation to return to the parent scoreboard. Text accepts `{event}`, `{team}`, `{teamName}` and `{points}`. An image widget's **Use scoring team logo** follows whichever team scored. This animation can also be inherited by an automatically generated game scene. Nested scoreboards, ESPN tickers and commands are excluded from the custom animation canvas. Normal widget transitions, layering, shapes and uploaded images work there. Video is a separate scene widget.

Animations baseline existing scores on startup, deduplicate events, and wait at most 60 seconds for their scene to appear. A win is a separate event and animation. Streaming delay holds score, status/clock snapshots, celebrations and commands together. Events missed during a paused show are baselined when fresh data returns.

## Local and remote FPP commands

Each scoring event, including **Extra point** and **Win**, has its own optional FPP target and action. **Find FPP players** reads FPP's existing MultiSync peer list; it does not scan the network. Enter/select an FPP address and **Load files** to list that player's files. Leave the address blank for the panel player.

| Action | Files / options |
|---|---|
| Sequence | `.fseq` sequence |
| Playlist | Named playlist on the selected player |
| Effect Start | `.eseq`, start channel or overlay model, loop/background/only-if-not-running |
| FSEQ Effect Start | `.fseq`, loop/background/only-if-not-running |

Save with **Enable scoring actions** checked to arm commands. Commands are opt-in on both user and automatic scenes. Duplicating a board or generating a game scene leaves command arming off. A remote command is sent directly to that selected player's public command API; it does not require the panel's playlist switch or replace its clock scene. Local busy policies remain skip, wait up to 60 seconds, or replace. A durable claim precedes each command. Unknown outcomes are consumed and never automatically retried. First snapshots and restarts never replay earlier scores.

## Text, clocks and pictures

The font chooser separates **family**, **style** and **pixel design/native grid**. Installed TTF/OTF fonts are served locally from approved font directories. Built-in pixel families remain available. Saved older font IDs remain valid; missing italic variants fall back safely. Pixel-height sizing, fit, smooth/crisp rendering, per-section font/color/visibility and custom captions apply throughout the text widgets. Score/VS, team labels, game clock/status, start, matchup and league captions are independently controlled. `{value}` inserts current data into a custom caption.

Text animation includes scroll in all four directions, perspective **train toward/away**, fly toward/away, rotations, pop and float. Perspective train projects a scrolling extruded text plane; adjust depth, speed, gap and perspective amount for a small matrix. Use the actual panel preview to choose readable dimensions.

Clock choices now include digital, flip, analog, stacked hour/minute, diagonal split, words, dot digits and a seconds ring. Date, weather and AM/PM captions and section overrides customize the applicable faces. The birthday calendar repeats annual dates locally, optionally includes ages, and supplies a Birthday widget. **Show only on birthdays** makes an entire scene eligible only on birthday dates in the clock's time zone. February 29 is observed on February 28 in non-leap years.

Picture widgets support percentage crop, fit/fill/stretch, flips, position, scale and rotation. **Layer blending, color and picture motion** provides normal/add/screen/multiply/difference/lighten/darken/overlay, opacity, brightness, contrast, hue, saturation, chroma key and up to eight palette colors. Position/scale/rotation can animate between two endpoints. Shape widgets include circle, square, triangle, diamond, star, heart, tree, snowflake and hexagon. Per-widget entry/exit transitions remain independent of the scene.

## Video and load management

Video widgets accept uploaded clips, FPP's Videos files, direct HTTP(S) media, RTSP streams and public YouTube URLs resolved by installed yt-dlp. Non-live clips can loop and start at an offset. A webpage is not usually a direct video source; signed-in/DRM streams are unsupported, and YouTube availability depends on the installed resolver and the source. A small local MP4 is the lowest-load option. Clips are capped at 64 MiB each, twelve uploads and 256 MiB total. Uploads are probed and limited to 1080p; the decoder is capped to a 65,536-pixel output buffer, one decoder and one latest-frame slot. FFmpeg uses one codec/filter thread. The plugin does not route video audio to the show.

Only the active scene renders. One next scene can prepare shortly before a switch, controlled by **Prepare next scene**; zero disables look-ahead. Fonts, fitted logos, static text and picture layers are reused. Other scenes do not animate or decode videos in the background. Shared schedule/score metadata remains lightweight enough to discover games and watch opted-in commands.

The browser stops drawing/loading preview assets when preview is unchecked, off-screen, the page is hidden, or a show pause applies. Video thumbnails refresh at 2 fps while viewed; this is independent of the panel target. Hidden previews do not feed pixel frames to the player. The decoder stops off-scene, on preview expiry and during show pauses.

**Pause background work during shows** defaults on. During a show and the return delay, rendering, look-ahead, decoding, routine weather/sports/logo fetching and new solar refreshes pause. In-flight read-only requests can finish; subsequent requests in a batch stop. A small FPP status check remains so the clock knows when it may return. Countdown deadlines keep their explicit busy policy. Scoring commands baseline fresh scores on resumption, avoiding playback of old touchdowns after a show.

Version 2.0.1 uses a 45% working CPU budget under `CPUQuota=60%` of one core, with `MemoryHigh=96M`, `MemoryMax=160M` and `TasksMax=24`. It does not reserve 20 fps regardless of load. See [performance measurements](performance.md) and [FPP 10.6 compatibility](fpp-10.6.md).

## 2.0.1: animation pacing and frame output

The original 2.0.0 renderer inherited a 15%-of-one-core service ceiling and a 12% pacing budget. It also charged scene preparation to ongoing animation pacing, counted other worker threads as rendering CPU time and sent every frame over HTTP. These restrictions could keep a 10/20 fps target far below its requested rate and make scene changes disturb later frames.

Local RGB output now uses FPP's existing shared overlay buffer when available. Whole frames are published atomically and wait for FPP acknowledgement, without overwriting a pending frame. A short wait preserves subsequent frame deadlines and does not redraw into a busy buffer. A persistent local connection to the same published RGB HTTP endpoint handles unwritable/unsupported buffers, with the normal public API as fallback; no FPP buffer permissions or configuration are changed. Static artwork is reused throughout fades/slides, and the next scene is warmed using its expected display time. Scene preparation is measured separately from steady rendering. Disabled automatic game scenes no longer keep their leagues polling when automatic game management is off.

**Update or Reinstall through FPP Plugin Manager** to regenerate the service unit with the revised CPU limit and resolve `libatomic1`. Settings/layouts are preserved. Set the animation target to 10 or 20 fps and test a moving ticker. **Output performance → Copy performance details** includes separate accepted-output/render rates, render/send/scene-load costs, transport, actual service CPU quota and recent throttling where supported. This is the plugin's frame-update rate, separate from panel scan refresh. An unchanged clock correctly sends fewer updates. The target is not a guarantee for every layout or player; see [performance test scope](performance.md).

## 2.0.2: readable sports captions and footer cells

The built-in field-goal/extra-point animation no longer draws both KICK and the event title in the same position. The late winning animation no longer draws WINNER twice. Captions, sport graphics, logos and team labels have distinct bounded areas, with confetti kept out of the text bands. Long captions wrap into two lines or scroll at a readable minimum height. Font size is bounded by its caption cell. Built-in captions do not inherit the score's outline, shadow or depth. Custom widget animations retain their authored layout.

Footer/team/status font heights now fit their allocated rows, including when a larger requested font meets a small board. The footer checkbox applies to the selected scoreboard. If two transparent scoreboards overlap, the one below can remain visible: an inspector notice identifies the overlap and offers **Select overlapping scoreboard** so it can be edited or deleted through Layers used. No existing layer is automatically deleted or made opaque.

Update through FPP Plugin Manager and reload the designer to load the matching preview renderer. No layout reset is required. Tests cover every built-in event in early/late phases at 128 × 64 and 384 × 192, exact preview/panel caption pixels, footer toggles, and identifying/removing an overlapping scoreboard.
