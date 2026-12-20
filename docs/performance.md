# Rendering and player load

The animation target is **2, 5, 10 or 20 fps**. Version **2.0.1** fixes several restrictions in 2.0.0: its inherited 15%-of-one-core ceiling, 12% pacing budget, scene-load costs that depressed later animation rates, repeated rasterization during transitions and per-frame HTTP transport. These are confirmed code issues; their individual contribution on a particular Beagle requires that player's diagnostics.

The service now has a **60%-of-one-core CPU ceiling**, a **45% working rendering budget**, low priority (`Nice=10`, `CPUWeight=20`), `MemoryHigh=96M`, `MemoryMax=160M` and `TasksMax=24`. The ceiling applies to worker threads and video subprocesses together. Frame pacing samples only the rendering thread's CPU time, uses a bounded window of steady frame costs and measures preparation separately. An isolated load spike does not slow every later frame. Persistent expensive rendering/transport still lowers the achievable rate; 20 fps is a target, not a hardware guarantee.

Update or Reinstall through **FPP Plugin Manager** to regenerate the service unit and resolve the declared `libatomic1` dependency. A code-only file replacement leaves the old service quota in effect. Layouts/settings are preserved.

## Reading the display

The caption now says **Output _measured_ / _target_ fps**. Expand **Output performance** beneath it for details. **Copy performance details** copies the local diagnostic snapshot, including the plugin version and canvas size, without sending it to a server.

| Reading | Meaning |
|---|---|
| Output fps | Changed frames successfully handed to FPP during the recent five-second window |
| Rendering fps | Composed frames, including frames that prove unchanged or cannot yet be accepted |
| Render / Send | Typical steady-frame wall time for drawing and handing off the frame |
| Scene load | Most recent preparation time, separate from ongoing frame pacing |
| CPU limit / CPU throttled | This service's actual cgroup quota and recent throttled time, when cgroup v2 counters are available |
| Transport | FPP shared buffer, persistent local HTTP or the normal RGB HTTP API; the copied details include a fallback reason |

These readings **do not measure the panel's electrical scan refresh**. A clock without seconds may send just once a minute. A moving ticker should produce regular output near its target when the player has capacity. An old **15% CPU limit** in the report means the updated service unit has not taken effect.

## Checking stutter on a controller

Start after the show. Save your edits and use **Export layout** before experimenting. Keep the show pause and return delay enabled. Leave scoring and countdown actions off in test scenes.

1. Use a moving ticker at 40 pixels per second and a clock. Select **10 fps**, save and play the scene. The maximum step at that speed is normally four pixels per update at 10 fps, or two at 20 fps.
2. Turn **Show preview** off. Open **Output performance** and choose **Measure 30 seconds**. Keep this section on screen. You can stop early. Switching tabs, closing the section or a clock pause stops sampling. It never starts or stops panel output.
3. Use **Copy performance details** before starting another measurement. Scene names are included, so review them before sharing. No project files are attached. **Clear samples** clears this tab's history.
4. Repeat while cycling scenes, then at **20 fps** with the same layout. If the problem depends on the browser, repeat with **Show preview** on. Compare like-for-like movement at the same scene boundaries.

Each sample reads the preceding five seconds of render and output counters. The first reading can include time before you clicked the button. Successive windows overlap. A window may cover two scenes and the scene name identifies the one on screen at sample time. The clock stores no long-term trace.

- A steady ticker at 10 fps has roughly 100 ms between changes. At 20 fps the interval is about 50 ms. Occasional large gaps can be visible even if the average looks good.
- If **Rendering** is near target and **Output** falls behind on changing content, compare **Send**, transport and buffer waits. Identical frames and static scenes naturally lower output.
- If both fall at a switch, compare **Scene load**, preparation time, CPU throttling and the reported limiting factor. Compare another run with **Prepare next scene** set to one or two seconds. Only one upcoming scene is prepared.

### Scene and pause history in 2.8

**Output performance** keeps the latest observations without starting a sampler. You can close the editor and check them after playback. **Copy performance details** includes the counters.

- **Last scene change** measures the interval between the previous scene's last changed frame accepted by FPP and the next scene's first accepted frame. It includes intentional static holds. Compare continuously moving scenes. The switch counter excludes pauses and restarts.
- **Last pause through return** shows the interrupted clock's pause length, observed idle delay and number of clock frames accepted during that pause. Expect zero frames. A startup hold does not count as a show interruption. The five-second FPS window restarts after a pause.
- Counters live in memory and reset when the service restarts. Capture them before updating. They cover plugin output, so visually check the panel for physical flicker and confirm show ownership separately.

## Frame transport

For a local RGB model, the plugin asks FPP's published model `/mmap` API to prepare its overlay buffer, then maps only the existing `/dev/shm/FPP-Model-Overlay-Buffer-*` file. FPP remains the owner. The plugin validates dimensions, format, length and file identity; it never creates, resizes, changes permissions on or unlinks these files. Packed pixels are written before an atomic release-store publishes the dirty flag. The next frame waits for FPP to clear that flag, preventing overwrite during consumption. Waiting checks do not redraw the scene, and late acknowledgements do not shift every subsequent frame deadline. Missed frames are dropped rather than queued.

Unavailable/unwritable buffers and unsupported formats use a persistent connection to the same published RGB HTTP route on the local FPP daemon (127.0.0.1:32322), avoiding a new connection and Apache proxy handoff each frame. If that route is unavailable, the normal public API remains the fallback. Remote output keeps its existing public API; it never maps a local buffer or probes a native port on a remote player. FPP restarts and replaced buffers are detected before writing and reconnect through the public API. Overlay ownership, show priority and model release still apply.

## Work gating

| Work | When it runs |
|---|---|
| Compose / pixel upload | Active visible scene only; unchanged frames are suppressed |
| Still text / fitted pictures / logos | Cached, including raw artwork during fades/slides; rebuilt when data, size or styling changes |
| Next scene preparation | At most one next scene, within the selected 0–5-second look-ahead; forecast display time and warm its first moving frame |
| Video | One visible video decoder; one latest-frame buffer, no queued frame history |
| GIF decoding | Once at upload, with bounded prepared frame sheets |
| Preview drawing / assets | While checked, visible in the viewport and the page is visible |
| Video preview | Up to two thumbnail requests per second while viewed; three-second lease expires if requests stop |
| League scores / schedules | Shared caches; live-game cadence, schedule-aware sleep, no per-widget network loop; disabled automatic scenes do not keep polling with management off |
| Visual-only game details | Initial baseline and score/state changes, rather than every frame or every poll |
| Armed scoring-command details | Live event checks, independently of which enabled scene is displayed |
| FPP status / model reads | One read worker, status at most once/sec and model refresh at most once/two seconds |
| Show / return-delay pause | No render, decode, look-ahead or routine metadata fetching; status check remains awake |

Non-sports scenes do not copy or serialize the historical score cache during rendering. Static raw-artwork caches are bounded to the smaller of eight canvas areas or 1,048,576 RGBA pixels per prepared scene (up to 4 MiB); only current/next scene plans are retained.

Show detection can take up to the normal status-check interval plus response time. Stale status fails closed. One read-only request already in flight when a show starts can complete; remaining batch requests are suspended. Scores missed during show pauses are not replayed as celebrations or commands afterward.

## Development-container benchmark

Measured for 2.0.1 by `python3 scripts/benchmark.py` on the development container, using sixty 128 × 64 composed frames per case. These results **are not PocketBeagle 2 measurements**, exclude FPP transfer and do not predict a particular hardware frame rate.

| Case | Initial preparation | Mean compose | Mean Python CPU / frame |
|---|---:|---:|---:|
| Static clock | 0.688 ms | 0.082 ms | 0.082 ms |
| Clock and scrolling ticker | 0.575 ms | 0.195 ms | 0.195 ms |
| Fading italic clock | 1.669 ms | 0.180 ms | 0.180 ms |
| Perspective train text | 0.079 ms | 1.002 ms | 1.002 ms |
| Shape, palette and rotation | 0.514 ms | 0.550 ms | 0.550 ms |

The benchmark is included for repeatable target-device measurement. The always-on runtime still enforces its systemd CPU and memory limits, including decoder subprocesses. A small local video avoids HD decode/network overhead. New GIF uploads can prepare at the selected target rate within the existing 100-frame / 20-second / sheet-memory limits; an old five-fps prepared sheet does not acquire new detail from a higher playback setting.

The frame-output regression suite also runs the actual clock loop through scene changes with a 20 Hz shared-buffer consumer, synthetic 12 ms CPU work per composed frame and a deliberately slow HTTP fallback. It verifies regular output, no per-frame HTTP calls on the shared path, buffer acknowledgement/restart handling, persistent local HTTP with permission-error/public-API fallback, no redraw while busy and no output during a show. CI repeats this suite inside a real systemd scope with the 60% CPU and 160 MiB memory limits. This validates pacing/protocol behavior under controlled load; it does not substitute for measuring a physical PocketBeagle.
