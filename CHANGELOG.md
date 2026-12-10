# Changes

## 1.0.1

- Critical fix: the reserved root api.php now contains declarations only. FPP
  auto-includes it inside core API discovery on every request. Version 1.0.0
  incorrectly handled a request there and exited with an empty HTTP 403,
  blocking FPP file lists, configuration, settings and plugin management.
- Move the actual clock request handler to clock-api.php and update all callers.
- Cover FPP's include scope and unrelated core file/settings/plugin requests in
  regression checks, including when the clock service is not running.
- Version 1.0.0 installations can recover core APIs by renaming the plugin's
  api.php to api.php.disabled. This preserves sequences and configuration.

## 1.0.0

- Initial panel widget designer for FPP 10.5 and later.
- Detect panel geometry and overlay names through FPP APIs.
- Drag, resize, layer, duplicate, lock and style every widget; undo/redo and JSON import/export.
- Clock, weekday strip, date, temperature, weather icon/text, humidity, wind, countdown, text, dividers and borders.
- Eight font styles and digital, seven-segment, flip and analog clock looks.
- Bank-style, modern weather, flip, analog and countdown starters.
- Optional browser preview and a manual frame preview from the background renderer.
- Low-priority, bounded background service; unchanged frame suppression and optional ten-minute weather updates.
- Main Status page controls and playback-aware overlay release.
- Persisted one-shot countdown events with missed-event protection and busy-playback policy.
