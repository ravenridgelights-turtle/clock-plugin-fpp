<?php
if (!isset($settings)) { http_response_code(403); exit; }
$files = [
    'sans' => '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    'mono' => '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
    'sansBold' => '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    'sansItalic' => '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf',
    'sansBoldItalic' => '/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf',
    'monoBold' => '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf',
    'serifBold' => '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',
    'serifItalic' => '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf',
    'serif' => '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
];
$key = $_GET['font'] ?? '';
if (!isset($files[$key]) || !is_file($files[$key])) { http_response_code(404); exit; }
header('Content-Type: font/ttf');
header('Cache-Control: private, max-age=86400');
if (ob_get_level()) { ob_clean(); }
readfile($files[$key]);
exit;
