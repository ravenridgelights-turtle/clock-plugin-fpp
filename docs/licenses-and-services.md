# Distribution and service review for 2.8

## Files in the project

Turtle Clock code is GPL-2.0-or-later. Retain [LICENSE](../LICENSE) and the separate notices below when distributing a copy. The GPL v2 discussion of independent works in section 2 is relevant to unmodified data and recovery files. The project does not relicense those files as GPL software.

| Files | Origin and conditions |
|---|---|
| clock/solar.py, tests/fpp_solar/SunRise.cpp and SunRise.h | Adaptation and reference pair from [FPP v10.5](https://github.com/FalconChristmas/fpp/tree/v10.5/src). Stephen R. Schmitt and Cyrus Rahman allow use and modification with their notice and disclaimer. Keep the header with its source. The notice is in both the original implementation and Python port. The harness oracle.cpp is test glue. |
| assets/glyphs.json | Project pixel masks and rendered DejaVu Sans Mono cells generated with tools/build_pixel_fonts.py. The generated faces have their own pixel identifiers. Keep the [Bitstream and DejaVu notices](../assets/PIXEL_FONT_LICENSE.txt) and observe [the upstream naming and distribution conditions](https://dejavu-fonts.github.io/License.html). |
| assets/emoji/*.png | Raster output of the [Google Noto Color Emoji font](https://github.com/googlefonts/noto-emoji), under [OFL 1.1](../assets/emoji/NOTO_LICENSE.txt). See the [OFL FAQ on artwork](https://openfontlicense.org/ofl-faq/). No original font, upstream SVG collection or platform emoji assets are redistributed. |
| assets/emoji/index.json | Unicode 17 sequence and name data. Preserve [Unicode License V3](../assets/emoji/UNICODE_LICENSE.txt). The index records the input hashes and URLs for both sources used by tools/build_emoji.py. |
| icon.png, docs/panel-examples.svg and docs/panel-designer-*.png | Existing project branding, examples and editor captures. No additional stock imagery is included in 2.8. These files convey no third-party trademark rights. |
| Project backups | clock/portable.py recognizes 12 unmodified DejaVu 2.37 files by exact name and SHA-256. Export includes the notice with any recognized files. Keep the files and notice together. Other installed fonts stay external. Import never installs a font from an archive. Include only media you may share. |

The solar notice can be retained alongside the project license. Font renders and offline data are separate from executable code. Keep their original terms with them. The designer uses original implementations of familiar lighting controls. No xLights source, Samsung clock artwork, Motion Array stock footage or sports league logo pack was added. FFmpeg, yt-dlp, Pillow, FPP and OS fonts are external dependencies. Review the relevant distributor's terms before redistributing a system image containing those programs. The inventory and retained notice tests run in tests/test_providers.py.

## Optional services

Enabling a feature does not grant permission to use the underlying service or to rebroadcast data. Review permissions for your intended use, especially public or commercial displays.

- [Open-Meteo terms](https://open-meteo.com/en/terms) apply to location search, time zone and weather. The free endpoint is for non-commercial use. Credit [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) when publishing, and identify formatting, unit conversions and rounding. A running daemon shares rolling limits of 450 requests per minute, 3,500 per hour and 9,000 per day. These local limits reset on restart. Other clients and controllers can share the same public IP.
- [OpenStreetMap tiles](https://operations.osmfoundation.org/policies/tiles/) load in the browser on demand with attribution and normal browser caching. Do not bulk download or include these tiles in offline backups.
- [ESPN provider terms](https://disneytermsofuse.com/english/) restrict automated access. Use automated scores only with appropriate authorization. This project supplies no ESPN license or permission for logos. Without permission leave sports data sources and automatic game discovery unused. Publicly visible endpoints may change or stop working.
- [YouTube terms](https://www.youtube.com/static?template=terms) restrict automated access and downloading. Use the optional resolver only when authorized by the service and rights holder. Otherwise select your own uploaded video or an authorized direct stream. The resolver ignores external configuration and does not request playlists, sign-ins or browser cookies.
- Clock workers respect HTTP Retry-After seconds and dates for rate limits, denials and temporary outages. Timing gates are in memory, scoped to weather, sports or logo requests. No worker sleeps while holding up a frame.
