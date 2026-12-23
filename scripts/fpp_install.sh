#!/bin/bash
set -eo pipefail
PLUGIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FPPDIR="${FPPDIR:-/opt/fpp}"
. "${FPPDIR:-/opt/fpp}/scripts/common"
set -u
clock_media="${MEDIADIR:-$(dirname "$(dirname "$PLUGIN_DIR")")}"
clock_logs="${LOGDIR:-$clock_media/logs}"
clock_data="$clock_media/plugindata/clock-plugin-fpp"

# FPP 10.5 resolves the declared python3-pil/fonts-dejavu-core packages before this hook.
/usr/bin/python3 -c 'from PIL import Image, ImageFont; ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 10)'
install -d -m 0770 -o fpp -g fpp "$clock_data"
install -d -m 0775 -o fpp -g fpp "$clock_logs"
touch "$clock_logs/plugin-clock-plugin-fpp.log"
chown fpp:fpp "$clock_logs/plugin-clock-plugin-fpp.log"
chmod 0660 "$clock_logs/plugin-clock-plugin-fpp.log"
/usr/bin/python3 "$PLUGIN_DIR/scripts/unit.py" "$PLUGIN_DIR" "$clock_data" "$clock_logs" > /etc/systemd/system/clock-plugin-fpp.service
# Fail with systemd's exact parse diagnostic, before attempting to enable/start.
systemd-analyze verify --man=no /etc/systemd/system/clock-plugin-fpp.service
systemctl daemon-reload
systemctl enable clock-plugin-fpp.service
systemctl restart clock-plugin-fpp.service
echo 'ShellGlow installed. Open Status/Control > ShellGlow. The clock starts off until you save a layout and press Start clock.'
