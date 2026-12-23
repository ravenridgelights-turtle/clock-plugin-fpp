#!/bin/bash
set -eo pipefail
PLUGIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FPPDIR="${FPPDIR:-/opt/fpp}"
. "${FPPDIR:-/opt/fpp}/scripts/common"
set -u
clock_media="${MEDIADIR:-$(dirname "$(dirname "$PLUGIN_DIR")")}"
clock_logs="${LOGDIR:-$clock_media/logs}"
systemctl disable --now clock-plugin-fpp.service 2>/dev/null || true
rm -f /etc/systemd/system/clock-plugin-fpp.service
systemctl daemon-reload
rm -rf /run/clock-plugin-fpp
if [ "${FPP_PLUGIN_REINSTALL:-0}" != '1' ]; then
    rm -rf "$clock_media/plugindata/clock-plugin-fpp"
fi
rm -f "$clock_logs/plugin-clock-plugin-fpp.log"
echo 'ShellGlow removed.'
