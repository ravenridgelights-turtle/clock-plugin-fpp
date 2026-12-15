# Rendering and player load

The target frame rate is **2, 5, 10 or 20 fps**. Pacing considers measured rendering/transport time and Python CPU time, with a 12% working budget below the service's unchanged 15%-of-one-core quota. Expensive layouts can run below their requested rate. The status snapshot exposes requested rate, observed render rate, measured frame milliseconds and effective limit; the editor shows the panel render rate in its preview caption.

## Work gating

| Work | When it runs |
|---|---|
| Compose / pixel upload | Active visible scene only; unchanged frames are suppressed |
| Still text / fitted pictures / logos | Cached; rebuilt when data, size or styling changes |
| Next scene preparation | At most one next scene, within the selected 0–5-second look-ahead |
| Video | One visible video decoder; one latest-frame buffer, no queued frame history |
| GIF decoding | Once at upload, with bounded prepared frame sheets |
| Preview drawing / assets | While checked, visible in the viewport and the page is visible |
| Video preview | Up to two thumbnail requests per second while viewed; three-second lease expires if requests stop |
| League scores / schedules | Shared caches; live-game cadence, schedule-aware sleep, no per-widget network loop |
| Visual-only game details | Initial baseline and score/state changes, rather than every frame or every poll |
| Armed scoring-command details | Live event checks, independently of which enabled scene is displayed |
| FPP status / model reads | One read worker, status at most once/sec and model refresh at most once/two seconds |
| Show / return-delay pause | No render, decode, look-ahead or routine metadata fetching; status check remains awake |

Frame pacing never queues a backlog of frames. A slow output request lowers the next render rate. Show detection can take up to the normal status-check interval plus response time. Stale status fails closed. One read-only request already in flight when a show starts can complete; remaining batch requests are suspended. Scores missed during show pauses are not replayed as celebrations or commands afterward.

## Development-container benchmark

Measured by `python3 scripts/benchmark.py` on the development container, using sixty 128 × 64 composed frames per case. These results **are not PocketBeagle 2 measurements**, exclude FPP HTTP transfer and do not predict a particular hardware frame rate.

| Case | Initial preparation | Mean compose | Mean Python CPU / frame |
|---|---:|---:|---:|
| Static clock | 0.800 ms | 0.101 ms | 0.101 ms |
| Perspective train text | 0.165 ms | 1.446 ms | 1.447 ms |
| Shape, palette and rotation | 0.137 ms | 0.875 ms | 0.876 ms |

The benchmark is included for repeatable target-device measurement. The always-on runtime still enforces its systemd CPU and memory limits, including decoder subprocesses. A small local video avoids HD decode/network overhead. New GIF uploads can prepare at the selected target rate within the existing 100-frame / 20-second / sheet-memory limits; an old five-fps prepared sheet does not acquire new detail from a higher playback setting.
