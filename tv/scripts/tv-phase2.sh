#!/usr/bin/env bash
# Phase 2: dark session + Brave/Firefox.  Run as root:  sudo bash /tmp/tv-phase2.sh
set -x
export DEBIAN_FRONTEND=noninteractive
APT="apt-get -o Acquire::ForceIPv4=true -y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold"

echo "=== tv-phase2 start $(date -Is) ==="

##### 1. dark themes #########################################################
$APT install -y --no-install-recommends arc-theme greybird-gtk-theme gnome-themes-extra

##### 2. Firefox from Mozilla's apt repo (Ubuntu's `firefox` is a snap) ######
install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://packages.mozilla.org/apt/repo-signing-key.gpg \
  -o /etc/apt/keyrings/packages.mozilla.org.asc
echo "deb [signed-by=/etc/apt/keyrings/packages.mozilla.org.asc] https://packages.mozilla.org/apt mozilla main" \
  > /etc/apt/sources.list.d/mozilla.list
printf 'Package: *\nPin: origin packages.mozilla.org\nPin-Priority: 1000\n' \
  > /etc/apt/preferences.d/mozilla-firefox
$APT update
$APT install -y firefox

##### 3. Brave ###############################################################
curl -fsSL https://brave-browser-apt-release.s3.brave.com/brave-browser-archive-keyring.gpg \
  -o /usr/share/keyrings/brave-browser-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/brave-browser-archive-keyring.gpg] https://brave-browser-apt-release.s3.brave.com/ stable main" \
  > /etc/apt/sources.list.d/brave-browser-release.list
$APT update
$APT install -y brave-browser

##### 4. system-wide dark GTK (GTK3 + GTK4) ##################################
install -d /etc/gtk-3.0 /etc/gtk-4.0
for v in 3.0 4.0; do
cat > /etc/gtk-$v/settings.ini <<'EOF'
[Settings]
gtk-application-prefer-dark-theme=1
gtk-theme-name=Arc-Dark
gtk-icon-theme-name=Adwaita
EOF
done

##### 5. lightdm greeter dark ################################################
cat > /etc/lightdm/lightdm-gtk-greeter.conf <<'EOF'
[greeter]
theme-name = Arc-Dark
icon-theme-name = Adwaita
background = #1d1d1d
EOF

##### 6. dark browser wrappers ###############################################
cat > /usr/local/bin/chrome-tv <<'EOF'
#!/bin/bash
# Chrome on the TV, fullscreen, VA-API decode, forced dark.
export DISPLAY="${DISPLAY:-:0}"; export XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"
exec /usr/bin/google-chrome-stable \
  --user-data-dir="$HOME/.config/chrome-tv" \
  --ozone-platform=x11 \
  --enable-features=VaapiVideoDecoder,VaapiIgnoreDriverChecks,WebUIDarkMode \
  --disable-features=UseChromeOSDirectVideoDecoder \
  --force-dark-mode \
  --start-fullscreen --password-store=basic \
  --no-first-run --no-default-browser-check --disable-session-crashed-bubble \
  "$@"
EOF
cat > /usr/local/bin/brave-tv <<'EOF'
#!/bin/bash
# Brave on the TV, fullscreen, VA-API decode, forced dark.  Default browser.
export DISPLAY="${DISPLAY:-:0}"; export XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"
exec /usr/bin/brave-browser \
  --ozone-platform=x11 \
  --enable-features=VaapiVideoDecoder,VaapiIgnoreDriverChecks \
  --disable-features=UseChromeOSDirectVideoDecoder \
  --force-dark-mode \
  --start-fullscreen --password-store=basic \
  --no-first-run --no-default-browser-check --disable-session-crashed-bubble \
  "$@"
EOF
cat > /usr/local/bin/firefox-tv <<'EOF'
#!/bin/bash
# Firefox on the TV, fullscreen.  Dark theme comes from the profile's user.js.
export DISPLAY="${DISPLAY:-:0}"; export XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"
exec /usr/bin/firefox --new-window "${@:-about:blank}"
EOF
chmod 0755 /usr/local/bin/chrome-tv /usr/local/bin/brave-tv /usr/local/bin/firefox-tv

##### 7. tv launcher: Brave default, Firefox second, Chrome third ############
cat > /usr/local/bin/tv <<'EOF'
#!/bin/bash
# tv -- what hermina shows on the TV.   Run over SSH as chriscoon.
#   tv netflix          Netflix in the default browser (Brave), fullscreen
#   tv brave [URL]      Brave at URL            (default browser)
#   tv firefox [URL]    Firefox at URL
#   tv chrome [URL]     Chrome at URL
#   tv kodi             Kodi, fullscreen
#   tv desktop          show the XFCE desktop
#   tv off / tv on      screen off / on (DPMS)
#   tv status           resolution, windows, default audio sink
set -u
export DISPLAY="${DISPLAY:-:0}"
export XAUTHORITY="${XAUTHORITY:-$HOME/.Xauthority}"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"

die() { echo "tv: $*" >&2; exit 1; }
have_x() { xset q >/dev/null 2>&1; }
focus() {
  local cls="$1" i
  for i in $(seq 1 40); do
    if wmctrl -lx 2>/dev/null | grep -qi -- "$cls"; then
      wmctrl -x -a "$cls" 2>/dev/null || true; return 0
    fi
    sleep 0.25
  done
  return 1
}

cmd="${1:-status}"; shift || true
have_x || die "no X session on $DISPLAY (is lightdm up?)"

case "$cmd" in
  netflix) brave-tv https://www.netflix.com/browse >/dev/null 2>&1 & focus brave || true ;;
  brave)   brave-tv "${1:-about:blank}"              >/dev/null 2>&1 & focus brave || true ;;
  firefox) firefox-tv "${1:-about:blank}"            >/dev/null 2>&1 & focus firefox || true ;;
  chrome)  chrome-tv  "${1:-about:blank}"            >/dev/null 2>&1 & focus chrome || true ;;
  kodi)    pgrep -x kodi >/dev/null || (kodi >/dev/null 2>&1 &); focus kodi || true ;;
  desktop) wmctrl -k on 2>/dev/null || xdotool key super+d ;;
  off)     xset dpms force off ;;
  on)      xset dpms force on ;;
  status)
    echo "display:  $(xrandr 2>/dev/null | awk '/ connected/{print $1, $3, $4}')"
    echo "windows:"; wmctrl -lx 2>/dev/null | sed 's/^/  /'
    echo "audio:";   pactl info 2>/dev/null | grep -E "Default Sink"
    pactl list short sinks 2>/dev/null | sed 's/^/  /' ;;
  *) sed -n '2,12p' "$0"; exit 2 ;;
esac
EOF
chmod 0755 /usr/local/bin/tv

##### 8. desktop launchers ###################################################
cat > /usr/share/applications/tv-brave.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Brave (TV)
Comment=Brave browser, fullscreen, dark
Exec=/usr/local/bin/brave-tv
Icon=brave-browser
Terminal=false
Categories=Network;WebBrowser;
EOF
cat > /usr/share/applications/tv-firefox.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Firefox (TV)
Comment=Firefox browser, fullscreen
Exec=/usr/local/bin/firefox-tv
Icon=firefox
Terminal=false
Categories=Network;WebBrowser;
EOF
cat > /usr/share/applications/tv-netflix.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Netflix (TV)
Comment=Netflix in the default browser, fullscreen
Exec=/usr/local/bin/brave-tv https://www.netflix.com/browse
Icon=brave-browser
Terminal=false
Categories=AudioVideo;Player;
EOF

echo "=== tv-phase2 install done $(date -Is) ==="
