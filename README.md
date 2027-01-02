# ShellGlow for FPP

<img src="icon.png" width="180" alt="ShellGlow">

A scene-based LED signage designer for **Falcon Player 10.5 and later**, formerly Turtle Clock. Design clocks, live scoreboards, show announcements, animations and digital signs on physical LED panels, virtual matrices and compatible RGB pixel overlays. Built with PocketBeagle v2 in mind.

## Version 3.0.14

On a live NFL or college football scoreboard, the editor shows when ESPN was checked. If the same game information comes back for 30 seconds or more, the editor also shows how long it has been unchanged. A clock can legitimately stop during a timeout or quarter break. A failed request still reports an error.

**Copy performance details** lists each league's last successful check and how long its live football games stayed unchanged across successful checks. The player remembers a recent play ID when a partial game summary omits it at the same score, period and clock.

## Version 3.0.13

ShellGlow checks league scores first. When several slow leagues use up a whole polling interval, game details still get a turn. This keeps play-by-play updates moving without making the player download every game summary at once.

## Version 3.0.12

**Extra stadium weather (Open-Meteo)** is off by default, including on automatic game scenes and older layouts with no saved choice. A scoreboard keeps an explicit on or off setting. Leave it off to use the conditions included in the ESPN feed. Select **Game weather** to show them when available. Local weather widgets use their own settings.

Live scores take priority over game details and team schedules. The editor reuses cached logos, requests at most two logo images at once and skips automatic scenes it already has. **Copy performance details** includes the age of the latest score update, the next check and any league error.

## Version 3.0.11

In a **New Year** countdown, open **Content → New Year ball**. Choose NFL, college football, NBA, NHL or MLB, then search by team, city or abbreviation. Select a team, try **Preview ball drop**, and **Save**. Choose **Crystal ball** to switch back.

The logo sits on the tower on December 31 and drops during the final 60 seconds. To see it during the day, use a holiday card or compact badge with the event icon visible. Keep **Final minute ball drop + midnight fireworks** enabled for the animation. The first logo download needs a connection. While the logo is unavailable, the crystal ball and regular fireworks appear. A team choice alone does not turn on live scores or playback actions.

**Team logo fireworks** is on by default for a selected team. Each rocket starts with a small gold and white flash at its launch point. Sparks form the logo in the available space beside the tower and a larger version alongside the midnight greeting. Small boxes keep regular bursts when there is too little room. Try **Preview fireworks** or uncheck **Team logo fireworks** to keep the team ball with regular bursts.

## Version 3.0.10

- **Fit panel** uses the space above the editing controls. Opening the football samples or timeline and scrolling the page no longer shrink the live preview. The panel keeps its aspect ratio.
- Choose **Wide preview** beside the zoom control to move the side panels below the canvas and keep editing at a larger size. Click it again to restore the side panels. ShellGlow remembers this choice in the browser. Phones already use the full width.
- Preview size does not affect the LED resolution, widget coordinates or playback.

## Version 3.0.9

- Countdown card title and caption rows grow to accommodate fixed text height or a manually chosen row height. The value uses the remaining area. Unmodified layouts keep their existing sizing.
- Text Studio now labels the countdown section's inner width and row height more clearly, starts the adjustment buttons from the visible dimensions when using auto sizing, and shows both the inner and reserved sizes when they differ. **Fit width at current text height** adjusts letter width when a fixed-size line is too wide. Extremely large fixed text can still clip inside the panel.
- The New Year ball drop, fireworks, timer format and static tower are unchanged.

## Version 3.0.8

- New Year's Eve now shows hours and minutes together, for example **5H 25M** or **1H 5M**. Under an hour it displays only minutes, and in the final minute the ball-drop animation shows unpadded seconds (for example **9**, not **09**). The stationary tower and midnight fireworks remain unchanged.

## Version 3.0.7

- On New Year's Eve, the New Year card replaces the emoji with a stationary illuminated crystal ball and tower. No fireworks are drawn before the final-minute animation. Hidden icons remain hidden, and other holiday cards are unchanged.
- The countdown uses a single unit: complete hours (e.g. **5H**), then complete minutes (**25M**), then the unchanged final 60-second ball drop and midnight fireworks. The animation remains exactly as in 3.0.6. With the animation disabled, the timer shows seconds (e.g. **45S**).
- The editor preview and physical panel use the same countdown logic and artwork, automatically for existing New Year widgets.

## Version 3.0.6

- New Year countdowns automatically show total hours, minutes and seconds during the final 24 hours, including existing holiday cards saved in Days mode.
- At 60 seconds remaining, a luminous faceted ball descends a lit tower alongside a large seconds counter. At local midnight, layered animated fireworks surround the greeting and year for 90 seconds. Artwork is generated at native panel resolution without downloading or decoding video.
- Under a New Year countdown’s content settings, use **Final minute ball drop + midnight fireworks**, **Preview ball drop** or **Preview fireworks**. Use the entire panel for the most detailed animation; small boxes automatically simplify. Preview samples do not change the live countdown or start playback. Make sure the countdown scene remains active at midnight. Existing FPP playback priority and the configured time zone are unchanged.

## Version 3.0.5

- Football replays show a completed pass or run before a related penalty. A yellow flag marks enforcement, with separate readable captions for the team, foul, yards, no play, declined or offsetting status, automatic first down when reported and the final confirmed ball spot. A nullified snap is not animated as a real play.
- The bounded drive-summary queue recovers adjacent plays and flags when available, including a late penalty on an already displayed play. Uncertain spots are not animated as guessed yardage. ESPN can still omit or delay events.
- Try **No-play penalty** and **Pass + penalty** under **Preview a play**. Penalty captions use a longer duration when needed, then the usual game stats or timeout return. These editor-only samples never launch a sequence.

## Version 3.0.4

- Enable **Extra stadium weather (Open-Meteo)** on a Game day board to request additional conditions. Choose a game or follow a team. ShellGlow checks the event venue, including neutral sites. It uses the venue's coordinates first and can look up its city with a matching region and country. The inspector shows which location supplied the reading. No stadium entry or home weather setup is needed. A city estimate can differ from the stadium.
- Game day with automatic information shows the location and conditions for four seconds out of twenty when the footer is free. Scenes shorter than twenty seconds use their last 30%, up to four seconds. Plays, halftime and timeouts take priority. Select **Game weather** for a dedicated row or include weather in a rotation. Use **Hide venue weather** to disable the row and outdoor requests. Turning off **Extra stadium weather (Open-Meteo)** keeps the event feed available without an outdoor lookup.
- The background worker uses [Open-Meteo](https://open-meteo.com/) for outdoor conditions. It requests current weather every ten minutes during live games. Within a week of kickoff it checks the forecast for the nearest hour, refreshing hourly. **FCST**, **OUTSIDE** and **STALE** identify forecasts, readings outside an indoor venue and older readings. Final games stop lookups. Templates can use {city}, {temp}, {condition}, {wind}, {humidity}, {rain} and {chance}.
- Select an NFL or college football **Game day** scoreboard with automatic stats and a box at least 96 × 48. Under **Preview a play**, try a pass, punt and return, enforced penalty, interception, touchdown, timeout or game weather. The samples do not start a sequence or change the live score. **Back to live data** exits the sample.
- Returns show a second path from the catch. Interceptions show the team logo when cached and use the team code otherwise. The timeout banner follows the feed until play resumes. A reported second-half receiver takes priority over a **LIKELY** projection from the opening kickoff. With insufficient information, the panel keeps **TBD** or omits an unknown path. The usual 15-second polling interval can miss short plays.
- If a live scoreboard connection times out, the first automatic retry is after 15 seconds. Consecutive timeouts extend this to 30, 60 and 120 seconds. Provider rate limits still apply. The last confirmed live score is marked stale after 90 seconds and expires after ten minutes.

## Version 3.0.3

- **Arrange widgets** below the canvas. Shift-click or Ctrl-click additional widgets, or check them in Layers. The target centers the whole selection. Align centers puts selected items in a row or column. Distribute keeps the outside items fixed and equalizes the gaps between three or more items. Choose **Space across panel** to include both edges with two or more items. Groups move as one.
- **Mirror** reflects the artwork and positions within the selection. **Ctrl+C** and **Ctrl+V** (Cmd on Mac) copy layers between scenes in the same editor. Repeated pastes in one scene offset the copies when space permits. Each copy gets new IDs with playback commands disabled. Text fields keep their usual shortcuts.
- **Rotate** a single widget with any curved corner arrow. Hold Shift for 15° steps, enter degrees beside the toolbar or use the reset arrow. The square handles resize. The whole widget can turn beyond its original box. The panel edges still crop the picture. Existing animation settings rotate within the original box.
- **Preview a play** sits below an NFL or college Game day scoreboard. Select one if there are several. Use automatic stats with the play strip enabled and a box at least 96 × 48. Try a touchback, kick return, field goal, run or halftime receiver without a live game. Use **Back to live data** to exit. These samples stay in the editor and never launch a sequence.
- **Upcoming games** put date, time and channel together above the matchup. Longer network names and extra time zones can use another line. Custom footer text stays in its original cells.

## Version 3.0.2

- **Game day → Game stats → Animate new plays** uses the lower strip of NFL and college football scoreboards for six seconds, then restores down, field position and timeouts. On a board at least 96 × 48, choose automatic information, enable details and leave the live quarters table off. The option starts on for qualifying boards. Custom footers and existing score celebrations remain independent.
- Choose a football play in the preview simulator to see a field goal, touchback, return or run. New play IDs trigger the live strip after the first snapshot. A delayed scoreboard uses delayed plays. The latest available update can skip plays between polls. Paths are illustrations based on reported spots and distances.
- At halftime a named receiver from the feed takes priority. **LIKELY** is a projection from the opening kick. **RECEIVER TBD** means there is insufficient evidence.
- Small scoreboards preserve short team codes and game clocks. Shrinking a layout protects five-pixel labels above a divider.

## Version 3.0.1

- Select a clock, open **Content** and check **Show AM / PM**. The marker follows the digits by default. Click it on the panel or under **Layers** for its own size, font and color. Drag the marker or its resize handle for free placement anywhere on the panel. Choose **Inline** to put it back. Uncheck it to hide it without losing its settings. A custom template containing `{ampm}` already supplies the marker. Remove that token to use the movable one.
- Put the date and temperature above, below or on either side of the clock in **Content** or **Text studio**. Use the date format info button for examples. **Show all controls** opens the inspector sections together.
- Leave at least five pixels for plain lettering. Give thin fonts, effects and longer labels more space. Automatic fitting preserves strokes where possible. Very small or indistinct characters may use a pixel font. Manual cropping and fixed sizes can still cut off text.

## Version 3.0.0

- **ShellGlow** is the new display name. Update the same plugin in place; its GitHub repository, plugin ID, service, storage, and project formats are unchanged.
- **Display model → Refresh** detects enabled panel outputs, virtual matrices and available framebuffer/RGB overlays. The runtime overlay determines the design dimensions. Choose the model in the dropdown. The designer does not edit FPP output configurations.
- Compatible displays are 8–2048 pixels per side, up to 262,144 total pixels; three-channel RGB overlays only. Unsupported or missing saved targets are reported rather than silently replaced. See [display setup and catalog readiness](docs/shellglow-3.0.md).

## Version 2.9.0

Save a **Project backup** before updating. Update in Plugin Manager after the show, then reload the designer. Keep your original font files separately.

- **Match weekdays**. Click the weekday in the preview and open **Text studio**. Expand **Match across scenes**, select the layers, then click **Fit all 7 days at one height**. Check the seven samples. **Apply** changes the selected layers in one undo step. **Save layout** sends the change to the player. Repeat to copy future edits. Color, position and box size are optional. Locked targets are skipped.
- **Set a size**. Enter a text height in pixels to keep it fixed. A smaller box clips the line. Choose **Fit inside box** for automatic sizing or enable **Move and resize → Scale fixed text with box height** for proportional dragging. Click a countdown title, number, caption or icon to select that part. Use **Text parts** for transformed layers.
- **Upload font** accepts individual TTF and OTF files up to 4 MiB each, with 24 faces per controller. The player needs the OpenType Sanitizer package and saves validated fonts locally even if you cancel the edit. Use only fonts licensed for display and delivery to your editor browsers. Upload them again on a replacement player. **Export pixel SVG** saves the displayed frame or section as scalable pixel paths. Keep the widget for live values and editable text.
- **Game stats** opens settings for the selected board. Choose **Use automatic game stats** for Game day with the footer on and automatic information. At 96 × 48 or larger, choose live football possession, timeouts, down and field position or a period table. Final scores can include the winner and a period table. Missing periods show a dash. Additional columns page every four seconds. A custom footer stays in place until you choose **Restore automatic stats**.

## Version 2.8.0

Save a **Project backup** before updating. Update through Plugin Manager when the show is idle and reload the designer.

- Open **Individual text sections** for clock digits, separators and station bands. **Scoreboard labels and game clock** includes the pregame label, score separator, individual possession styles and live team variables. Use a combined template or separate digit settings.
- The preview and player share widget limits, font grids and baseline rules. Small text and emoji keep more detail. Use **Check output preview** to see how the controller rasterizes an OS font.
- **Output performance** retains the latest [scene switch and show pause readings](docs/performance.md#scene-and-pause-history-in-28) without an open browser.
- Clip uploads honor the free-space reserve. Backups can include approved DejaVu recovery files. Review [licenses, provider terms and request limits](docs/licenses-and-services.md) before enabling external feeds.

## Version 2.7.0

Save a project backup before updating. Refresh the designer after updating the plugin. Existing layouts keep their saved scoreboard style. Use **Stacked controls** to return to the previous inspector layout.

- **Sports scoreboard** → **Layout** → **Broadcast** adds a top clock, team period scores and a field marker when the feed identifies the side of the field. At smaller sizes the layout simplifies. The clock estimates up to 15 seconds between reports, then holds. A repeated unchanged reading stops the estimate. A live snapshot over 90 seconds old shows STALE in the status and ticker until it refreshes or expires after ten minutes. Official scores, streaming delays and triggers still use feed data. Open **Text parts** to edit possession, BALL, labels and other sections.
- Use **Include in Play scenes** for weather, a matching game or live play. A fallback scene plays only when nothing else qualifies. Day, night, birthday and enabled settings still apply. **Play scene** lets you hold a board even while waiting. Conditions control the display only. Review scoring actions separately. Weather, picture, video and scoreboard widgets can show a message, a still image or hide if unavailable.
- The designer has separate widget, layer and data tabs. During shows, the optional browser draft uses cached content. Live video and uncached graphics can be absent. **Output FPS** measures frame handoffs to FPP. Static scenes need fewer frames. Check [performance](docs/performance.md) for frame gaps and CPU limits.
- Select weather by city, FPP coordinates or the optional map. Choosing a map point requests a time zone suggestion. Apply a suggested clock zone explicitly. Map tiles come from [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). For optional stadium conditions see Version 3.0.4 above.
- Choose **Resize widgets on model change or import** before changing panels. **Fit proportionally** centers the design. **Keep pixels** clamps widgets to the available space. **Stretch** keeps the previous behavior. The choice is local to this browser. Set **Keep last weather** from 15 to 60 minutes. A ~ marks readings older than 15 minutes.
- **Project backup** packs the layout and distinct referenced uploads into a TAR file. The archive also carries the license and unmodified copies of referenced DejaVu faces matching the reviewed Debian builds. Extract the fonts/ folder for recovery. Import uses the installed copies and never installs a font from an archive. Other OS fonts, shared FPP videos, remote targets and streams remain references. Video uploads check free space throughout the transfer and must fit a ustar entry (under 8 GiB). For large files use the shared FPP video library or a browser with streaming file saves. Keep backups private because they may contain personal information and media URLs. The package includes no player settings outside this plugin. The existing JSON format remains available.

## Version 2.6.6

Long tickers keep the letter spacing through each strip boundary. Italic ink can cross the boundary, and scaled bitmap positions keep their fractional progress along the line. Repeat gaps and scroll speeds stay as configured. This also applies to text spans between sports logos.

## Version 2.6.5

**Output performance** works with **Show preview** off. Choose **Measure 30 seconds** during playback to capture up to nine samples across scene changes. Keep the section visible. **Copy performance details** includes the readings and scene names. Samples stay in this tab until cleared, replaced or reloaded. The measured target comes from the running player even while another rate is being edited. See [checking stutter on a controller](docs/performance.md#checking-stutter-on-a-controller).

The editor skips the score and weather data used to paint a sleeping preview, while retaining scene status and automatic game updates. A selected sports inspector can still read team and game information. Monitoring reads existing counters without rendering, activating output, starting media or saving a layout.

## Version 2.6.4

Natural text sizing keeps fitted clocks, temperatures and scores steady when the number of digits changes, including top and bottom alignment, custom time separators and temperature units. The usual reserved width allows two digits per clock field, three positions for a temperature including its sign and two scores of up to two digits each (three in the NBA). Longer values can still shrink to fit. Legacy and exact sizes keep their existing rules.

Long tickers now seek directly to the visible text. The player crops moving text and pictures to the visible area before blending them into each frame. Speed, repeat spacing and stored artwork are unchanged.

## Version 2.6.3

Open **Start time and venue clock** on a scoreboard with its footer enabled. Start times still use the panel time zone by default. **Venue** uses the stadium time zone when ESPN supplies one. **Both** keeps panel time on top and uses the lower pregame row for the venue date and kickoff. If the venue zone is missing, Both keeps the regular footer and Venue shows **ZONE TBD**.

For a Game day or Stadium layout, select **Venue time** for the stadium clock or **Start at venue** for kickoff. Both work in a rotation. Choose a 12- or 24-hour clock, an optional date and zone, or a custom venue clock such as `LOCAL {hour24}:{minute} {zone}`. The game clock continues to use the game feed.

**Game weather** uses the event's own temperature and condition when supplied. Hide the row, change units, or use `{temp}` and `{condition}` to customize it. **FCST** labels pregame forecasts and **OUTSIDE** identifies outdoor readings for known indoor venues. Missing readings stay blank or use the normal row fallback. With automatic outdoor lookups off, the game feed supplies the available details.

## Version 2.6.2

The scoreboard and sports ticker share searchable, scrollable results. Use **Next** or **Previous** for another 24 teams. Arrow keys move through the list. Enter chooses a team and Escape returns to search. On a scoreboard, the current team stays above the search results. Choose **Any team** to stop following it.

Visible rows use local team logos when available. Missing logos load in batches of up to four for the picker, with the followed team first. An abbreviation remains when an image is unavailable. The picker uses the existing ESPN catalog, pauses with the show and backs off when a download fails.

## Version 2.6.1

Cancel a layout review and choose the same file again without having to browse to a different file. Import stays locked until the review closes.

## Version 2.6.0

Open **Layer blending, color and picture motion → Motion keyframes** to animate a widget, including layers in your own scoring animation. Start with the existing start and end controls, or try **Fly toward viewer**, **Drift away**, **Bounce across**, **Color pulse** or **Turn and settle**. Applying a preset replaces the path. Undo restores the previous one.

1. Pick **Motion time** and decide whether the layer loops. The path starts when the widget appears.
2. Choose a point and use **Add after** to insert a point between it and the next one. Set the time as a percentage of the path. Keep the first and last points at 0% and 100%.
3. Set X and Y offsets, rotation, scale, opacity and tint. A white tint preserves the existing color. **Approach** controls movement into this point. Choose **Hold then jump** for an instant change.
4. **Seek** inspects the point. Replay to watch it move. White markers on the timeline show the first pass. Motion stays inside the widget, so allow room for rotation and zoom.

Each path supports up to 16 points. A non-looping path holds its last pose, then stops requesting frames unless something else is moving. Old start and end settings still work without a path.

## Version 2.5.2

Choose **1:1 pixels** for a preview with one screen pixel per LED. The integer options enlarge each LED without resizing the project. Drag with the middle mouse button or check **Pan** and drag with a finger or mouse. Open **Move and resize** to hide widget boundaries or alignment guides. **Full screen** uses the same preview canvas with the editor hidden. Press Escape or the exit button to return. Narrow screens provide Add, Layers, Preview and Edit shortcuts.

Grouped layers now share a green bar in **Animation timeline**. Move the bar to shift the group, or drag an edge to stretch the members’ timing together. Each widget still has an individual row. A locked member prevents group timing changes. Durations are saved on the widgets, so playback uses the existing scheduler.

## Version 2.5.1

**Import layout** opens a review before new media is written. Check scene, widget and media counts, missing files and font substitutions. Choose replacements or keep the original font selections with temporary fallbacks. A conflicting top-level copy is identified and the saved scene takes precedence. This applies to file imports only.

- **Replace layout** opens the imported project with the clock off. Enabled countdown and score commands stay off unless you explicitly retain them in the review.
- **Merge scenes** adds independent permanent copies scaled to the current panel, combines birthdays, preserves current player settings and leaves imported playback triggers off. The current layout must have room for the copies.
- **Cancel** leaves the editor and library alone. Confirmed imports can be undone before saving. Successful uploads stay in the media library. Save the layout to apply the new scenes.

Existing JSON files are supported up to 32 MiB. Referenced images and prepared GIFs can travel inside the file. Video files and OS fonts still need to be on the destination player. Review stream URLs before sharing a project.

## Version 2.5.0

Open **Try a date, weather or game** under the preview. Pick a time in the panel time zone, a holiday, the next birthday or a countdown finish. Choose weather, scores, period, game clock and timeouts, then **Apply to preview**. You can also try a season opener, intermission, final, empty schedule or missing feed. Samples use example games with the followed team as the visitor where available. Only the selected samples are frozen. Unchanged data sources continue to update.

- Move **Preview time** to hold an animation. Use a scoreboard’s **Preview** buttons to try a score or win.
- Select **Check output preview** to see the browser estimate beside one native frame with the same time and data. For actual output, trust the native frame. Live video can advance between reads.
- Choose **Return to live data** to clear the samples. These controls never save settings, start a sequence or send an FPP command. They do not change a show currently playing.

## Version 2.4.3

**Output performance** shows the 95th percentile and longest gaps over the last five seconds. During continuous animation, compare the render gaps with 50 ms at 20 fps or 100 ms at 10 fps. Output counts changed frames accepted by FPP. A stationary clock can have long output gaps by design.

Large scoreboards now reuse unchanged play data. A queued celebration waits for its scoreboard to appear. Looking ahead or opening the editor no longer starts the animation. The look-ahead worker checks for show takeover between preparation steps.

## Version 2.4.2

Leave **Game selection** on Automatic for year-round team scenes. A matchup found only on the team schedule is rechecked every six hours, even when its start is weeks away. The league feed still handles game-day updates. Confirmed cancellations, postponements and moves to a later local day retire only managed game scenes. An empty or failed feed does not cancel a game.

Choose **Team colors and dated record** for the waiting card. A record, when supplied, includes the date it was retrieved in the clock time zone. Streaming delay hides the undelayed record. Set **Schedule lookup failed** for a different message during a provider outage. The card switches to the next game automatically.

## Version 2.4.1

When a character is missing from an installed font, the panel tries DejaVu Sans for the affected text run. A character missing from both faces becomes a question mark. The editor reports substitutions and lets you retry a failed font download without changing the saved design. Color emoji still use the offline sprites. After installing or replacing fonts on FPP, restart the clock service and reload the editor.

## Version 2.4.0

In a **Sports scoreboard**, choose **Game day** or **Stadium** and enable the information footer. Select **Rotate selected rows** to choose up to eight entries each for Upcoming, Live and Final. Move rows up or down and set the interval from 2 to 60 seconds. On narrow panels, period scores show the latest group first and then cycle through earlier groups. Away is always first. Select a single row to keep it fixed.

Use **Custom message** for a short template like `{awayTeam} {awayScore}-{homeScore} {homeTeam}`. Missing values skip that message. A missing score displays as **?** during play and cannot trigger a celebration or command. Rankings, venue, weather, last plays, timeouts, attendance and stats depend on the provider. Only the optional extra stadium weather setting requests outdoor conditions separately. Rotation follows wall time and uses the same delayed game as the main score.

## Version 2.3.0

Use **Media library → Upload files** or drop a group of pictures, GIFs and clips in the upload area. Each file runs separately. A failed file leaves successful uploads intact. Single uploads still update a selected matching widget. Batch uploads add files to the library.

- **Organize** edits a display name, folder and favorite on the player. Recently used files are local to the browser. FPP Videos are read-only. Selecting several uploads lets you move them into one folder or delete unused files with confirmation. Each removal checks the saved layout again.
- **Replace in scenes** redirects uses of the chosen file in the open layout, including backgrounds and custom score animations. Review before saving. Undo reverses the layout change. The original upload stays in the library.
- New GIFs and larger images get a cached thumbnail at upload. Existing assets without a thumbnail keep their original previews. Video dimensions and duration come from probing new uploads. Click to preview a local video with the clock stopped. The silent preview shares the decoder, runs at 2 fps for at most 30 seconds and sleeps during shows. The browser can retain up to eight small video thumbnails while the page is open.

## Version 2.2.2

Select multiple layers with their checkboxes or Shift-click in the preview. Under **Select, group and copy**, group them to keep the selection together, or copy and paste into another scene. The copy gets fresh IDs, with playback commands cleared. **Save widget** saves the selection as a reusable template. The original layers retain their draw order and blending.

Drag a member, use the arrow keys or resize the selection with its outer handles. Locked members protect the whole selection. **Move and resize** offers grid steps, snapping guides, aspect lock and centered resizing. Set a numeric property to edit just the active member. Double-click a text widget to edit its content.

## Version 2.2.1

Choose **Custom text → Text animation → Move a text block**. Try **Enter from left and hold at center**, or set a path, speed or duration, pauses and repeat mode. The widget clips the travel area. For a 128 × 64 sign, try a 56 × 16 block inside a full-panel widget. Whole-message mode reuses a text image during travel. You can also show one word at a time or arrange short labels vertically. Train and fly animations remain separate choices.

## Version 2.2.0

- Select a text layer and open **Text layout and wrapping** to change character width, letter gaps and word spacing. Choose whole-pixel multiples to keep bitmap strokes even. Natural letter proportions keep a stable baseline. Custom letter spacing positions letters separately, so leave tracking at zero for normal OS font kerning.
- Under **Colors and appearance**, try a beveled outline with clear letter holes on small signs. **Individual text sections** can customize rendering, size, outlines and shadows. Clear **Customize this section** to inherit the widget's defaults again.
- Enter weekday and month names in calendar order separated by a vertical bar. A weekday strip can start on any day, horizontally or vertically. Use **Insert variable** to combine live values with a message. For example, use `{weekdayShort} {month2}/{day2} · {hour24}:{minute}` or `{location} {temp} · {wind}`. Unit labels only change wording. Set the units under weather settings to change the measurements.
- Edit countdown captions and day labels, the birthday line, or an inline radio sign. Try `{name} turns {age}` on a birthday line and `{label} {station} {band}` on a radio sign. A missing birth year leaves the age blank. Dynamic values are inserted once and never executed.

## Version 2.1.0

[How to use the new designer](docs/update-2.1.md) · [Native sample frames](docs/panel-examples.svg) · [Development checklist](docs/development-roadmap.md) · [Test log and open issues](docs/development-log.md)

- Find widgets, layers, fonts and teams by name. The front layer appears first. Hide or lock layers, resize them on the canvas and adjust their timing on the visual timeline.
- Choose natural text metrics, wrap multi-line labels, edit individual text parts and keep ticker letters the same size when adding effects.
- Move a smaller image across the panel independently of GIF timing. Browse media visually, check available FPP storage and reuse visual templates.
- Keep a team visible between games. Use a game-day, compact, stadium or classic board. The information row follows the game and shows only available data.

Use **Update** in FPP Plugin Manager, then reload the editor. Keep a backup of your layout and plugin data. Existing widgets retain their original text metrics and classic scoreboards. Choose Natural or Game day to opt in.

### Included 2.0 updates

Scoring and winning animations draw each caption once, with separate caption, sport-art and team-label areas. Long captions wrap or scroll at a readable size; oversized footer fonts fit their rows. Overlapping scoreboards are identified in the inspector so transparent layers do not disguise a second score/footer.

Version 2.0.1 fixes low animation rates and stalls around scene changes: local shared-buffer output, reusable transition artwork, steady frame deadlines and separate scene-load timing. The preview now shows accepted **Output fps**, with expandable render/send/load/CPU diagnostics. **Update or Reinstall in FPP Plugin Manager** so the service receives the revised CPU limit and dependencies; saved layouts remain. See [performance details and test scope](docs/performance.md).

[What changed and how to use it](docs/update-2.0.md): game-scene restoration, installed OS font family/style controls, perspective train text, scoring and winning animations, a custom widget-animation canvas, local/remote FPP commands, birthday calendar, clock faces, layer color/blending, shapes and video/RTSP/YouTube widgets.

The active scene renders on demand, one next scene can prepare near a switch, and hidden previews and show pauses sleep. Animation targets are 2, 5, 10 or 20 fps with adaptive pacing under bounded CPU/memory limits. See the [FPP 10.6 compatibility review](docs/fpp-10.6.md).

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

If FPP will not accept an unlisted URL, set **User Interface Level → Developer** in FPP Settings, then return to Plugin Manager. Install **ShellGlow** and follow any restart prompt FPP presents. The repository must be public for an unauthenticated URL install. Public catalog inclusion requires FPP maintainer approval; until listed, use the URL above. See the [catalog readiness checklist and compatibility evidence](docs/shellglow-3.0.md).

Open **Status/Control → ShellGlow**. Installation starts the small control service; **the panel clock and weather both start off**.

## First use

1. Choose your panel's overlay model. The plugin reads FPP's panel configuration and live overlay names and dimensions. The pictured 2 × 2 arrangement of 64 × 32 panels is **128 × 64 pixels**, normally called **LED Panels**.
2. Choose a starter layout, or add widgets. Move and resize each widget in the preview; its inspector also accepts exact pixel coordinates and dimensions. Use arrow keys to nudge a selected widget, or Shift + arrow for ten pixels.
3. Set each widget's font, text height, alignment, text color, optional outline/shadow and widget background; extra colors appear only when used. **Text height 0** fits text into the widget. Changing the box size also resizes fitted text. Lock a widget when finished positioning it.
4. Click **Save layout**, then **Start clock**. The renderer runs independently after the editor/browser closes. A compact clock panel appears on FPP's main Status page in Player and Remote modes while enabled, with an editor link and Stop button.
5. Optional: enable weather, find a city/postal code or enter coordinates, save, and refresh. No weather API key is required for the Open-Meteo noncommercial service used here.

If no overlay appears, open FPP's **Pixel Overlay Models**, enable **Create Overlays Automatically From Outputs**, save, and restart FPP if requested. Refresh panel detection in the clock editor. Panel wiring, physical rotations and hardware brightness remain controlled in FPP's Panels tab.

Version 1.0.3 reads the actual Panels configuration (`channeloutputs.json`)
through FPP's public APIs. Earlier versions incorrectly looked in Other Outputs
(`co-other`), causing a 404 warning on panel-only players even when the live
overlay was detected correctly. Save your current layout before updating.

## Scenes and day/night playback

Your existing design becomes **Scene 1** automatically. Tabs above the preview
select the scene to edit without changing what is playing on the panels. Use
**Add scene**, **Duplicate scene**, or **Delete scene**; Undo restores a deletion.
Each scene has its own widgets, background, brightness, enabled checkbox and
**Duration (seconds)**. Drag tab grips to change playback order.

- **Play scene** saves and holds the selected enabled scene until another play
  command or Stop. Its cycle duration and day/night tags do not limit manual play.
- **Play scenes** saves and cycles enabled scenes in tab order, honoring each
  scene's duration. One enabled scene is held continuously.
- Enable **Use day/night scene cycles** to filter the cycle to scenes checked
  **Day** or **Night** for the current period. Several scenes can belong to
  either group; check both to include a scene in both cycles. Unchecked scenes
  remain saved but are excluded from automatic playback.
- Choose Dawn/Sunrise for day and Dusk/Sunset for night, with optional minute
  offsets, or specify clock times. Solar times use **FPP's Latitude/Longitude**,
  **FPP's system time zone**, and the same calculation as FPP 10.5's scheduler.
  Set the player location in FPP Settings and press **Refresh FPP solar times**.
  The widget display time zone can differ; it does not change solar scheduling.
- At a day/night transition, cycling begins with the first eligible scene in
  saved order. If location is unavailable or the current group is empty, the
  clock releases the panels and reports why it is waiting. Polar dates use
  the scheduler's conventional 08:00/20:00 fallback, reported in the editor.
- **Follow playback in preview** follows the current panel scene. Clicking a
  scene tab or editing stops following; the preview checkbox still stops all
  browser rendering and asset loads. The Status card reports the current scene.

Durations count visible time, freezing while a show, Remote sequence, test or
another overlay owns the panel, including the configured return delay. Only
one scene renders at a time, and lightweight editor polling omits the full
scene collection. Up to 80 total scenes (at most 64 automatic games)
and 320 widgets total are allowed,
with 40 widgets and four moving widgets per scene; service resource limits
remain in place. Disabling a scene pauses its countdown actions. Enabled-scene
countdown actions are checked even while another scene is displayed, retaining
one-shot records across scene switches. Copies receive fresh widget IDs and
have playback actions off until explicitly armed. Export/import includes the
whole scene collection and all referenced images.

## Widgets, fonts and styles

Every widget has an independently resizable box. Layers can be selected, reordered with their drag grips, duplicated or deleted; undo/redo and JSON layout import/export are included.

| Widgets | Options |
| --- | --- |
| Clock/time | 12/24-hour, optional seconds; digital, flip, analog, stacked, diagonal, words, dots and ring; date/weather captions |
| Weekday / weekday strip | Today only or all seven days; full or abbreviated names; active/inactive colors |
| Date | MM/DD, DD/MM, YYYY-MM-DD or MON DD |
| Weather | Temperature, condition text, icon, humidity and wind |
| Countdown | Christmas, New Year, Halloween or custom date; card/badge/classic; icons, calendar days, annual display and optional one-shot action |
| Text | Custom wording and live value templates |
| Tune To | Editable label, station/frequency and band; stacked or inline; independent label/accent color |
| Sports scoreboard | Two teams/logos, score/status, start/matchup; optional scoring sequences/playlists and streaming delay |
| Scrolling ticker | Custom show text/templates or ESPN scores; NFL/college football/NBA/NHL/MLB; favorites and live games; direction, gap, speed |
| Image | Uploaded PNG/JPEG/WebP or animated GIF, normalized locally; resize, fit/crop/stretch, opacity and layer position |
| Marquee border | Chase, blink or solid; one to six custom colors; bulb length/gap, border thickness and speed |
| Video / stream | Uploaded or FPP clips, direct HTTP(S), RTSP and public YouTube; optional non-live looping; one on-demand decoder |
| Shape | Circle, square, triangle, diamond, star, heart, tree, snowflake and hexagon |
| Birthday | Local annual calendar, optional ages, editable greeting and birthday-only scenes |
| Dividers/borders | Resizable lines and outlined rectangles |

Choose a **font family**, then its **style** or **pixel design/native grid**. Built-ins include Classic Pixel, Compact Pixel, Bold Pixel, Dot Matrix and Seven Segment. Pixel grid variants stay grouped rather than repeating the family list. Installed DejaVu and Liberation typefaces provide regular/bold/italic/bold italic, with other valid installed TTF/OTF families discovered locally. Nothing is fetched from a font CDN and Windows-only fonts are not required. Original layout font IDs remain valid; unavailable installed faces fall back safely. Large canvases support up to 262,144 pixels.

**Font style chooses the shape; Text sizing and Text height choose the size.**

| Text sizing | Behavior |
| --- | --- |
| Fit inside box | Fits available height and shrinks a fixed label to fit the width. A ticker keeps scrolling at its available height. Existing layouts keep this behavior. |
| Exact pixel height | Uses Text height, even if the box is smaller. Overflow is clipped. A height of 0 uses the box height. |
| Native font size | Uses the bitmap's native capital height, such as 7, 10 or 15 pixels. Scalable typefaces use Text height, or 12 pixels if 0. Overflow is clipped. |

Text height supports up to 2048 pixels (512 for tickers). A larger font's source
grid adds detail when enlarged. Fit mode can use a readable smaller grid in a
short box instead of deleting important strokes. New Custom Text widgets start
at native font size; existing widgets retain their saved sizing. Dot Matrix has
deliberate gaps between dots. Seven Segment suits numbers and uses a small pixel
fallback for unsupported letters.

**3D text depth** extrudes letters with a separate side color and four depth
directions. Combine it with optional outline/shadow. **Text animation** offers
Pop/grow, Float and Tilt/rock, with a cycle time and amount. These create a 3D
text appearance on the matrix, without a browser or 3D engine on the player.
Depth/outline/shadow use room inside the widget. Exact/Native sizing keeps its
chosen height and clips at the widget edge; enlarge the box to leave space.
Motion affects the text, keeping a widget's background stationary. Animated
text shares the four-moving-widgets-per-scene limit and the global 2/5/10/20 fps target.
Show playback, Remote/MultiSync and the return delay keep priority.

On desktop, the scene controls sit above the three editor columns. Expand
**Add a widget** for search and categories. Starter layouts are in **Templates**.
Collapse them for more room in **Layers used**. The front layer is first. This browser remembers the
menu choice. Layer grips still reorder by dragging or arrow keys, including
auto-scroll near the list's edges. Hover a shortened layer name to read it.

The live preview fits below FPP's fixed header and remains beside the editor
while the left list and right **Widget settings** scroll independently. The
settings panel has extra space after its final controls. Selecting a different
widget returns settings to the top. On smaller screens the columns stack and
the layer list has its own bounded scroll area. These layout controls run only
in the browser and do not change panel playback or rendering.

Text motion also supports **Scroll left/right/up/down**, with pixels-per-second
speed and a loop gap, plus **Horizontal flip**, **Vertical flip** and **Spin**.
These work with flat or extruded 3D text. For text that grows toward the viewer
and then holds, use the **3D fly / grow In transition** with Text animation None.

Each widget has its own **Widget transitions** section:

| Setting | Behavior |
| --- | --- |
| In transition / In time | Entrance effect and seconds when the widget starts. |
| Out transition / Out time | Exit effect and seconds before the widget's display window ends. |
| Start delay | Wait this many visible scene seconds before showing this widget. |
| Display time | Total visible window including In and Out. 0 follows the scene; a held scene stays on. |
| Transition pacing | Smooth easing or constant linear progress. |

Choices are Fade, directional Slide/Wipe, Zoom, 3D Fly/grow, horizontal/vertical
Flip, Spin/grow, Blinds, Dissolve, Circle/iris and Clock wipe. **None** leaves that
widget steady. Transitions include only that widget and its own background.
Keep weather/temperature at None in each scene, and put a Fly entrance on the
title and Fade exit on the ticker. There is no whole-scene fade or intermediate
panel clear. Matching steady widgets stay visible through the scene switch.

For example, in a 15-second cycling scene, a title with In 2 seconds and Out
1 second enters from 0–2, stays visible until 14, then exits from 14–15. If it has
Start delay 3 and Display time 7, its window is 3–10 and its exit ends at 10.
Short windows proportionately shorten overlapping In/Out times. A time of 0
disables that transition. Times accept tenths of a second, up to 120 seconds
per transition. A single held scene does not fade away unless Display time is
set. A manual scene change/Stop or an FPP show interrupts immediately.

Scene age counts time actually displayed, including in held mode. Shows and the
return delay freeze the scene/widget timeline. Cycles restart each entrance;
**Play scene** restarts the chosen scene's entrances. Tickers and GIFs use this
same visible timeline. Control/status checks remain once per second. Only active
transitions animate at the selected 2/5/10/20 fps target; finished static widgets are cached.
Temporary entrances/exits do not consume the four recurring-moving-widget slots.

Use **Replay scene preview** to test the selected scene's entrances and exits.
Drag **Preview time** to pause at a specific point. Replay resumes the local
loop; **Follow scene playback** uses the actual panel timeline instead. Neither
scrubbing nor replay enables the clock or changes its panel scene. **Check output
preview** renders the same chosen time using the native renderer. Preview off or
a hidden page stops animation and new asset loads.

Version 1.3.1 removes the excessive blank margins and scale rounding that made
larger fonts look shorter. Bold Pixel now has a complete nine-row alphabet as
well as nine-row digits. Pixel 8 × 8 uses the clean uppercase LED alphabet;
the other larger faces include lowercase letters and descenders. The source
dimensions are maximum glyph widths and capital heights, with descenders
preserved separately. Inspect the preview after updating: repaired fonts can
occupy more of their existing widget. Set an explicit Text height or resize the
box, then save when satisfied. All existing font choices and layout IDs remain
valid. Fonts are rebuilt only during development, never on the player.
Pixel and emoji enlargement uses pixel-center sampling in both renderers,
including awkward scale ratios on long tickers. Sans Serif, Monospace and Serif now default to **Crisp pixels**, removing gray
antialiased fringes on small LED displays. Choose **Smooth edges** if preferred.
Below eight pixels, crisp text uses the readable small pixel alphabet. Their
height control uses visible letter height and works without enlarging the box.
Browser and Pillow outline-font rasterization can still differ slightly; use
**Check output preview** to inspect the native result.

![The same 21-pixel ticker before and after the font fixes](docs/panel-designer-fonts.png)

Starters replace only the selected scene. Starter layouts: **Bank wall clock, Modern weather, Flip clock, Analog clock, Christmas countdown, New Year countdown, Halloween countdown and Blank canvas**. Starters scale to your selected model. Imported layouts are validated before preview and remain unapplied until saved.

Text templates: `{time}`, `{date}`, `{weekday}`, `{temp}`, `{weather}`, `{humidity}`, `{wind}` and `{ampm}`.

## Emoji in text and tickers

Paste emoji from the **Windows emoji picker (Win + .)** directly into a ticker,
custom text, Tune To label or countdown's text at zero. For example:

```text
TUNE TO 89.3 FM ⛄ SHOW STARTS AT 6 PM 🎄
```

Snowmen **☃️ / ⛄**, Christmas trees **🎄**, evergreen trees **🌲**, snowflakes,
flags, skin tones and joined emoji work alongside all eighteen text fonts. The
plugin includes **3,953 Unicode Emoji 17.0 icons** rasterized from open Noto
artwork, so it does not depend on Windows fonts being installed on FPP. The
artwork differs from Microsoft's Windows artwork. Symbols newer than the
bundled set may still be unavailable.

Emoji retain their own colors; the widget's text color still controls the
letters. Resize the ticker or text box as usual. **12 pixels or taller** gives
small emoji more detail; a very short LED ticker has fewer pixels to show them.
A custom-text widget containing only an emoji can also act as a resizable icon.

The player reads only small local image sheets as needed, with bounded sheet,
source-sprite and text-strip caches. The preview uses the same artwork and loads
only sheets needed by the editor's text while **Show preview** is on. Nothing
is fetched from an emoji website, and no emoji font or conversion program runs
on the Beagle. The prebuilt pack adds about **6.2 MiB** to the installed plugin.
Original Unicode is preserved through save, export and import.

Artwork/font attribution and licenses are in `assets/emoji/NOTICE.md`,
`NOTO_LICENSE.txt` and `UNICODE_LICENSE.txt`. `tools/build_emoji.py` is a
reproducible development-only generator using pinned sources; it never runs
on the installed player.

## Preview and PocketBeagle load

**Show preview** is a checkbox, remembered in this browser. Unchecking it stops preview drawing, hides the preview and disables renderer-preview requests. Hiding the browser tab also stops editor preview and status refreshes. The main FPP Status panel never renders a preview or downloads fonts.

The live editor preview runs in **your browser**, without sending frames to the Beagle. **Check output preview** requests just one PNG from the background renderer using the current editor layout; it does not change the panels. The live preview approximates browser/DejaVu rasterization, while this one-frame output preview is the actual panel renderer. Sample weather affects only the browser preview and is labeled.

Runtime design:

- Still layouts use at most **one frame per second**, with unchanged-frame suppression. A normal clock without seconds typically sends only one frame each minute. Moving tickers and marquees use **2, 5, 10 or 20 fps targets**, selectable in Panel and clock settings, with at most four moving widgets. **2 fps is the default** to favor lighter player load. Static content between moving layers is cached so layer order is preserved. Prefer 2 fps for lighter load; scrolling is visibly stepped at this rate.
- Clock canvas is 128 × 64 by default. Video decoding runs only for selected media. The player needs no browser process or per-pixel API requests.
- Polls FPP playback once per second while enabled and only the selected overlay model every two seconds. A stopped clock makes no playback/model polls.
- Weather requests run off the rendering thread every **ten minutes** while enabled. Failed requests back off; cached readings disappear after an hour.
- Low scheduling priority, **CPUQuota=60% of one CPU**, with a 45% working budget, MemoryHigh=96 MiB and MemoryMax=160 MiB. These are service limits, not claims about measured PocketBeagle consumption.
- Layouts and trigger outcomes are written only when changed; no per-second SD-card state file writes. Short-lived ownership state is kept in `/run`.

Development-host reference only: the 128 × 64 bank starter rendered in approximately **1.3 ms per frame**; a cached color-emoji ticker plus marquee composited in about **0.4 ms per frame**. The standalone reference process peaked around **25 MiB RSS**. PocketBeagle v2 hardware measurements remain to be made. Prefer pixel fonts, no seconds, and no unnecessary widgets for the lightest layout.

## Tune To, tickers, images and borders

Add **Tune To station**, enter a label (for example TUNE TO), frequency (89.3) and band (FM). Choose stacked or inline layout, then resize it like any other widget. To keep it visible during show playback, clear **Pause during sequences...** for this clock layout when you intend to cover the selected model.

Add **Scrolling ticker** for custom light-show information (up to 6,000 characters), with speed, direction and gap controls. For sports choose **ESPN scores** and enable NFL, college football, NBA, NHL or MLB. Select favorites when the team list loads. **Include all currently live games** adds live matchups alongside those favorites; individual live-game checkboxes let you pin a particular matchup. The union is deduplicated. With no filters all games in the selected leagues are shown. With Include live alone, only live games appear. Explicitly picked games can remain visible at final; automatic live entries disappear when complete. College team lists are searchable. Custom text can precede the scores. Turn on **Show team logos beside names** and choose full team names or abbreviations to scroll local team logos with each score. Existing layouts retain their original text-only style until this is enabled.

Choosing ESPN requests score data for the editor even while the clock is off or another scene plays. Last update, next check and fetch errors are shown under the game choices. **Refresh ESPN scores** uses the current editor choices, including unsaved ones; repeated manual refreshes are limited to one per ten seconds. Neither editor requests nor previews enable scoring playback.

Add **Sports scoreboard** for two team cards with optional logos, a large score, live/final status and a start-date/matchup footer. Abbreviations suit a 128 × 64 display; full names suit larger panels. Choose a league, search the automatically loaded team list and follow one team, or pin a game. For a permanent Steelers or other favorite-team board, choose **Follow team** and leave **Game selection → Automatic**. It shows live play, that team’s final for 24 hours after the game ends, then the next scheduled matchup/start time. A specifically selected game stays pinned until you change it. Team next-game and schedule lookups supplement the league scoreboard, including when ESPN’s nextEvent still points at an old final. Logos download only from ESPN's team-logo paths, are normalized to local PNGs, and fall back to abbreviations offline. They cache for seven days with a 256-file limit.

**Score / VS font, height, color and alignment** affect the large score only. Open **Scoreboard labels and game clock** and select Team labels, Game status / clock, Start date / time, Matchup or League / game phase. Each section has its own font, pixel height, color, alignment and Show checkbox. Auto sizing keeps small-panel captions at least seven pixels high; full team names use abbreviations when they cannot fit readably, and other long captions shorten. An explicit height remains fixed and clips at its cell rather than overlapping another section. Hidden footer sections release space for the remaining text. Pregame status reads Upcoming; the start date/time has its own row. Live football/basketball/hockey uses a compact period and ESPN's reported clock; baseball retains its inning status.

Open **Live-game scenes** above the preview to select leagues and a duration. Enable **Automatically manage today’s game scenes while the clock is on**, save and start the clock. Scheduled games appear on their game day in the clock’s configured time zone, showing the start time before kickoff and tracking play once live. Games after midnight UTC still appear on the correct local day. The **Create today’s game scenes now** button is an optional immediate editor request; save to apply those additions. Automatic management uses shared ESPN data without requiring an existing sports widget or an open editor. Use Play scenes to cycle; adding games preserves the current playback mode. A scoreboard in the selected scene supplies styling when present. New boards pin the exact game, with scoring playback and streaming delay off.

Automatic game scenes remain through the final, then are removed **24 hours after completion**, plus any configured streaming delay. ESPN’s final last-play time is used when available; otherwise the first observed final supplies a stable deadline. The timer persists across restarts and midnight. **User-created scenes are never automatically deleted.** Check **Keep scene permanently** to retain a generated game; switching it to Follow team / Automatic also makes it permanent. A copied scene is a user scene. Styling or disabling a generated scene does not stop its normal final cleanup.

Existing game scenes are skipped, including disabled ones or manually pinned scoreboards. Deleting a generated scene dismisses that game during automatic checks. **Create today’s game scenes now** explicitly restores eligible dismissed games. Unchecking a league removes only its managed scenes. Rechecking searches that league again. Save to apply changes. There is room for **80 total scenes including up to 64 automatic game scenes**. The **320 widgets / 448 KiB layout** limits still apply. The browser receives additions and expiry without replacing unsaved user edits. An expired scene currently being edited stays reviewable until Save, with a Keep option; Save applies the same cleanup as the player. If the last scene expires, a simple waiting clock remains. Auto creation stops while the clock is off; known final cleanup still runs locally.

**Scoring sequences and playlists** are off initially. Select a followed team or specific game, configure event targets, then enable. Football offers touchdown, field goal, extra point, safety, general score and win; NBA offers two/three-pointer, free throw, general score and win; NHL offers goal and win; MLB offers run, home run and win. Specific event targets override the general score target; MLB home runs fall back to the Run target when no separate home-run target is set. A configured Win takes priority when a final score and win arrive together, unless the idle queue policy is chosen to play both. Official event details determine event types; touchdown/home-run/shot types are never guessed from a point delta. Events already present when monitoring starts or restarts form a baseline and do not play. Events are durably consumed before a command, and uncertain command outcomes never retry. Actions watch eligible playback scenes, including other scenes in a cycle; merely opening an editor tab does not arm it. A copied widget/scene has actions off. Up to eight scoreboards can have actions enabled across all scenes.

Choose how scoring handles busy FPP playback: **Skip** preserves the current show, **Wait for idle** keeps a bounded queue for up to 60 seconds, and **Replace** explicitly interrupts current playback. Only one command starts per control check; queued scoring actions are not replayed after a restart. Show/MultiSync playback still takes priority over clock overlay output, and the existing return delay applies afterward.

Enable **I watch on a streaming service** on a scoreboard and set **Streaming delay (seconds)** from 0–600. Save the layout. The default is zero added delay. The game clock uses ESPN’s latest reported clock; its normal freshness is limited by ESPN and the polling interval. With a nonzero delay, new game clock/status/score changes and their scoring actions wait together in a local buffer; the starting score forms a baseline. This does not change shared ESPN polling. Up to eight boards can use delay; restarting or changing the watched team/game/delay establishes a fresh baseline. Polling/ESPN latency is additional to this adjustable delay.

ESPN requests are shared per league across all enabled scenes, including scenes in the background. The editor updates automatically; Refresh is an optional retry. Live and near-kickoff scoreboard scenes check every **15 seconds**; ticker-only leagues check every **30 seconds**. Actual freshness also depends on ESPN. Individual live scoring details check every 15 seconds when armed and stop at final. Each league keeps its own deadline, so football activity cannot postpone hockey discovery.

Automatic game-day discovery refreshes on the local date changing, and at most every **15 minutes** when a future game is known, or every **five minutes** without one. Known kickoff times bring checks forward. Other idle leagues wait until near kickoff or up to six hours; successful team schedule lookups cache for six hours and team lists for seven days. Failed sources retry after two minutes. A stopped clock makes no automatic sports requests; opening a sports widget or explicitly refreshing can fetch preview data. Live snapshots expire after ten minutes of unavailability. Final finish times persist, allowing 24-hour cleanup even when an old game disappears from the daily scoreboard. Sports history is bounded to 200 games and 256 finish records per league; decoded logo and rendering caches retain their existing limits. ESPN’s public endpoint can change; this plugin is not affiliated with ESPN.

Open **Media library** and upload PNG, JPEG or WebP artwork. The browser reduces it to at most 65,536 pixels (max edge 1024); the player validates and normalizes it to PNG, strips metadata and stores it locally. There are no remote image URLs. Choose an image in Panel and clock settings to cover the entire display, with background color underneath, or add an Image widget. Place text and clocks above images under **Layers used**. Cover crops, Contain fits with transparent space, and Stretch fills the box. Still images and GIFs use the same filtered reduction in the preview and player, keeping small drawings smooth instead of point-sampling away their detail. Enlargement retains the existing pixel edges. Opacity can blend the image over the selected background. Storage is checked before writes and a configurable free-space reserve protects FPP. Export includes referenced images and import sends them individually, keeping large bundles out of the control socket.

Add **Marquee border** and resize it around the display or an individual widget. Select it by its edges; the center lets clicks reach widgets inside, even while the marquee is selected. Alt-click cycles through overlapping widgets. Drag layer grips to change draw order; grip arrow keys are available for keyboard use. Choose chasing bulbs, blinking bulbs or a solid multicolor frame, then set colors, thickness, bulb length/gap and speed. Put it later in the layer list to appear above a background image. Prefer one moving ticker/border and 2 fps for the lightest animated layout.

**Animated GIFs:** upload your fireworks GIF under **Media library**,
then select **Use as background** for the New Year scene. Keep the clock and
countdown as later widget layers. A GIF can also be used in any **Image** widget
and moved, resized, fitted, cropped or dimmed like a still image.

GIF uploads up to **8 MiB** are prepared once by one background worker.
**GIF resizing → Panel pixels · xLights style** is the default: a large source
is resized directly for the matrix, retaining its full horizontal and vertical
pixel detail. Filtered edge colors are stored losslessly when the encoded-size
cap allows it. This avoids dark/blocky trails caused by preparing a square GIF
at 64x64 and then stretching it across a 128x64 display. **Bright trails** is an
optional stronger treatment for fine light effects; **Smooth** keeps the source
proportions. The choice applies to new uploads. **Re-upload the original GIF**
to replace an older prepared image; already lost detail cannot be recovered by
reinstalling alone. The
normal FPP HTTP page works; no external GIF service or browser codec feature
is needed. Native playback and preview use the same local frame sheet. Set
**Animation rate → 5, 10 or 20 fps** for smoother prepared fireworks, or retain **2 fps** for a
lighter load. Fast GIFs play more slowly at the selected cap; long pauses are
preserved. Animation loops while the scene is displayed and restarts when the
scene changes. Show playback and the return delay still hide the whole clock.

Preparation limits each GIF to **100 frames**, **20 seconds**, and a
**1,048,576-pixel** shared sheet; larger clips are resized or shortened. Source
GIFs must fit 2048 pixels per side/2,097,152 total pixels; source decoding is
bounded to 500 frames/64 million pixels. Original GIF bytes are temporary and
removed after preparation. Saved media no longer has separate image and GIF count quotas. Animated backgrounds and GIF widgets count toward the
four-moving-layer limit per scene. Only the current scene animates; playback
caches at most four decoded sheets and sixteen fitted images, retaining the
service CPU/memory limits. Export/import includes the frames and timing.

**Show preview** also stops all ticker/marquee/GIF preview animation and prevents new preview image/font loads when unchecked. It controls the browser preview; running panel animations continue until the clock is stopped. Moving text is split into bounded cached chunks so long scoreboards still scroll in full at large font sizes (ticker glyph height up to 512). A changed layout must be saved to change the physical panels.

## Holiday countdown cards

Add a **Countdown** widget and choose **Holiday / event → Christmas, New Year
or Halloween**. Each preset supplies the next holiday date in your chosen time
zone, a matching tree/fireworks/pumpkin icon, colors and a greeting at zero.
Christmas, New Year and Halloween starter layouts also include a small clock
and date below the card.

**Holiday card** places the holiday name above a large number, with **DAYS TO
GO** underneath and an icon beside it. **Compact badge** uses two lines for a
shorter space. **Classic timer** retains the original plain timer. All parts
scale with the widget. Around 100 × 32 pixels or larger suits a card; larger
panels can use larger boxes. Set the number font/height, title/caption font,
number color, title color and background in Widget settings.

Choose **Holiday / event icon**, **Current month's icon**, **Custom emoji** or
**No icon**. Monthly icons change with the current month in the clock's time
zone. A custom date can have its own event title and icon, too. The artwork uses
the existing bundled offline emoji; these cards add no network feed or package.

**Calendar dates** makes December 12 to December 25 read **13 DAYS TO GO**, even
late in the evening. **Complete 24-hour periods** retains the older duration
count. The four timer formats remain available. The default yearly display
shows its greeting for the holiday, then counts toward next year's date from
the following day. Clear **Repeat every year (display only)** to set a fixed
date and time. Existing layouts remain classic timers unless you change them.

![Christmas, New Year and Halloween countdown cards](docs/panel-designer-holidays.png)

Yearly rollover affects the display only. Enabling a sequence/playlist action
disables yearly rollover and exposes the fixed target date/time. Review that
date, choose the sequence/playlist and save to arm one playback attempt. Changing
the card's title, icon, font or color does not rearm an already completed action.
Days-only cards use cached rendering and update at the target second without
redrawing every second. Preview Off and the service resource limits still apply.

## Playback and countdown actions

By default the clock releases its overlay during sequences, playlists, media, testing or bridge input, then returns after FPP stays idle for the configured return delay. It waits for other active overlays instead of stopping another plugin's effects. Turn off “Pause during playback” only when you intend the clock to cover the selected model during playback.

**Return delay (seconds)** is in **Panel and clock settings**, beside the playback-pause checkbox. It defaults to **10 seconds**, including when updating an older layout. Set 0 for immediate return, or choose up to 600 seconds. Keep **Pause during sequences, playlists, tests and bridge input** checked and save the layout. After a song stops, the whole layout stays hidden until the player has been continuously idle for the full delay. A new song restarts the wait, so the clock stays out of short gaps. This also works on MultiSync Remotes using their own sequence status. The editor and main Status card report the remaining idle wait.

The delay uses the existing once-per-second playback check and a monotonic clock; clock/time-zone adjustments cannot fast-forward it. An unavailable playback status does not count as idle. A saved, enabled clock also observes the delay after its service restarts, protecting song gaps during an update/restart. A manual Start from off while FPP is idle still displays immediately. No panel frames are rendered or sent while waiting. Countdown actions remain armed and checked while only the display is paused.

For a countdown action:

1. Add a Countdown widget and choose a future local target time. The editor displays the selected time zone. `system` follows the player's time zone.
2. Enable **Run a sequence / playlist at zero**, select an existing sequence/playlist, and select the busy policy.
3. **Save layout** to arm the action once. Keep **Start clock** enabled. Stop pauses all countdown triggers as well as the display.

**Skip if FPP is busy** preserves a running show. **Replace current playback** intentionally replaces it at the target time. A sequence action starts a lights-only `.fseq`; select a playlist for synchronized music/video. The action uses FPP's `Start Playlist` command, which also accepts a sequence filename.

Trigger outcomes are persisted before submitting the command, so a restart or uncertain HTTP response cannot automatically replay an already-attempted action. Missed targets are not replayed after downtime or while stopped. Changing the target or action arms a new one-shot event. The trigger status area shows armed, fired, missed, skipped or failed attempts.

The daemon checks time once per second. This is best-effort countdown timing, with a 30-second maximum recovery window for a briefly delayed tick, not frame-synchronized show control. Use FPP's scheduler for show-critical timing. Nonexistent/ambiguous daylight-saving times are rejected unless an explicit UTC offset disambiguates the target.

## Data, updates and troubleshooting

- Update through Plugin Manager as with your other plugins.
- Layout, local images, sports/weather caches and one-shot outcomes: `<media>/plugindata/clock-plugin-fpp/`.
- Single runtime log: **plugin-clock-plugin-fpp.log**, in FPP's configured logs directory and log viewer.
- Service: `clock-plugin-fpp.service`. It follows FPP start/stop hooks and releases the owned overlay on shutdown.
- Reinstall preserves layout, images and countdown outcomes. A normal uninstall removes this plugin's data, service and runtime files. Export a layout first if you want to retain it across removal.
- “Panel size changed”: refresh detection and save the resized layout.
- “Another overlay owns this model”: stop that overlay/effect before starting the clock on the same model.
- “Clock service is offline”: inspect the plugin log and Plugin Manager installation output. Required packages are `python3-pil`, `fonts-dejavu-core`, `fonts-dejavu-extra`, `fonts-liberation2`, `ffmpeg` and `yt-dlp`, declared for FPP to install.

Weather is optional and attributed to [Open-Meteo](https://open-meteo.com/), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Location searches send search text; forecasts send the chosen coordinates and units. There is no telemetry or public control listener.

## Development checks

```sh
python3 -m unittest discover -s tests -v
python3 -m compileall -q clock scripts
node --check assets/editor.js
```

The GitHub workflow also checks PHP/shell syntax and runs browser integration against the **real PHP bridge, Unix socket daemon and a mock of FPP's documented APIs**. It exercises detection, movement/resizing, fonts/colors, preview off, native frame submission, Status controls, playback pause/return delay across song gaps, one-shot commands and mobile layouts. Additional checks cover image upload/export/import, Tune To, weekday options, ESPN team filters/cache/outages, animation pacing, exact native/browser pixel font masks, holiday cards/badges, monthly icons, calendar/DST dates and annual display without recurring playback. These simulated integration tests do not establish physical-panel compatibility or PocketBeagle resource usage.

The manual **PocketBeagle 2 live FPP check** in GitHub Actions runs FPP 10.5 in disposable containers, each capped at four host CPUs and 512 MiB with swap disabled. Each run watches a 128 × 64 virtual display for 190 seconds. One uses current ESPN football data. A second replays the score, clock and play ID transitions recorded for BAL–CIN and BAY–MIZ with deliberately sparse summaries. It checks every virtual pixel against recent frames. It does not reproduce ARM instruction speed, SD card latency or physical panel scanout. Nothing runs on a controller.

For local browser development, `python3 tests/server.py` serves a test shell on loopback port 9801 and the FPP mock on port 9800. `--php` uses a local PHP interpreter and the actual socket bridge. Run `npm install`, install Playwright Chromium, and `npm test` in another terminal. Development fixtures are never launched by the installed plugin.

Code is GPL-2.0-or-later. Larger bundled pixel font derivatives are generated from DejaVu Mono; their license is in assets/PIXEL_FONT_LICENSE.txt. Small block alphabets use the plugin's LED glyphs and hand-drawn bold capitals/digits. Font generation is a development-only tool (tools/build_pixel_fonts.py); it never runs on the player. DejaVu/Liberation fonts, Pillow, FFmpeg and yt-dlp are installed separately under their own licenses.

Text color controls are specific to the selected widget: sun/moon/rain for weather icons, today/other weekdays for a weekday strip, unlit segments for seven-segment digits, and dial markers for analog clocks. Other widgets hide unused accent/dial controls. Text widgets offer **None**, **Outline**, **Shadow**, or **Outline + shadow**, with separate colors and pixel widths/offsets. Effects reserve room inside the widget and stay clipped to its box.
