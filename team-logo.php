<?php
// Serve only a locally normalized team logo; never proxy a remote URL.
if (!isset($settings)) { http_response_code(403); exit; }
$league = $_GET['league'] ?? '';
$team = $_GET['team'] ?? '';
if (!in_array($league, ['nfl','nba','nhl','ncaaf','mlb'], true) || !preg_match('/^[0-9]{1,8}$/D', $team)) { http_response_code(404); exit; }
$data = getenv('TURTLE_CLOCK_DATA') ?: rtrim($settings['mediaDirectory'] ?? '', '/') . '/plugindata/clock-plugin-fpp';
$path = $data . '/team-logos/' . $league . '_' . $team . '.png';
if (!is_file($path)) { http_response_code(404); exit; }
header('Content-Type: image/png');
header('X-Content-Type-Options: nosniff');
header('Cache-Control: private, max-age=86400');
if (ob_get_level()) { ob_clean(); }
readfile($path);
exit;
