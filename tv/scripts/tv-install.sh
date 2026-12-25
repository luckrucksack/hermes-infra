#!/usr/bin/env bash
# TV/desktop install for hermina (BOSGAME B100, Ubuntu 24.04.5, Intel N100)
# Idempotent-ish. Run as root: sudo bash /tmp/tv-install.sh
set -x
export DEBIAN_FRONTEND=noninteractive
APT="apt-get -o Acquire::ForceIPv4=true -y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold"

echo "=== tv-install start $(date -Is) ==="
$APT update

# --- base tools
$APT install -y --no-install-recommends curl ca-certificates gnupg

# --- X + XFCE + lightdm + audio + VA-API + Kodi
# --no-install-recommends deliberately: it keeps xserver-xorg-video-intel (old
# DDX, bad on Gen12) out; we pin Driver "modesetting" instead.
$APT install -y --no-install-recommends \
  xserver-xorg-core xserver-xorg-input-libinput xinit x11-xserver-utils x11-utils \
  xfce4 xfce4-terminal xfce4-power-manager xfce4-notifyd xfce4-screenshooter \
  thunar tumbler xdg-user-dirs \
  lightdm lightdm-gtk-greeter dbus-x11 \
  fonts-dejavu-core fonts-liberation fonts-noto-color-emoji \
  libgl1-mesa-dri mesa-utils \
  scrot imagemagick \
  alsa-utils pipewire-audio wireplumber \
  intel-media-va-driver-non-free vainfo \
  kodi

# --- Google Chrome (deb, bundled Widevine; free software)
install -d -m 0755 /usr/share/keyrings
curl -fsSL https://dl.google.com/linux/linux_signing_key.pub \
  | gpg --dearmor --yes -o /usr/share/keyrings/google-chrome.gpg
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/google-chrome.gpg] https://dl.google.com/linux/chrome/deb/ stable main" \
  > /etc/apt/sources.list.d/google-chrome.list
$APT update
$APT install -y google-chrome-stable

echo "=== tv-install done $(date -Is) ==="
