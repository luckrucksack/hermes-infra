# Adding a model to the WebUI model dropdown

Detail behind the model-picker section of SKILL.md.

The model picker in Hermex draws from two sources: a hardcoded HTML `<select>` for the composer (initial render) and a dynamic dropdown populated by `/api/models`. To make a new model appear in both, update three things, then restart:

1. **Config alias** — `hermes config set model.aliases.<name> <provider/model-slug>`.
   The backend `/api/models` endpoint reads aliases from config and serves them as dropdown options.
2. **Hardcoded composer select** — add an `<option>` to `<select id="modelSelect">` in `static/index.html`, nested under the appropriate `<optgroup>`.
3. **Label map** — add the slug→label pair to `STATIC_LABELS` in the `getModelLabel()` function in `static/ui.js`. Without this, the dynamic dropdown shows the raw slug instead of a clean name.
4. **Restart the WebUI** — `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui` (or kill + re-launch the server process outside launchd).
