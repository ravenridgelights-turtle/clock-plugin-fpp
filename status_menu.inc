<li><a href="plugin.php?_menu=status&amp;plugin=clock-plugin-fpp&amp;page=editor.php">Turtle Clock</a></li>
<?php
if (basename($_SERVER['SCRIPT_NAME'] ?? '') === 'index.php') {
    $tcVersion = trim(file_get_contents(__DIR__ . '/VERSION'));
    echo '<link rel="stylesheet" href="plugin.php?plugin=clock-plugin-fpp&amp;file=assets/status.css&amp;nopage=1&amp;v=' . rawurlencode($tcVersion) . '">';
    echo '<script defer src="plugin.php?plugin=clock-plugin-fpp&amp;file=assets/status.js&amp;nopage=1&amp;v=' . rawurlencode($tcVersion) . '"></script>';
}
?>
