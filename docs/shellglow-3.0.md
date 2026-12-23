# ShellGlow 3.0 — display setup and public catalog

## Updating an existing installation

ShellGlow is the same plugin previously called Turtle Clock. Back up your project and update from FPP Plugin Manager when your show is idle. Keep the existing plugin installed: do not uninstall/reinstall merely to change its name. The repository, FPP plugin ID, systemd service, control socket, storage directories, layouts and backups retain their previous identities.

## Selecting your display

1. Configure and enable the display in FPP. For physical matrices, use **Channel Outputs → LED Panels**. For virtual displays, use the appropriate **Other Outputs** / framebuffer or X11 setup.
2. Open **Pixel Overlay Models** in FPP. Enable automatic overlay creation from outputs if needed; save the FPP settings and restart when it is safe to do so. If the output does not generate an overlay, create a three-channel RGB overlay in FPP matching its channel range and geometry. Ensure the output itself works in FPP before testing ShellGlow.
3. Open **Status/Control → ShellGlow**. Under **Display and clock settings**, click **Refresh** beside Display model. Select your physical panel, virtual matrix channel overlay, framebuffer or RGB pixel overlay. When an output exposes both a virtual channel model and a framebuffer, prefer the virtual channel model to preserve the output's normal mapping and orientation.
4. Choose the desired resize policy, save your design and start the clock. Pause for FPP shows remains enabled by default.

Discovery reads FPP's documented overlay list and channel output APIs. It uses runtime geometry, including rotation, gaps, configured virtual resolution and framebuffer pixel size. It does not create, alter or restart the FPP output configuration. Saved targets are not silently replaced. Supported canvas sizes are 8–2048 pixels on each side, at most 262,144 pixels overall, using RGB. A larger canvas is more demanding; FPS is adaptive. RGBW and mono overlays are not supported by this release. Only one selected display is driven at a time.

Reviewed against FPP 10.6 source: [overlay HTTP API](https://github.com/FalconChristmas/fpp/blob/10.6/src/overlays/PixelOverlay.cpp), [framebuffer matrix](https://github.com/FalconChristmas/fpp/blob/10.6/src/channeloutput/FBMatrix.cpp), [X11 matrix](https://github.com/FalconChristmas/fpp/blob/10.6/src/channeloutput/X11Matrix.cpp), [Beagle panel output](https://github.com/FalconChristmas/fpp/blob/10.6/src/channeloutput/BBBMatrix.cpp), [Pi panel output](https://github.com/FalconChristmas/fpp/blob/10.6/src/channeloutput/RGBMatrix.cpp) and the [channel output API](https://github.com/FalconChristmas/fpp/blob/10.6/www/api/controllers/channel.php). Fixture tests verify identification, scaling, availability and playback safety. The real FPP compatibility run below additionally verifies an auto-created Virtual Matrix RGB channel overlay and a separately observed 128 × 64 HTTP Virtual Display.

## Compatibility evidence (December 23, 2026)

| Test | Result |
| --- | --- |
| FPP 10.6 release, commit `6a811b4b2b7a7020a2950c38e21004eb0e656daf` | Pass |
| Published December 23 FPP nightly, commit `21d62ffeada67fc00f906b596d7f2f2543b381ff`, rebuilt from exact source | Pass |
| Real FPP's auto-created FBMatrix overlay and framebuffer model discovery, 128 × 64 | Pass on both |
| All 8,192 output pixels checked via FPP's actual HTTP Virtual Display stream | Pass on both |
| Red-to-green saved layout change; real blue FSEQ playback takes priority; automatic return and stop | Pass on both |
| Real systemd install, start, restart, reinstall, uninstall and preservation of original configuration, sequences and uploaded assets | Pass in isolated Linux fixture |
| Optional map permission addition, preservation on reinstall, removal on uninstall and pre-existing allowance retained | Pass in isolated install fixture |
| Physical P5 / HDMI framebuffer scanout and SBC load on the final build | Not independently tested; hardware confirmation pending |

[Real FPP compatibility logs](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/51416299989) · [Full unit, PHP, browser and install lifecycle checks](https://github.com/ravenridgelights-turtle/clock-plugin-fpp/actions/runs/51415119935).

The real FPP tests run in disposable upstream development containers on x86-64 and start the ShellGlow daemon as the `fpp` user. The published nightly source is checked out and compiled, rather than assuming the moving Docker latest tag matches that nightly. A physical framebuffer is not present in the containers; this tests the real FPP virtual matrix's channel overlay and actual output via its software display, not HDMI output or the panel hardware driver. GitHub CI is not a supported end-user FPP hardware platform. The separate install tests exercise actual systemd on a fixture with the FPP directory layout and guarded core files. The optional map CSP helper is emulated in that install test. The earlier X11 output test encountered a core X11 driver initialization failure and was not used to claim physical output support.

## Public Plugin Manager catalog checklist

- [x] Existing public repository with stable plugin identity, license, metadata, issue tracker and logo.
- [x] Catalog metadata describes signage, output support, dependencies and optional network activity.
- [x] Check metadata against the official schema and correct static checker blockers.
- [x] Use the documented web API for HTTP frame fallback instead of the internal daemon port.
- [x] Add automated physical/virtual discovery and unsupported-model tests.
- [x] Verify display, saved-layout update and show-priority pause/resume in the latest stable FPP release; lifecycle checked separately in the systemd fixture.
- [x] Verify the same real display and playback behavior on the exact published nightly source in a disposable test installation.
- [x] Confirm actual virtual output pixels and auto-created Virtual Matrix discovery on both builds.
- [ ] Confirm physical P5 and HDMI framebuffer output and real-time performance on supported SBC hardware after updating; not covered by the Docker tests.
- [x] Submitted to FPP via the [official submission process](https://falconchristmas.github.io/fpp-data/submit_new_plugin/), using a contact email to generate the encrypted submission token and honestly completing the compatibility attestations.
- [x] Selected **Messaging, Signage & Countdown** — [public submission #340](https://github.com/FalconChristmas/fpp-data/issues/340). The browser encrypted the contact email; no plaintext contact address or tracking parameters were included.
- [x] FPP automated plugin check passed with no blocking issues; FPP opened [listing pull request #341](https://github.com/FalconChristmas/fpp-data/pull/341).
- [ ] FPP maintainer review and approval; follow the listing pull request for feedback.
- [ ] Once listed, verify ShellGlow appears in a refreshed FPP Plugin Manager catalog and installs/updates under the existing plugin ID.

Use repository URL `https://github.com/ravenridgelights-turtle/clock-plugin-fpp` and plugin metadata URL `https://raw.githubusercontent.com/ravenridgelights-turtle/clock-plugin-fpp/main/pluginInfo.json`. The catalog is maintained by FalconChristmas; the plugin itself cannot add its own entry to everyone else's controller. The existing URL install remains available while approval is pending.

The optional world map loads tiles on demand. The install hook uses FPP’s supported content-policy helper, adding only the OpenStreetMap tile origin to connect-src. City search, manual coordinates and FPP coordinates remain available if the helper is missing or the tile provider is unreachable. Uninstall removes the entry if this plugin added it; it leaves pre-existing entries alone.
