#!/usr/bin/env bash
# Post-install configuration for the TV/desktop on hermina.
# Run as root AFTER tv-install.sh:  sudo bash /tmp/tv-configure.sh
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
APT="apt-get -o Acquire::ForceIPv4=true -y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold"

echo "=== tv-configure start $(date -Is) ==="
$APT install -y --no-install-recommends wmctrl xdotool

##### 1. Force the HDMI output on at boot, TV or no TV #########################
# video=HDMI-A-1:1920x1080@60e  -> DRM_FORCE_ON: the connector reports
# connected and the mode exists even with no EDID/HPD (TV off or on another
# input).  With the TV on, EDID is still read, so HDMI audio keeps working.
GRUBFILE=/etc/default/grub
PARAM="video=HDMI-A-1:1920x1080@60e"
if grep -q "GRUB_CMDLINE_LINUX_DEFAULT=\"$PARAM\"" "$GRUBFILE"; then
  echo "grub: already set"
else
  cp -n "$GRUBFILE" "${GRUBFILE}.bak-tv" || true
  sed -i "s|^GRUB_CMDLINE_LINUX_DEFAULT=.*|GRUB_CMDLINE_LINUX_DEFAULT=\"$PARAM\"|" "$GRUBFILE"
fi
grep -q "GRUB_GFXPAYLOAD_LINUX=keep" "$GRUBFILE" || echo 'GRUB_GFXPAYLOAD_LINUX=keep' >> "$GRUBFILE"
update-grub

##### 2. Xorg: pin the modesetting driver (Gen12-safe; no old intel DDX) ######
install -d /etc/X11/xorg.conf.d
cat > /etc/X11/xorg.conf.d/10-intel-modesetting.conf <<'EOF'
Section "Device"
    Identifier "Intel Graphics"
    Driver     "modesetting"
EndSection
EOF

##### 3. lightdm: autologin into XFCE, no keyboard, no password ###############
install -d /etc/lightdm/lightdm.conf.d
cat > /etc/lightdm/lightdm.conf.d/50-autologin.conf <<'EOF'
[Seat:*]
autologin-user=chriscoon
autologin-user-timeout=0
autologin-session=xfce
user-session=xfce
EOF
echo /usr/sbin/lightdm > /etc/X11/default-display-manager
systemctl enable lightdm.service
systemctl set-default graphical.target

##### 4. Keep the TV lit: no DPMS blanking, no screensaver ####################
PDIR=/home/chriscoon/.config/xfce4/xfconf/xfce-perchannel-xml
install -d -o chriscoon -g chriscoon "$PDIR"
cat > "$PDIR/xfce4-power-manager.xml" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-power-manager" version="1.0">
  <property name="xfce4-power-manager" type="empty">
    <property name="dpms-enabled" type="bool" value="false"/>
    <property name="blank-on-ac" type="int" value="0"/>
    <property name="dpms-on-ac-sleep" type="uint" value="0"/>
    <property name="dpms-on-ac-off" type="uint" value="0"/>
    <property name="inactivity-on-ac" type="uint" value="0"/>
    <property name="brightness-switch" type="int" value="0"/>
    <property name="brightness-switch-restore-on-exit" type="int" value="1"/>
  </property>
</channel>
EOF
chown chriscoon:chriscoon "$PDIR/xfce4-power-manager.xml"
# install -d created the parent dirs as root; hand the whole tree back
chown -R chriscoon:chriscoon /home/chriscoon/.config

# an autostart entry so the setting survives even if the xml is ignored
install -d -o chriscoon -g chriscoon /home/chriscoon/.config/autostart
cat > /home/chriscoon/.config/autostart/tv-no-blank.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=tv-no-blank
Comment=Keep the TV output awake
Exec=sh -c "xset s off; xset s noblank; xset -dpms"
X-GNOME-Autostart-enabled=true
EOF
chown chriscoon:chriscoon /home/chriscoon/.config/autostart/tv-no-blank.desktop

##### 5. chrome-tv: Chrome, fullscreen, VA-API hardware decode #################
cat > /usr/local/bin/chrome-tv <<'EOF'
#!/bin/bash
# Chrome on the TV: fullscreen, VA-API hardware video decode, HDMI audio.
# Usage: chrome-tv [url ...]
export DISPLAY="${DISPLAY:-:0}"
export XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"
exec /usr/bin/google-chrome-stable \
  --user-data-dir="$HOME/.config/chrome-tv" \
  --ozone-platform=x11 \
  --enable-features=VaapiVideoDecoder,VaapiIgnoreDriverChecks \
  --disable-features=UseChromeOSDirectVideoDecoder \
  --start-fullscreen \
  --password-store=basic \
  --no-first-run --no-default-browser-check \
  --disable-session-crashed-bubble \
  "$@"
EOF
chmod 0755 /usr/local/bin/chrome-tv

##### 6. tv: switch what is on the TV, from an SSH / Hermes session ############
cat > /usr/local/bin/tv <<'EOF'
#!/bin/bash
# tv -- what hermina shows on the TV.
#   tv netflix            Netflix in Chrome, fullscreen
#   tv chrome [URL]       Chrome at URL (default: new tab)
#   tv kodi               Kodi, fullscreen
#   tv desktop            show the XFCE desktop (minimise the kiosk apps)
#   tv off                screen off (DPMS)
#   tv on                 screen on
#   tv status             what is up: resolution, windows, audio sink
# Run over SSH as chriscoon; it finds the local X session by itself.
set -u
export DISPLAY="${DISPLAY:-:0}"
export XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"

die() { echo "tv: $*" >&2; exit 1; }
have_x() { xset q >/dev/null 2>&1; }

focus() { # wait for a window whose class matches $1, then raise it
  local cls="$1" i
  for i in $(seq 1 40); do
    if wmctrl -lx 2>/dev/null | grep -qi -- "$cls"; then
      wmctrl -x -a "$cls" 2>/dev/null || true
      return 0
    fi
    sleep 0.25
  done
  return 1
}

cmd="${1:-status}"; shift || true
have_x || die "no X session on $DISPLAY (is lightdm up?)"

case "$cmd" in
  netflix)
    chrome-tv https://www.netflix.com/browse >/dev/null 2>&1 &
    focus google-chrome || true ;;
  chrome)
    chrome-tv "${1:-about:blank}" >/dev/null 2>&1 &
    focus google-chrome || true ;;
  kodi)
    if ! pgrep -x kodi >/dev/null; then
      (kodi >/dev/null 2>&1 &)
    fi
    focus kodi || true ;;
  desktop)
    wmctrl -k on 2>/dev/null || xdotool key super+d ;;
  off)
    xset dpms force off ;;
  on)
    xset dpms force on ;;
  status)
    echo "display:  $(xrandr 2>/dev/null | awk '/ connected/{print $1, $3, $4}')"
    echo "windows:"; wmctrl -lx 2>/dev/null | sed 's/^/  /'
    echo "audio:";   pactl info 2>/dev/null | grep -E "Server Name|Default Sink"
    pactl list short sinks 2>/dev/null | sed 's/^/  /' ;;
  *)
    sed -n '2,12p' "$0"; exit 2 ;;
esac
EOF
chmod 0755 /usr/local/bin/tv

##### 7. Desktop launchers so the mouse can do it too #########################
cat > /usr/share/applications/tv-netflix.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Netflix (TV)
Comment=Netflix in Chrome, fullscreen
Exec=/usr/local/bin/chrome-tv https://www.netflix.com/browse
Icon=google-chrome
Terminal=false
Categories=AudioVideo;Player;
EOF
cat > /usr/share/applications/tv-kodi.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Kodi (TV)
Comment=Kodi media centre, fullscreen
Exec=kodi
Icon=kodi
Terminal=false
Categories=AudioVideo;Player;
EOF
install -d -o chriscoon -g chriscoon /home/chriscoon/Desktop
for f in tv-netflix tv-kodi; do
  cp "/usr/share/applications/$f.desktop" "/home/chriscoon/Desktop/$f.desktop"
  chmod 0755 "/home/chriscoon/Desktop/$f.desktop"
  chown chriscoon:chriscoon "/home/chriscoon/Desktop/$f.desktop"
done

echo "=== tv-configure done $(date -Is) ==="
