# Turtle Clock 2.1.0 · Designer and team displays

**Existing layouts keep their saved order, classic scoreboards and text sizing.** Before updating, save your edits, export the layout and back up FPP plugin data. Use Update in FPP Plugin Manager, then reload the editor. Uninstall removes plugin data. Layout exports include referenced pictures and prepared GIFs. Keep a separate backup of video and player files.

## Try it on a 128 × 64 panel

![Scheduled game, live down and possession, final, a waiting team, natural lettering and an image moving below a clock. Scores are test data.](panel-examples.svg)

These six examples are frames from the Python renderer, enlarged three times. The football data is simulated. With no logo available the team abbreviation remains visible.

### Keep a team on display

1. Add **Sports scoreboard** to a user scene. Select the league and type a name or abbreviation. Try **Georgia Tech** or **GT** under College football. The editor loads the league when selected. A star keeps a favorite in this browser.
2. Pick the team and leave **Game selection** on **Automatic**. Use **When the schedule is unavailable** to choose the team identity, logo with a message, or a side-by-side banner. You can edit the name and message. Save the layout to keep the selected identity available if the feed disappears.
3. Choose **Game day** for a changing footer, **Stadium** for recent quarters, periods or innings, **Compact** for no footer or **Classic** to retain the original date and matchup. Set **Information row** to choose a specific field. Some fields appear only for certain sports or when the provider supplies them. An absent statistic stays unknown. The temperature may be a forecast. Venue-local time needs a valid venue time zone.
4. Save and start the clock. Live play takes priority. A followed team moves on after 24 hours of the final, then shows the next available matchup or the waiting card. An unavailable schedule does not establish that a season has ended. Normal team schedule lookups can take up to six hours to find a newly published game. Near kickoff and live scoreboard checks run every 15 seconds while active. A provider delay and a configured streaming delay can both affect what you see.

**Live-game scenes** manages temporary scenes separately. Checking a league requests that league. Unchecking it removes its managed scenes. Save to apply the editor changes. **Create today’s game scenes now** restores eligible games you manually dismissed. Automatic background discovery respects those dismissals. Use **Keep scene permanently** to protect a generated scene. A specifically pinned game stays pinned. Choose Automatic to follow future games.

If two scores or footers appear, search **Layers used** for the scoreboards, hide one and verify the result. Hidden widgets keep their settings. Their display and actions pause in 2.1. Older versions ignore visibility, so disable armed commands explicitly before downgrading.

### Set text size without flattening the letters

- For existing widgets, open **Typography** and choose **Natural · fixed baseline** in **Letter proportions**. New text widgets use this mode. Legacy sizing stays available. A lowercase word, a digit and a period share a common line height.
- **Fit** can shrink a long line. **Exact** holds the requested height and clips overflow. **Native** uses the bitmap grid or the selected OS font height. To keep a 16 px ticker the same size with effects, use **Keep letter size · clip effects**. Increase the box size if the shadow needs room. A readout on text and ticker widgets shows the preview line height before motion and any large effect margins.
- **Find fonts and preview** searches the player’s installed fonts and bundled designs. Keep preview visible for the selected sample. **Use font** applies the choice. Favorites and recent choices stay in the browser. A missing selection retains its original identity until you accept or select a replacement.
- Try **Text layout and wrapping**, the variable picker and **Individual text sections** on supported widgets. The browser and player can rasterize OS fonts slightly differently. **Check output preview** uses the actual player renderer.

### Move an image across the whole display

Add the GIF as an **Image** widget. In picture movement select **Use full panel for travel**. Set **Art width** to 48 and height to 0 for the original aspect ratio. Choose **Move left**, **Fixed duration**, **4 seconds** and **Loop**. The artwork travels from outside the right edge to outside the left edge. For another direction pick the corresponding movement. Change GIF speed separately to alter the character’s animation without changing the crossing time.

The widget is the clipping area. The artwork can be smaller than that area. Move the image below the clock in **Layers used** for a moving backdrop. Use the front position for a pass in front of the clock.

### Arrange and reuse a scene

- Open **Add a widget** for the searchable categories. **Layers used** shows the front layer first. Drag its grip or select a layer by name. Behind the scenes, saved order and compositing are unchanged. Lock geometry or hide a layer while editing a stack.
- Resize with side and corner handles, or use alignment buttons under **Position and size**. Zoom changes only the editor view. Selecting a different overlay model scales widget geometry, typography and artwork. An edit made at a smaller size becomes the new reference for that field.
- Expand **Animation timeline** under the canvas. Select a row, drag a block to move it or either edge to change its start or end. The playhead uses the scene preview clock. Pause, scrub or replay before saving. Transition shading shows the entrance and exit windows. The panel reads the same timing fields.
- In **Templates**, save a visual widget or a scene. Insert creates a new copy with new IDs and playback commands off. A scene goes in a new tab. Templates, favorites and recent choices are browser-local. Export templates before clearing browser data. Template JSON can contain stream URLs, text and local asset references. Check it before sharing. Media files, trigger targets and playlists are excluded.

### Manage media and storage

Open **Media library** for a grid or list, name search, type filters and sorting. Select a picture for a larger view. A selected GIF animates while visible. Video entries are listed by name and size. Use a Video widget for playback preview. Hover over the use count to find referencing scenes. Remove references and save before deleting an asset.

**FPP storage** measures the filesystem holding plugin data, including space used by other applications. Separate counts show plugin-owned images, prepared GIFs and uploaded videos. Externally managed FPP files do not count as plugin uploads. **Keep free for FPP** defaults to 128 MiB and has a 32 MiB minimum. Save to change it. Temporary preparation space is checked separately. There is no automatic eviction of saved media.

The old library count and aggregate video quotas are gone. A 64 MiB per-video limit, GIF source and sheet budgets, the 65,536-pixel prepared picture limit, scene and layout limits, and bounded decoded caches still protect playback. A larger collection can take longer to search. The browser requests 18 entries per page and limits simultaneous thumbnail fetches to two.

### Check motion on a controller

For a first test, choose **10 fps**, one enabled scene and a moving ticker. Save and start the clock. Under **Output performance** compare render time, send time, scene preparation and accepted output. At 10 fps each frame has 100 ms. At 20 fps it has 50 ms. **Output fps** counts accepted frame handoffs. Physical panel refresh and the browser preview have their own timing. A still clock can send very few frames.

Try a scene change, then repeat with the preview closed. Check show pause and return with your normal FPP workflow. Keep show priority enabled. Physical PocketBeagle measurements are still required. See [performance diagnostics](performance.md), [FPP 10.6 review](fpp-10.6.md), [remaining work](development-roadmap.md) and [test log](development-log.md).
