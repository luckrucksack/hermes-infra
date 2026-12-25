#!/usr/bin/env bash
# Dark session + browser defaults.  Run as root AFTER tv-phase2.sh.
set -x
U="sudo -u chriscoon -H env DISPLAY=:0 XAUTHORITY=/home/chriscoon/.Xauthority XDG_RUNTIME_DIR=/run/user/1000 HOME=/home/chriscoon DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus"

##### 1. XFCE dark theme #####################################################
$U xfconf-query -c xsettings -p /Net/ThemeName -s "Arc-Dark" || true
$U xfconf-query -c xsettings -p /Net/IconThemeName -s "Adwaita" || true
$U xfconf-query -c xfwm4 -p /general/theme -s "Arc-Dark" || true
$U xfconf-query -c xfce4-notifyd -p /theme -s "Smoke" || true
$U xfconf-query -c xsettings -p /Gtk/DecorationLayout -s "menu:minimize,maximize,close" || true

##### 2. solid dark wallpaper ################################################
for m in monitor0 monitorHDMI-1 monitorHDMI-2 monitorVGA-1; do
  $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/workspace0/image-style -s 0 --create -t int || true
  $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/workspace0/color-style -s 0 --create -t int || true
  $U xfconf-query -c xfce4-desktop -p /backdrop/screen0/$m/workspace0/color1 \
      -s "0.114 0.114 0.114 1.000000" --create -t string || true
done

##### 3. Firefox: dark theme #################################################
$U firefox --headless --screenshot /tmp/ff-init.png about:blank >/dev/null 2>&1 || true
sleep 2
PROF=$(find /home/chriscoon/.config/mozilla/firefox -maxdepth 1 -type d -name '*.default*' 2>/dev/null | head -1)
if [ -n "$PROF" ]; then
cat > "$PROF/user.js" <<'EOF'
user_pref("ui.systemUsesDarkTheme", 1);
user_pref("browser.theme.content-theme", 0);
user_pref("browser.theme.toolbar-theme", 0);
user_pref("extensions.activeThemeID", "firefox-compact-dark@mozilla.org");
user_pref("layout.css.prefers-color-scheme.content-override", 0);
user_pref("browser.in-content.dark-mode", true);
user_pref("browser.startup.page", 1);
user_pref("browser.startup.homepage", "about:blank");
EOF
chown -R chriscoon:chriscoon /home/chriscoon/.mozilla
echo "firefox profile: $PROF"
else
  echo "firefox profile not found"
fi

##### 4. Brave is the default web browser ####################################
install -d -o chriscoon -g chriscoon /home/chriscoon/.local/share/applications
if [ -f /usr/share/applications/brave-browser.desktop ]; then
  sed 's|^Exec=.*|Exec=/usr/local/bin/brave-tv %U|' \
      /usr/share/applications/brave-browser.desktop \
    > /home/chriscoon/.local/share/applications/brave-browser.desktop
  chown chriscoon:chriscoon /home/chriscoon/.local/share/applications/brave-browser.desktop
fi
install -d -o chriscoon -g chriscoon /home/chriscoon/.config
cat > /home/chriscoon/.config/mimeapps.list <<'EOF'
[Default Applications]
x-scheme-handler/http=brave-browser.desktop
x-scheme-handler/https=brave-browser.desktop
text/html=brave-browser.desktop
application/xhtml+xml=brave-browser.desktop
EOF
cat > /home/chriscoon/.config/xfce4/helpers.rc <<'EOF'
WebBrowser=brave-browser
TerminalEmulator=xfce4-terminal
EOF
chown -R chriscoon:chriscoon /home/chriscoon/.config/mimeapps.list /home/chriscoon/.config/xfce4/helpers.rc
$U xdg-settings set default-web-browser brave-browser.desktop || true
update-alternatives --set x-www-browser /usr/bin/brave-browser 2>/dev/null || true
update-alternatives --set gnome-www-browser /usr/bin/brave-browser 2>/dev/null || true

##### 5. desktop launchers, incl. Brave and Firefox ##########################
install -d -o chriscoon -g chriscoon /home/chriscoon/Desktop
for f in tv-netflix tv-kodi tv-brave tv-firefox; do
  cp "/usr/share/applications/$f.desktop" "/home/chriscoon/Desktop/$f.desktop"
  chmod 0755 "/home/chriscoon/Desktop/$f.desktop"
  chown chriscoon:chriscoon "/home/chriscoon/Desktop/$f.desktop"
done

##### 6. restart the desktop pieces that read the theme ######################
pkill -u chriscoon xfce4-panel; pkill -u chriscoon xfdesktop; pkill -u chriscoon xfsettingsd
sleep 2
$U setsid xfsettingsd  >/dev/null 2>&1 &
sleep 1
$U setsid xfdesktop    >/dev/null 2>&1 &
$U setsid xfce4-panel  >/dev/null 2>&1 &
sleep 5
echo "=== tv-dark done $(date -Is) ==="
