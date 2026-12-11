#!/usr/bin/python3
"""Generate a systemd unit with correctly quoted relocated media paths."""
import sys
from pathlib import PurePosixPath


def quote(value):
    if any(c in value for c in ('\n', '\r', '\0')):
        raise ValueError('Invalid installation path.')
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%') + '"'


def directory(value):
    # WorkingDirectory is a single path, not an ExecStart argv item. systemd
    # retains surrounding quotes here, then rejects the result as non-absolute.
    if not PurePosixPath(value).is_absolute() or any(c in value for c in ('\n', '\r', '\0')):
        raise ValueError('Working directory must be an absolute path.')
    return value.replace('%', '%%')


plugin, data, logs = sys.argv[1:]
print('''[Unit]
Description=Turtle Clock panel widgets for FPP
After=network.target

[Service]
Type=simple
User=fpp
Group=fpp
WorkingDirectory=''' + directory(plugin) + '''
ExecStart=/usr/bin/python3 -m clock.service --data ''' + quote(data) + ' --logs ' + quote(logs) + '''
Restart=on-failure
RestartSec=3
TimeoutStopSec=5
RuntimeDirectory=clock-plugin-fpp
RuntimeDirectoryMode=0770
RuntimeDirectoryPreserve=restart
UMask=0007
Nice=10
CPUWeight=20
CPUQuota=15%
MemoryHigh=96M
MemoryMax=160M
TasksMax=24
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
StandardOutput=null
StandardError=null

[Install]
WantedBy=multi-user.target
''')
