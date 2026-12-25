# hermina TV/desktop: verification log

Captured 2026-12-24 on hermina. Every line below is real command output from
the box, not a config file read.

## Display comes up with no display attached

Test boot with the EDID override and the force pointed at `HDMI-A-2`, which has
nothing plugged into it:

```
$ cat /proc/cmdline
BOOT_IMAGE=/boot/vmlinuz-6.8.0-163-generic root=UUID=... ro
drm.edid_firmware=HDMI-A-1:edid/tv-1080p.bin,HDMI-A-2:edid/tv-1080p.bin
video=HDMI-A-1:e video=HDMI-A-2:e

$ sudo dmesg | grep -i forcing
[    4.978525] [drm] forcing HDMI-A-1 connector on
[    4.978697] [drm] forcing HDMI-A-2 connector on

$ for f in /sys/class/drm/*/status; do echo -n "$(basename $(dirname $f)) "; cat $f; done
card1-DP-1 disconnected
card1-DP-2 disconnected
card1-HDMI-A-1 connected
card1-HDMI-A-2 connected          <- nothing is plugged into this one

$ sudo cat /sys/class/drm/card1-HDMI-A-2/modes | head -3
1920x1080
1920x1080
1920x1080

$ DISPLAY=:0 xrandr
Screen 0: minimum 320 x 200, current 3840 x 1080, maximum 16384 x 16384
HDMI-1 connected primary 1920x1080+0+0 ... 1095mm x 616mm
HDMI-2 connected 1920x1080+1920+0 ... 1095mm x 616mm
```

Final boot, TV on, production command line:

```
$ cat /proc/cmdline
... ro drm.edid_firmware=HDMI-A-1:edid/tv-1080p.bin video=HDMI-A-1:e consoleblank=0

$ DISPLAY=:0 xrandr | grep -E '^Screen|connected'
Screen 0: minimum 320 x 200, current 1920 x 1080, maximum 16384 x 16384
HDMI-1 connected primary 1920x1080+0+0 (normal left inverted right x axis y axis) 1095mm x 616mm
DP-1 disconnected
DP-2 disconnected
HDMI-2 disconnected
```

## Session, and the services it must not disturb

```
$ systemctl is-active AdGuardHome unbound tailscaled nftables ssh lightdm tv-log-console
active
active
active
active
active
active
active

$ sudo ss -lntup | grep -E ':53 |:3000|:22 '
udp UNCONN 0 0 *:53    users:(("AdGuardHome",pid=1043,fd=11))
tcp LISTEN 0 4096 *:3000 users:(("AdGuardHome",pid=1043,fd=12))
tcp LISTEN 0 4096 *:53   users:(("AdGuardHome",pid=1043,fd=13))
tcp LISTEN 0 4096 0.0.0.0:22 users:(("sshd",pid=1496,fd=3),("systemd",pid=1,fd=96))
```

DNS answered from the Mac, after the desktop install and after every reboot:

```
$ dig +short @192.168.86.181 example.com A
172.66.147.243
$ dig +short @192.168.86.251 example.com A
172.66.147.243
```

## Dark session and black desktop

Pixel sampled from a live screenshot of the desktop:

```
$ scrot -o /tmp/final-desk.png
$ convert /tmp/final-desk.png -format '%[pixel:p{1200,800}]' info:
srgb(0,0,0)
```

Theme values read back from the running session:

```
$ xfconf-query -c xsettings -p /Net/ThemeName
Arc-Dark
$ xfconf-query -c xfwm4 -p /general/theme
Arc-Dark
$ xdg-settings get default-web-browser
brave-browser.desktop
```

Screenshots in `screenshots/`:

- `desktop-black.png` - the desktop: pure black background, dark panel, the
  launchers (File System, Home, Kodi (TV), Netflix (TV), Firefox (TV),
  Brave (TV), Chrome (TV)).
- `console-journal.png` - tty2, `journalctl -f` scrolling.

## DRM path

```
$ google-chrome-stable --version
Google Chrome 159.0.8154.112

$ brave-browser --version
Brave Browser 159.1.101.68

$ firefox --version
Mozilla Firefox 162.0.2
```

Widevine, as Chrome itself reports it (`chrome://components`, read off the
screen):

```
Widevine Content Decryption Module - Version: 4.10.3112.0
Status - Up-to-date
```

Hardware decode, as Chrome itself reports it (`chrome://gpu`):

```
Graphics Feature Status
  Canvas: Hardware accelerated
  Compositing: Hardware accelerated
  Rasterization: Hardware accelerated
  Video Decode: Hardware accelerated
  Video Encode: Software only. Hardware acceleration disabled
  WebGL: Hardware accelerated
  WebGL2: Hardware accelerated
Driver Information
  GPU0: VENDOR=0x8086 [Google Inc. (Intel)], DEVICE=0x46d1
        [ANGLE (Intel, Mesa Intel(R) Graphics (ADL-N), OpenGL 4.6
        (Core Profile) Mesa 25.2.8 (Ubuntu 24.04.5))]
```

VA-API driver on the box:

```
$ vainfo --display drm --device /dev/dri/renderD128
libva info: Trying to open /usr/lib/x86_64-linux-gnu/dri/iHD_drv_video.so
libva info: va_openDriver() returns 0
vainfo: Driver version: Intel iHD driver for Intel(R) Gen Graphics - 24.1.0
      VAProfileH264High               : VAEntrypointVLD
      VAProfileHEVCMain               : VAEntrypointVLD
      VAProfileVP9Profile0            : VAEntrypointVLD
```

Netflix: the sign-in page renders in both Chrome and Brave, with no
"browser not supported" or DRM error. A title could not be played because
there is no Netflix login on the box yet.

Brave's missing CDM, from Brave's own log:

```
VERBOSE1:chrome/common/media/cdm_registration.cc:223] Widevine enabled but no library found
```

(and no `WidevineCdm` component is registered for download; the directory stays
empty)

## Audio

```
$ pactl info | grep 'Default Sink'
Default Sink: alsa_output.pci-0000_00_1f.3.hdmi-stereo
$ aplay -l
card 0: PCH [HDA Intel PCH], device 3: HDMI 0 [E500i-A1]
```

Sink state was `RUNNING` while Kodi held it open, i.e. the audio actually went
to the TV, not just to a configured default.

## The launcher

```
$ tv status
display:  HDMI-1 primary 1920x1080+0+0
windows:
  0x00c00003 -1 xfce4-panel.Xfce4-panel  hermina xfce4-panel
  0x00a00054 -1 xfdesktop.Xfdesktop   hermina Desktop
audio:
Default Sink: alsa_output.pci-0000_00_1f.3.hdmi-stereo
  47  alsa_output.pci-0000_00_1f.3.hdmi-stereo  PipeWire  s32le 2ch 48000Hz  SUSPENDED

$ tv netflix     # -> wmctrl: google-chrome ... "Netflix - Google Chrome"
$ tv kodi        # -> wmctrl: Kodi.Kodi ... "Kodi"
$ tv brave https://www.netflix.com/login  # -> brave-browser ... "Netflix - Brave"
```

## RAM

`free -m`, `used` column, same boot, browsers and Kodi closed:

```
with the XFCE session up:        2101 MB
with lightdm stopped:            1906 MB
```

Desktop cost at idle: about **195 MB**.

## Boot text and the log console

```
$ cat /sys/module/kernel/parameters/consoleblank
0
$ grep GRUB_CMDLINE_LINUX_DEFAULT /etc/default/grub
GRUB_CMDLINE_LINUX_DEFAULT="drm.edid_firmware=HDMI-A-1:edid/tv-1080p.bin video=HDMI-A-1:e consoleblank=0"
```

No `quiet`, no `splash`. tty2 contents, read straight off the console:

```
$ sudo cat /dev/vcs2 | tail -4
Dec 24 16:44:04.960631 hermina systemd-resolved[674]: Clock change detected. Flushing caches.
Dec 24 16:44:04.960727 hermina systemd-timesyncd[695]: Contacted time server 185.125.190.58:123 (ntp.ubuntu.com).
Dec 24 16:44:05.587044 hermina tailscaled[971]: logtail: upload succeeded after 1 failures and 37s
Dec 24 16:44:23.196103 hermina sshd[2138]: Accepted publickey for chriscoon from 192.168.86.82 port 53139 ssh2
```
