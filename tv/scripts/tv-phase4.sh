#!/usr/bin/env bash
# Phase 4: pure black desktop that never blanks.
set -x
export DEBIAN_FRONTEND=noninteractive
U="sudo -u chriscoon -H env DISPLAY=:0 XAUTHORITY=/home/chriscoon/.Xauthority XDG_RUNTIME_DIR=/run/user/1000 HOME=/home/chriscoon DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus"

##### 1. a pure black wallpaper file #########################################
convert -size 1920x1080 xc:black /usr/share/backgrounds/tv-black.png
chmod 0644 /usr/share/backgrounds/tv-black.png

##### 2. every monitor x every workspace -> that file, stretched #############
for m in monitor0 monitorHDMI-1 monitorHDMI-2 monitorVGA-1 monitorDP-1 monitorDP-2; do
  for ws in workspace0 workspace1 workspace2 workspace3; do
    $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/$ws/last-image \
        -s /usr/share/backgrounds/tv-black.png --create -t string || true
    $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/$ws/image-style \
        -s 3 --create -t int || true
    $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/$ws/color1 \
        -s "0.000000 0.000000 0.000000 1.000000" --create -t string || true
    $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/$ws/rgba1 \
        -s "0.000000 0.000000 0.000000 1.000000" --create -t string || true
  done
done

##### 3. never blank: power manager + xset + console #########################
$U xfconf-query -c xfce4-power-manager -p /xfce4-power-manager/dpms-enabled -s false --create -t bool || true
$U xfconf-query -c xfce4-power-manager -p /xfce4-power-manager/blank-on-ac -s 0 --create -t int || true
$U xfconf-query -c xfce4-power-manager -p /xfce4-power-manager/dpms-on-ac-sleep -s 0 --create -t uint || true
$U xfconf-query -c xfce4-power-manager -p /xfce4-power-manager/dpms-on-ac-off -s 0 --create -t uint || true
$U xfconf-query -c xfce4-power-manager -p /xfce4-power-manager/inactivity-on-ac -s 0 --create -t uint || true
$U xset s off s noblank -dpms || true

# kernel command line: consoleblank=0, no quiet, no splash
GRUBFILE=/etc/default/grub
NEW='drm.edid_firmware=HDMI-A-1:edid/tv-1080p.bin video=HDMI-A-1:e consoleblank=0'
sed -i "s|^GRUB_CMDLINE_LINUX_DEFAULT=.*|GRUB_CMDLINE_LINUX_DEFAULT=\"$NEW\"|" "$GRUBFILE"
sed -i 's/\(GRUB_CMDLINE_LINUX_DEFAULT="[^"]*\)quiet \?/\1/' "$GRUBFILE"
sed -i 's/\(GRUB_CMDLINE_LINUX_DEFAULT="[^"]*\)splash \?/\1/' "$GRUBFILE"
sed -i 's/\(GRUB_CMDLINE_LINUX_DEFAULT="[^"]*\)  *"/\1"/' "$GRUBFILE"
update-grub 2>&1 | tail -1
grep -E '^GRUB_(CMDLINE_LINUX_DEFAULT|GFXPAYLOAD_LINUX)' "$GRUBFILE"

##### 4. restart xfdesktop so the wallpaper takes ############################
pkill -u chriscoon xfdesktop; sleep 2
$U setsid xfdesktop >/dev/null 2>&1 &
sleep 5

##### 5. check the pixels ####################################################
export DISPLAY=:0 XAUTHORITY=/home/chriscoon/.Xauthority
scrot -o /tmp/black.png
for xy in "1000,700" "500,900" "1800,1000"; do
  echo -n "$xy = "; convert /tmp/black.png -format "%[pixel:p{$xy}]" info:; echo
done
echo "=== tv-phase4 done $(date -Is) ==="
