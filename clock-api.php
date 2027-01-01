<?php
// Served only through plugin.php?page=clock-api.php, inheriting FPP access controls.
// Never name this standalone request handler api.php: FPP auto-includes that
// reserved filename inside its global API discovery function on every request.
if (!isset($settings)) { http_response_code(403); exit; }
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
try {
    $method = $_SERVER['REQUEST_METHOD'] ?? 'GET';
    if ($method !== 'GET' && $method !== 'POST') {
        http_response_code(405); throw new RuntimeException('Use GET or POST.');
    }
    if ($method === 'POST') {
        // Cross-site forms cannot supply JSON. Reject cross-origin browser requests too.
        if (stripos($_SERVER['CONTENT_TYPE'] ?? '', 'application/json') !== 0) {
            http_response_code(415); throw new RuntimeException('Use application/json.');
        }
        $origin = $_SERVER['HTTP_ORIGIN'] ?? '';
        if ($origin !== '' && parse_url($origin, PHP_URL_HOST) !== preg_replace('/:\d+$/', '', $_SERVER['HTTP_HOST'] ?? '')) {
            http_response_code(403); throw new RuntimeException('Cross-origin requests are not allowed.');
        }
        if (($_SERVER['HTTP_SEC_FETCH_SITE'] ?? '') === 'cross-site') {
            http_response_code(403); throw new RuntimeException('Cross-site requests are not allowed.');
        }
        $raw = file_get_contents('php://input', false, null, 0, 524289);
        if (strlen($raw) > 524288) { http_response_code(413); throw new RuntimeException('Request is too large.'); }
        $request = json_decode($raw, true, 32, JSON_THROW_ON_ERROR);
    } else {
        $readAction = $_GET['action'] ?? 'get';
        if (!in_array($readAction, ['get', 'status'], true)) { throw new RuntimeException('Invalid read action.'); }
        $request = ['action' => $readAction];
    }
    if (!is_array($request)) { throw new RuntimeException('Invalid request.'); }
    // FPP has already authorized this request. Do not block other tabs
    // on the PHP session while waiting for the local service.
    if (session_status() === PHP_SESSION_ACTIVE) { session_write_close(); }
    $controlPath = getenv('TURTLE_CLOCK_SOCKET') ?: '/run/clock-plugin-fpp/control.sock';
    $socket = @stream_socket_client('unix://' . $controlPath, $errno, $errstr, 1);
    if ($socket === false) {
        http_response_code(503);
        throw new RuntimeException('Clock service is offline. Check the plugin log in FPP and reinstall the plugin if needed.');
    }
    stream_set_timeout($socket, 20);
    $line = json_encode($request, JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE) . "\n";
    $sent = 0;
    while ($sent < strlen($line)) {
        $n = fwrite($socket, substr($line, $sent));
        if (!$n) { throw new RuntimeException('Could not contact the clock service.'); }
        $sent += $n;
    }
    $response = fgets($socket, 2097152);
    fclose($socket);
    if ($response === false) { throw new RuntimeException('The clock service did not respond.'); }
    $data = json_decode($response, true, 32, JSON_THROW_ON_ERROR);
    if (empty($data['ok'])) { http_response_code(400); }
    echo json_encode($data, JSON_THROW_ON_ERROR | JSON_INVALID_UTF8_SUBSTITUTE);
} catch (Throwable $e) {
    if (http_response_code() < 400) { http_response_code(400); }
    echo json_encode(['ok' => false, 'error' => $e->getMessage()], JSON_INVALID_UTF8_SUBSTITUTE);
}
