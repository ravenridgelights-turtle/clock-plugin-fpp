# ShellGlow 3.0 — display setup and public catalog

## Updating an existing installation

ShellGlow is the same plugin previously called Turtle Clock. Back up your project and update from FPP Plugin Manager when your show is idle. Keep the existing plugin installed: do not uninstall/reinstall merely to change its name. The repository, FPP plugin ID, systemd service, control socket, storage directories, layouts and backups retain their previous identities.

## Selecting your display

1. Configure and enable the display in FPP. For physical matrices, use **Channel Outputs → LED Panels**. For virtual displays, use the appropriate **Other Outputs** / framebuffer or X11 setup.
2. Open **Pixel Overlay Models** in FPP. Enable automatic overlay creation from outputs if needed; save the FPP settings and restart when it is safe to do so. If the output does not generate an overlay, create a three-channel RGB overlay in FPP matching its channel range and geometry. Ensure the output itself works in FPP before testing ShellGlow.
3. Open **Status/Control → ShellGlow**. Under **Display and clock settings**, click **Refresh** beside Display model. Select your physical panel, virtual matrix channel overlay, framebuffer or RGB pixel overlay. When an output exposes both a virtual channel model and a framebuffer, prefer the virtual channel model to preserve the output's normal mapping and orientation.
4. Choose the desired resize policy, save your design and start the clock. Pause for FPP shows remains enabled by default.

Discovery reads FPP's documented overlay list and channel output APIs. It uses runtime geometry, including rotation, gaps, configured virtual resolution and framebuffer pixel size. It does not create, alter or restart the FPP output configuration. Saved targets are not silently replaced. Supported canvas sizes are 8–2048 pixels on each side, at most 262,144 pixels overall, using RGB. A larger canvas is more demanding; FPS is adaptive. RGBW and mono overlays are not supported by this release. Only one selected display is driven at a time.

Reviewed against FPP 10.6 source: [overlay HTTP API](https://github.com/FalconChristmas/fpp/blob/10.6/src/overlays/PixelOverlay.cpp), [framebuffer matrix](https://github.com/FalconChristmas/fpp/blob/10.6/src/channeloutput/FBMatrix.cpp), [X11 matrix](https://github.com/FalconChristmas/fpp/blob/10.6/src/channeloutput/X11Matrix.cpp), [Beagle panel output](https://github.com/FalconChristmas/fpp/blob/10.6/src/channeloutput/BBBMatrix.cpp), [Pi panel output](https://github.com/FalconChristmas/fpp/blob/10.6/src/channeloutput/RGBMatrix.cpp) and the [channel output API](https://github.com/FalconChristmas/fpp/blob/10.6/www/api/controllers/channel.php). Fixture tests verify identification, scaling, availability and playback safety; physical and virtual output behavior must be validated on actual FPP installations.

## Public Plugin Manager catalog checklist

- [x] Existing public repository with stable plugin identity, license, metadata, issue tracker and logo.
- [x] Catalog metadata describes signage, output support, dependencies and optional network activity.
- [x] Check metadata against the official schema and correct static checker blockers.
- [x] Use the documented web API for HTTP frame fallback instead of the internal daemon port.
- [x] Add automated physical/virtual discovery and unsupported-model tests.
- [ ] Confirm update, display, show-priority pause/resume and uninstall/reinstall behavior on the latest stable FPP release.
- [ ] Repeat the installation and display checks on the latest FPP nightly on a spare device or test installation.
- [ ] Test actual virtual display output (framebuffer or X11) and at least one physical matrix. Report the FPP versions and devices tested.
- [ ] Author submits through the [official submission form](https://falconchristmas.github.io/fpp-data/submit_new_plugin/), using a contact email to generate the encrypted submission token and honestly completing the compatibility attestations.
- [ ] Choose **Messaging, Signage & Countdown** in the GitHub issue and wait for automated and maintainer review.
- [ ] Once listed, verify ShellGlow appears in a refreshed FPP Plugin Manager catalog and installs/updates under the existing plugin ID.

Use repository URL `https://github.com/ravenridgelights-turtle/clock-plugin-fpp` and plugin metadata URL `https://raw.githubusercontent.com/ravenridgelights-turtle/clock-plugin-fpp/main/pluginInfo.json`. The catalog is maintained by FalconChristmas; the plugin itself cannot add its own entry to everyone else's controller. The existing URL install remains available while approval is pending.

The optional world map loads tiles on demand. The install hook uses FPP’s supported content-policy helper, adding only the OpenStreetMap tile origin to connect-src. City search, manual coordinates and FPP coordinates remain available if the helper is missing or the tile provider is unreachable. Uninstall removes the entry if this plugin added it; it leaves pre-existing entries alone.
