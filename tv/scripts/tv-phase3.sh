#!/usr/bin/env bash
# Phase 3: final kernel cmdline, black desktop, log console on tty2.
# Run as root:  sudo bash /tmp/tv-phase3.sh
set -x
export DEBIAN_FRONTEND=noninteractive

##### 1. kernel command line ##################################################
# EDID override (the TV's own EDID, saved as firmware) + force the connector on
# => HDMI-A-1 comes up at 1920x1080 with audio whether the TV is on or not.
# No `quiet`, no `splash`: the boot text stays on screen.
GRUBFILE=/etc/default/grub
NEW='drm.edid_firmware=HDMI-A-1:edid/tv-1080p.bin video=HDMI-A-1:e'
sed -i "s|^GRUB_CMDLINE_LINUX_DEFAULT=.*|GRUB_CMDLINE_LINUX_DEFAULT=\"$NEW\"|" "$GRUBFILE"
sed -i 's/\(GRUB_CMDLINE_LINUX_DEFAULT="[^"]*\)quiet \?/\1/' "$GRUBFILE"
sed -i 's/\(GRUB_CMDLINE_LINUX_DEFAULT="[^"]*\)splash \?/\1/' "$GRUBFILE"
sed -i 's/\(GRUB_CMDLINE_LINUX_DEFAULT="[^"]*\)  *"/\1"/' "$GRUBFILE"
grep -q '^GRUB_GFXPAYLOAD_LINUX=' "$GRUBFILE" || echo 'GRUB_GFXPAYLOAD_LINUX=keep' >> "$GRUBFILE"
grep -E '^GRUB_(CMDLINE_LINUX_DEFAULT|GFXPAYLOAD_LINUX|TIMEOUT)' "$GRUBFILE"
update-grub 2>&1 | tail -1

##### 2. readable console font on a 1080p TV ##################################
if [ -f /etc/default/console-setup ]; then
  sed -i 's/^FONTFACE=.*/FONTFACE="Terminus"/; s/^FONTSIZE=.*/FONTSIZE="16x32"/' /etc/default/console-setup
  setupcon --force >/dev/null 2>&1 || true
fi

##### 3. tty2 scrolls the journal; the desktop keeps tty7 #####################
cat > /etc/systemd/system/tv-log-console.service <<'EOF'
[Unit]
Description=Stream the journal on tty2 so the machine can be watched working
After=systemd-journald.service systemd-user-sessions.service
Conflicts=getty@tty2.service

[Service]
Type=simple
ExecStart=/usr/bin/journalctl -f -n 200 -o short-precise
StandardInput=tty
StandardOutput=tty
TTYPath=/dev/tty2
TTYReset=yes
TTYVHangup=yes
TTYVTDisallocate=yes
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF
systemctl disable getty@tty2.service 2>/dev/null || true
systemctl daemon-reload
systemctl enable --now tv-log-console.service

##### 4. pure black desktop ###################################################
U="sudo -u chriscoon -H env DISPLAY=:0 XAUTHORITY=/home/chriscoon/.Xauthority XDG_RUNTIME_DIR=/run/user/1000 HOME=/home/chriscoon DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus"
for m in monitor0 monitorHDMI-1 monitorHDMI-2; do
  $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/workspace0/image-style -s 0 --create -t int || true
  $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/workspace0/color-style -s 0 --create -t int || true
  $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/workspace0/color1 \
     -s "0.000000 0.000000 0.000000 1.000000" --create -t string || true
  $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/workspace0/rgba1 \
     -s "0.000000 0.000000 0.000000 1.000000" --create -t string || true
done
pkill -u chriscoon xfdesktop; sleep 2
$U setsid xfdesktop >/dev/null 2>&1 &
sleep 3
echo "=== tv-phase3 done $(date -Is) ==="
