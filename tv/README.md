# hermina on the TV: desktop, browsers, streaming

hermina is the BOSGAME B100 (Intel N100, 15 GiB RAM) that used to be a headless
Ubuntu server. It now drives the living-room TV over HDMI and is still the
house DNS box. It is meant to be driven from the phone through Hermes; the
keyboard and mouse at the TV are the fallback.

- Host: `hermina`, 192.168.86.181 (secondary) / 192.168.86.251 (primary), SSH as `chriscoon`
- OS: Ubuntu 24.04.5 LTS (Noble Numbat), kernel 6.8.0-163-generic, x86-64
- GPU: Intel Alder Lake-N UHD (i915, `card1`, `renderD128`)
- TV connector: `HDMI-A-1` (X name `HDMI-1`), TV identifies as `E500i-A1`

Everything here is reversible; the undo for each piece is in "How to undo".

---

## 1. The display comes up whether or not the TV is on

    /etc/default/grub
    GRUB_CMDLINE_LINUX_DEFAULT="drm.edid_firmware=HDMI-A-1:edid/tv-1080p.bin video=HDMI-A-1:e consoleblank=0"
    GRUB_GFXPAYLOAD_LINUX=keep

Two pieces, both needed:

- `drm.edid_firmware=HDMI-A-1:edid/tv-1080p.bin` supplies the TV's own 256-byte
  EDID (copied from `/sys/class/drm/card1-HDMI-A-1/edid` while the TV was on,
  saved to `/lib/firmware/edid/tv-1080p.bin`). The parameter belongs to the
  **`drm`** module; `drm_kms_helper.edid_firmware=...` is silently ignored on
  this kernel.
- `video=HDMI-A-1:e` is `DRM_FORCE_ON`: the connector reports connected with no
  hotplug detect. An EDID override alone does **not** force a disconnected
  connector up; `force` is what does it.

Together the output is 1920x1080 with the TV's own modes and audio, whether the
TV is powered on, off, or sitting on another input.

Proof, from a test boot with the same two parameters pointed at `HDMI-A-2`,
which has nothing plugged into it:

    [drm] forcing HDMI-A-2 connector on
    card1-HDMI-A-2  connected
    /sys/class/drm/card1-HDMI-A-2/modes -> 1920x1080
    xrandr: HDMI-2 connected 1920x1080+1920+0 ... 1095mm x 616mm

Without the EDID override the same forced connector comes up at 1024x768, so
the override is what makes the no-display case 1080p rather than a fallback
mode. If the TV is ever replaced, re-copy its EDID:

    sudo cp /sys/class/drm/card1-HDMI-A-1/edid /lib/firmware/edid/tv-1080p.bin

Xorg uses the in-kernel modesetting driver, pinned so the old Intel DDX
(known bad on Gen12) is never picked:

    /etc/X11/xorg.conf.d/10-intel-modesetting.conf
    Section "Device"
        Identifier "Intel Graphics"
        Driver     "modesetting"
    EndSection

## 2. The session starts on its own, no keyboard

`lightdm` autologs in `chriscoon` and starts XFCE on tty7:

    /etc/lightdm/lightdm.conf.d/50-autologin.conf
    [Seat:*]
    autologin-user=chriscoon
    autologin-user-timeout=0
    autologin-session=xfce
    user-session=xfce

`systemctl set-default graphical.target`; `/etc/systemd/system/display-manager.service`
points at lightdm. Nothing is typed at boot.

**The screen never goes dark on its own**, in four places:

- `consoleblank=0` on the kernel command line (the text console never blanks)
- `xset s off; xset s noblank; xset -dpms` from
  `~/.config/autostart/tv-no-blank.desktop`
- `~/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-power-manager.xml`:
  `dpms-enabled=false`, `blank-on-ac=0`, `dpms-on-ac-sleep/off=0`,
  `inactivity-on-ac=0`
- no screensaver is installed at all

`tv off` / `tv on` still turn the panel off by hand.

## 3. Dark, and black

- Desktop background: pure black (`#000000`), no wallpaper image. A generated
  `/usr/share/backgrounds/tv-black.png` is set as `last-image` with
  `image-style=3` (stretched) for every monitor x workspace, and `color1` is
  `0 0 0 1`. Setting `color1` alone did not take; xfdesktop kept painting the
  packaged `xfce-shapes.svg`, so the file-based route is the one that works.
- GTK3 + GTK4 system defaults: `/etc/gtk-3.0/settings.ini` and
  `/etc/gtk-4.0/settings.ini` set `gtk-application-prefer-dark-theme=1` and
  `gtk-theme-name=Arc-Dark`.
- XFCE: `xsettings /Net/ThemeName = Arc-Dark`, `xfwm4 /general/theme = Arc-Dark`,
  notification theme `Smoke`, `lightdm-gtk-greeter` also Arc-Dark.
- Browsers: `--force-dark-mode` in the `brave-tv` / `chrome-tv` wrappers (so web
  pages come out dark, not just the toolbar); Firefox gets dark prefs in
  `user.js` in its profile (`browser.theme.content-theme=0`,
  `extensions.activeThemeID=firefox-compact-dark@mozilla.org`).
- Kodi's default skin (Estuary) is dark already.

Firefox's profile lives at `~/.config/mozilla/firefox/*.default-release`
(XDG layout), **not** `~/.mozilla/firefox` - the dark prefs have to go in the
former.

## 4. Watching the machine work

`quiet` and `splash` are not on the command line, and `GRUB_GFXPAYLOAD_LINUX=keep`
keeps the framebuffer console, so the boot text stays on screen. The console
font is Terminus 16x32 (`/etc/default/console-setup`) so it is readable on a TV.

`tv-log-console.service` owns tty2 and streams the journal to it:

    ExecStart=/usr/bin/journalctl -f -n 200 -o short-precise
    StandardInput=tty / StandardOutput=tty / TTYPath=/dev/tty2

Ctrl+Alt+F2 shows the log scrolling. The desktop keeps tty7
(`Xorg -novtswitch vt7`), so flipping to the console does not disturb it.

## 5. Browsers and streaming

| Browser | Package | Why | Netflix |
|---|---|---|---|
| Brave | `brave-browser` 1.101.68 (Brave apt repo) | **default web browser**; Chromium engine, blocks ads/trackers | **no** |
| Firefox | `firefox` 162.0.2 (Mozilla apt repo, the deb, not the snap) | second | not verified |
| Chrome | `google-chrome-stable` 159.0.8154.112 (Google apt repo) | the DRM browser | **yes** |

**Brave cannot play Netflix on Linux.** Brave for Linux ships no Widevine CDM
and does not register the component that fetches one; Chrome's own log line
when Brave starts is

    VERBOSE1:chrome/common/media/cdm_registration.cc:223] Widevine enabled but no library found

Copying Chrome's CDM into Brave's profile directory does not help either (it is
not where Chromium looks). So `tv netflix` uses **Chrome**, which bundles
Widevine 4.10.3112.0 and reports `Status: Up-to-date` in `chrome://components`.
Brave stays the default handler for everything else: links, browsing, YouTube.

Brave is the default handler via `xdg-settings set default-web-browser
brave-browser.desktop`, `~/.config/mimeapps.list`, XFCE `helpers.rc`,
`update-alternatives x-www-browser`, and a user-level
`~/.local/share/applications/brave-browser.desktop` that runs `brave-tv` so a
clicked link opens dark and fullscreen.

Hardware video decode (VA-API) is on: `intel-media-va-driver-non-free` +
`vainfo` show the iHD driver and `VAProfileH264High: VAEntrypointVLD`, and
Chrome's `chrome://gpu` reports `Video Decode: Hardware accelerated` with
`GPU0: ANGLE (Intel, Mesa Intel(R) Graphics (ADL-N), OpenGL 4.6 ... Mesa 25.2.8)`.
The wrappers pass `--enable-features=VaapiVideoDecoder,VaapiIgnoreDriverChecks`.

Audio goes out over HDMI. The default sink is
`alsa_output.pci-0000_00_1f.3.hdmi-stereo` (the TV identifies as `E500i-A1`),
chosen with `pactl set-card-profile ... output:hdmi-stereo` and
`pactl set-default-sink`, which WirePlumber remembers.

Resolution ceiling: **1080p**. Netflix caps Linux browsers at 1080p; 4K needs a
platform with a 4K DRM path (a TV app or a streaming stick). hermina drives the
TV at 1920x1080@60.

## 6. Kodi

`kodi` (2:20.5, Ubuntu universe) is the open-source Roku equivalent: a
TV-shaped, remote-friendly menu for local files and addons. It is not a Netflix
client; the community Netflix addon is unofficial and fragile, so streaming
services go through Chrome. There is no local library on hermina yet, so Kodi
is useful mainly for files on a USB disk or a network share. Jellyfin was
considered and not installed: it is a media *server* for serving a library to
other devices, which is a different job and adds a service to keep alive.

## 7. Driving it from the phone

One script, `/usr/local/bin/tv`:

    tv netflix          Netflix in Chrome, fullscreen
    tv brave [URL]      Brave at URL      (default browser, dark, ad-blocking)
    tv firefox [URL]    Firefox at URL
    tv chrome [URL]     Chrome at URL
    tv kodi             Kodi, fullscreen
    tv desktop          show the XFCE desktop
    tv off / tv on      screen off / on
    tv status           resolution, open windows, default audio sink

It finds the X session by itself (`DISPLAY=:0`, `~/.Xauthority`), so it works
from any SSH session. From the phone, through Hermes:

    ssh -i ~/.ssh/hermes_b100_ed25519 chriscoon@192.168.86.181 tv netflix
    ssh -i ~/.ssh/hermes_b100_ed25519 chriscoon@192.168.86.181 tv kodi
    ssh -i ~/.ssh/hermes_b100_ed25519 chriscoon@192.168.86.181 tv status

hermina also runs its own Hermes gateway (`hermes-gateway.service`, plus
`hermes-memory-gateway.service`, both owned by the migration workstream), so
Hermes running *on* hermina can call `/usr/local/bin/tv` directly with no SSH.

The box's Tailscale node is currently logged out (`tailscale status` says
`NeedsLogin`), so off-LAN phone control over Tailscale is not available today;
on the LAN, SSH works.

## 8. What it costs

Measured with `free -m`, `used` column, same boot:

| state | used |
|---|---|
| OS + AdGuard Home + Unbound + tailscaled + nftables + ssh (no desktop) | ~1.9 GB |
| the same, with the XFCE session up and idle | ~2.1 GB |

So the graphical session costs about **195 MB at idle** (Xorg, xfwm4, xfdesktop,
xfce4-panel, xfce4-session, PipeWire/WirePlumber, lightdm). The larger figure
includes hermina's own Hermes gateway, which is not part of this work. Running
apps add their own: Chrome ~400 MB, Kodi ~400 MB.

Disk: the whole desktop + browsers + Kodi install is roughly 2.5 GB.

## 9. How to undo

    # session / autologin
    sudo systemctl disable lightdm && sudo systemctl set-default multi-user.target
    sudo rm /etc/lightdm/lightdm.conf.d/50-autologin.conf
    # kernel command line (forced output, EDID override, consoleblank)
    sudo sed -i 's|^GRUB_CMDLINE_LINUX_DEFAULT=.*|GRUB_CMDLINE_LINUX_DEFAULT=""|' /etc/default/grub
    sudo sed -i '/^GRUB_GFXPAYLOAD_LINUX=/d' /etc/default/grub
    sudo update-grub
    sudo rm /lib/firmware/edid/tv-1080p.bin
    # log console
    sudo systemctl disable --now tv-log-console.service
    sudo rm /etc/systemd/system/tv-log-console.service && sudo systemctl daemon-reload
    # xorg / dark / wallpaper
    sudo rm /etc/X11/xorg.conf.d/10-intel-modesetting.conf
    sudo rm -rf /etc/gtk-3.0 /etc/gtk-4.0 /usr/share/backgrounds/tv-black.png
    # scripts
    sudo rm /usr/local/bin/tv /usr/local/bin/brave-tv /usr/local/bin/chrome-tv /usr/local/bin/firefox-tv
    # browsers + repos
    sudo rm /etc/apt/sources.list.d/{google-chrome,brave-browser-release,mozilla}.list
    sudo rm /etc/apt/keyrings/packages.mozilla.org.asc \
            /usr/share/keyrings/{google-chrome,brave-browser-archive-keyring}.gpg
    sudo apt-get remove --purge google-chrome-stable brave-browser firefox
    # desktop
    sudo apt-get remove --purge xfce4 xfce4-terminal lightdm lightdm-gtk-greeter kodi \
         xserver-xorg-core xserver-xorg-input-libinput fbcat
    sudo apt-get autoremove

Nothing above touches AdGuard Home, Unbound, nftables, tailscaled or hermina's
own Hermes units; the DNS path is untouched by this work.

## 10. Evidence

`verification.md` in this directory has the command output and the screenshots
captured on the day.
