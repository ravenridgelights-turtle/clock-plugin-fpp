<?php
if (!isset($settings)) { http_response_code(403); exit; }
try {
    $key = $_GET['font'] ?? '';
    if (!preg_match('/^[A-Za-z0-9_]{1,80}$/D', $key)) { throw new RuntimeException('Invalid font.'); }
    $socket = @stream_socket_client('unix://' . (getenv('TURTLE_CLOCK_SOCKET') ?: '/run/clock-plugin-fpp/control.sock'), $errno, $errstr, 1);
    if ($socket === false) { throw new RuntimeException('Font service unavailable.'); }
    stream_set_timeout($socket, 3);
    fwrite($socket, json_encode(['action' => 'font_file', 'font' => $key]) . "\n");
    $response = json_decode(fgets($socket, 8192), true);
    fclose($socket);
    $path = !empty($response['ok']) ? realpath($response['data']['path'] ?? '') : false;
    $tcRoot = (getenv('TURTLE_CLOCK_DATA') ?: rtrim($settings['mediaDirectory'] ?? '', '/') . '/plugindata/clock-plugin-fpp') . '/fonts';
    $private = $path && !is_link($tcRoot) && dirname($path) === realpath($tcRoot)
        && preg_match('/^[a-f0-9]{64}[.](ttf|otf)$/D', basename($path))
        && $key === 'os_' . substr(basename($path), 0, 12);
    header('X-Content-Type-Options: nosniff');
    if (!$path || (!$private && !str_starts_with($path, '/usr/share/fonts/') && !str_starts_with($path, '/usr/local/share/fonts/')) || !is_file($path)) { throw new RuntimeException('Font unavailable.'); }
    header('Content-Type: ' . (str_ends_with(strtolower($path), '.otf') ? 'font/otf' : 'font/ttf'));
    $coverage = $response['data']['coverage'] ?? '';
    if (preg_match('/^[a-f0-9.]{1,3500}$/D', $coverage)) {
        header('X-Turtle-Glyphs: ' . $coverage);
    }
    $grid = $response['data']['smallGrid'] ?? '';
    if (preg_match('/^[0-9,]{0,48};[0-9,]{0,48}$/D', $grid)) {
        header('X-Turtle-Small-Grid: ' . $grid);
    }
    header('Cache-Control: private, max-age=86400');
    if (ob_get_level()) { ob_clean(); }
    readfile($path);
} catch (Throwable $e) { http_response_code(404); }
exit;
