<?php
// FPP includes this reserved file inside collectPluginEndpoints() for ALL core
// API requests, even if installation is incomplete. Declarations only: never
// send headers, access the service, emit output, return an HTTP error or exit.
// The clock's page handler is deliberately named clock-api.php instead.
function getEndpointsclockpluginfpp()
{
    return [];
}
