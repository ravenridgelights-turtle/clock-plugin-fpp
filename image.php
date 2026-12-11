<?php
// Read only normalized plugin images, never arbitrary paths or remote URLs.
if (!isset($settings)) { http_response_code(403); exit; }
$tcImage = $_GET['image'] ?? '';
if (!preg_match('/^[a-f0-9]{32}$/D', $tcImage)) { http_response_code(404); exit; }
$tcData = getenv('TURTLE_CLOCK_DATA') ?: rtrim($settings['mediaDirectory'] ?? '', '/') . '/plugindata/clock-plugin-fpp';
$tcPath = $tcData . '/images/' . $tcImage . '.png';
if (!is_file($tcPath)) { http_response_code(404); exit; }
header('Content-Type: image/png');
header('X-Content-Type-Options: nosniff');
header('Cache-Control: private, max-age=31536000, immutable');
if (ob_get_level()) { ob_clean(); }
readfile($tcPath);
exit;
