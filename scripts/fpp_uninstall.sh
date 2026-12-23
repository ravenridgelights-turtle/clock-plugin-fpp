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
    clock_data="$clock_media/plugindata/clock-plugin-fpp"
    if [ -f "$clock_data/map-csp-added" ] && [ -x "$FPPDIR/scripts/ManageApacheContentPolicy.sh" ]; then
        (clock_policy_tmp="$(mktemp -d)"; trap 'rm -rf -- "$clock_policy_tmp"' EXIT; cd "$clock_policy_tmp"; "$FPPDIR/scripts/ManageApacheContentPolicy.sh" remove connect-src https://tile.openstreetmap.org) || true
    fi
    rm -rf "$clock_data"
fi
rm -f "$clock_logs/plugin-clock-plugin-fpp.log"
echo 'ShellGlow removed.'
