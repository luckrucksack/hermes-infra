#!/bin/bash
# notify.sh — one short line to his phone, or a macOS banner if that path is down.
#
# Sourced, not run: `notify "Title" "Body"`. Delivery is `hermes send` (bot token,
# no gateway needed, no LLM) to the Discord home channel — the surface he actually
# reads — with the macOS banner as the fallback. The banner is off unless
# display.mac_notifications is 'on' in config.yaml, so on this machine the
# fallback is normally a no-op. Never fails the caller: a notification that
# cannot be delivered must not stop the work that produced it.
notify() {
    local title="${1:-Hermes}" body="${2:-}"
    if "$HOME/.hermes/bin/timeout" 60 hermes send --to discord -q \
            --subject "$title" "$body" >/dev/null 2>&1; then
        return 0
    fi
    # The banner used to be the fallback that put every one of these lines on
    # his screen. It is mac-banner's decision now, not this function's: banners
    # are off unless display.mac_notifications is 'on' in config.yaml.
    "$HOME/.hermes/bin/mac-banner" "$title" "$body" >/dev/null 2>&1
    return 0
}
