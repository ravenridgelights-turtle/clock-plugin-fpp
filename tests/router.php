<?php
// PHP's built-in test server; this file is never included by installed FPP.
$root = dirname(__DIR__);
$settings = [];
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
// Reproduce FPP's reserved-file include scope on EVERY request, including core
// file/settings/plugin endpoints. The old handler exited with 403 right here.
function tcFixtureDiscoverApi()
{
    require_once dirname(__DIR__).'/api.php';
}
tcFixtureDiscoverApi();
if ($path === '/api/files/Sequences') { header('Content-Type: application/json'); echo '["Test Sequence.fseq"]'; return; }
if ($path === '/api/files/Logs') { header('Content-Type: application/json'); echo '["fpp_plugin_manager.log"]'; return; }
if ($path === '/api/settings/mode') { header('Content-Type: application/json'); echo '{"mode":"remote"}'; return; }
if ($path === '/api/plugin') { header('Content-Type: application/json'); echo '["clock-plugin-fpp"]'; return; }
if ($path === '/tests/shell.css') { header('Content-Type: text/css'); readfile(__DIR__.'/shell.css'); return; }
if (($_GET['page'] ?? '') === 'clock-api.php') { require $root.'/clock-api.php'; return; }
if (($_GET['page'] ?? '') === 'image.php') { require $root.'/image.php'; return; }
if (($_GET['page'] ?? '') === 'team-logo.php') { require $root.'/team-logo.php'; return; }
if (($_GET['page'] ?? '') === 'font.php') { require $root.'/font.php'; return; }
if (($_GET['file'] ?? '') === 'icon.png') { header('Content-Type: image/png'); readfile($root.'/icon.png'); return; }
if (isset($_GET['file']) && strpos($_GET['file'], 'assets/') === 0 && strpos($_GET['file'], '..') === false) {
    $file = $root.'/'.$_GET['file'];
    $types = ['js'=>'text/javascript', 'css'=>'text/css', 'json'=>'application/json', 'png'=>'image/png'];
    header('Content-Type: '.($types[pathinfo($file, PATHINFO_EXTENSION)] ?? 'text/plain'));
    readfile($file); return;
}
?>
<!DOCTYPE html><html lang="en" data-bs-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="stylesheet" href="tests/shell.css"><link rel="stylesheet" href="plugin.php?file=assets/status.css"></head><body><header>FPP 10.5 <span>POCKETSCROLLER · Turtle Clock development fixture</span></header><div class="shell-content">
<?php
if ($path === '/index.php') {
    $remote = ($_GET['mode'] ?? '') === 'remote';
    echo '<div id="programControl"><div id="remoteModeInfo" style="display:'.($remote?'block':'none').'"><div class="statusTable">Remote Status: Idle</div></div><div id="playerModeInfo" style="display:'.($remote?'none':'block').'"><div id="playerStatusTop"><div class="playerStatusRow">Player Status: Idle</div></div></div><div id="bridgeModeInfo" style="display:none">Bridge Status</div></div><script defer src="plugin.php?file=assets/status.js"></script>';
} else { require $root.'/editor.php'; }
?>
</div></body></html>
