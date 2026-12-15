# FPP 10.6 compatibility review

Reviewed the official **10.6 tag**, release notes and command/API source for this update. No conflict was found in the APIs used by Turtle Clock. This is a source/API compatibility review and automated integration coverage; it is not a physical PocketBeagle 2 certification.

| Integration | 10.6 review / implementation |
|---|---|
| Plugin endpoint collection | Root `api.php` remains declaration-only. Page RPC stays in `clock-api.php`; core API requests cannot execute the clock handler. |
| Local RGB frame output | The published model `/mmap` endpoint and packed width/height/flags/RGB buffer match in 10.5 and 10.6. Only existing writable FPP buffers are mapped; HTTP remains the fallback. |
| Overlay models / pixel data | Existing `/api/overlays/models` and model `/data?fmt=rgb&autoEnable=true&stopEffect=false`, `/clear` and `/state` paths are retained. Model names are URL encoded. |
| Panel detection | Reads the channel-output setting/public config-file API without writing FPP core configuration. |
| Playback/show priority | Reads `/api/fppd/status`, including sequence/bridge/testing states. Overlay ownership and return delay remain in force. |
| Remote player list | Passive `/api/fppd/multiSyncSystems`, `systems[].address` / `hostname`. |
| Remote catalogs | Public `/api/sequence`, `/api/playlists`, `/api/effects`, `/api/overlays/models` on the selected FPP. |
| Effect commands | `Effect Start`: effect, start channel, loop, background, only-if-not-running, model. `FSEQ Effect Start`: FSEQ, loop, background, only-if-not-running; the new optional restart argument is omitted. |
| Fonts and scripts | 10.6 improves plugin MIME types and cache revalidation. The plugin still sends fonts through its approved local-font endpoint and versions its assets. |
| Model groups | New 10.6 group APIs do not replace the rectangular overlay APIs this plugin uses. Group/channel-map rendering is outside this clock canvas update. |

The 10.6 release includes the legacy time-zone-data fix. A player previously falling back to UTC can jump to its configured zone during the upgrade. Confirm **America/New_York** or the intended zone and scheduled show times after updating. This matters for birthdays, countdowns and today's game scenes.

The release also fixes a duplicate output thread that could make sequences run fast on busy BeagleBones. That fix is relevant to the reported stuttering, but does not establish that it caused this user's issue. Clock rendering has independent pacing and load fixes in this update. Pi 5 hardware-video improvements do not provide hardware acceleration for this Python/FFmpeg widget on a PocketBeagle 2.

For an existing 10.5/10.5.1 installation, the official release says a normal FPP update is sufficient; an OS-level update is not needed solely for 10.6. If reimaging a **PocketBeagle 2**, select the **BB64** image. Existing panel settings, sequences and plugin data should be backed up through FPP's normal process before a platform upgrade.

Sources:

- [Official 10.6 release](https://github.com/FalconChristmas/fpp/releases/tag/10.6)
- [10.5 shared-buffer header](https://github.com/FalconChristmas/fpp/blob/10.5/src/overlays/PixelOverlayModel.h)
- [10.6 shared-buffer header](https://github.com/FalconChristmas/fpp/blob/10.6/src/overlays/PixelOverlayModel.h)
- [10.6 overlay buffer implementation](https://github.com/FalconChristmas/fpp/blob/10.6/src/overlays/PixelOverlayModel.cpp)
- [10.6 HTTP API](https://github.com/FalconChristmas/fpp/blob/10.6/src/httpAPI.cpp)
- [10.6 MultiSync peer serialization](https://github.com/FalconChristmas/fpp/blob/10.6/src/MultiSync.cpp)
- [10.6 native effect commands](https://github.com/FalconChristmas/fpp/blob/10.6/src/commands/EventCommands.cpp)
- [10.6 command dispatch](https://github.com/FalconChristmas/fpp/blob/10.6/src/commands/Commands.cpp)
- [10.6 effects catalog](https://github.com/FalconChristmas/fpp/blob/10.6/www/api/controllers/effects.php)

The xLights manuals and implementation were consulted for buffer/scale/palette behavior: [Text](https://manual.xlights.org/xlights/effects/off/text), [Pictures](https://manual.xlights.org/xlights/effects/off/pictures), [Video](https://manual.xlights.org/xlights/effects/off/video), [Shape](https://manual.xlights.org/xlights/effects/off/shape), and [effect source](https://github.com/xLightsSequencer/xLights/tree/master/src-core/effects). The sports drawings and renderer additions here are original code; no stock footage or xLights code/art assets are bundled.
