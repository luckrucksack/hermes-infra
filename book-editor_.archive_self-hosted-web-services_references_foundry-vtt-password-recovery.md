# Foundry VTT Password Recovery

Use when the Foundry VTT admin or world/Gamemaster password is lost.

## Admin password (Setup/Configuration access)

The admin password for Foundry's setup panel is stored as a **salted SHA-512 hash** in:

```
~/Library/Application Support/FoundryVTT/Config/admin.txt
```

### Reset

1. Stop Foundry VTT (kill the node process).
2. Delete the file: `rm "<dataPath>/Config/admin.txt"`
   Optionally backup first: `cp admin.txt admin.txt.bak`
3. Restart Foundry VTT. It will recreate `admin.txt` when you save a new password from the **Configure** panel.
4. Access `http://localhost:30000/setup` (or however Foundry is configured). Since there's no admin password set, you'll get straight into Setup.
5. Go to **Configure**, set a new **Administrator Password**, click **Save Application Configuration**, and restart Foundry.

## World / Gamemaster user password

User accounts per world are stored in **LevelDB** databases under:

```
<dataPath>/Data/worlds/<world-id>/data/users/
```

Each world has its own LevelDB directory (e.g. `delta-green`, `deltagreen`). The Gamemaster user record contains a `"password"` field with a hashed value.

### Reset

#### Method A: Delete the users database (fastest, minimal data loss)

1. Stop Foundry VTT.
2. Delete the users LevelDB: `rm -rf "<dataPath>/Data/worlds/<world-id>/data/users/"`
3. Restart Foundry VTT.
4. Open the world — Foundry recreates the Gamemaster user with no password. You can set a new one from the Setup panel.

**Loses only**: user accounts, user-specific settings, hotbar configs. All actors, scenes, items, journals, etc. are preserved in their own databases.

#### Method B: Edit the LevelDB directly via a script

Requires Foundry's bundled `classic-level` module:

```js
const { ClassicLevel } = require('/Applications/FoundryVTT.app/Contents/Resources/app/node_modules/classic-level');
const path = '<dataPath>/Data/worlds/<world-id>/data/users';

async function main() {
  const db = new ClassicLevel(path, { valueEncoding: 'binary', keyEncoding: 'binary' });
  for await (const key of db.keys()) {
    const value = await db.get(key);
    const valStr = value.toString('utf8');
    if (valStr.includes('"name":"Gamemaster"')) {
      const parsed = JSON.parse(valStr.match(/\{.*"name":"Gamemaster".*\}/)[0]);
      parsed.password = '';
      parsed.salt = '';
      const newVal = valStr.replace(JSON.parse(valStr.match(/\{.*"name":"Gamemaster".*\}/)[0]), parsed);
      await db.put(key, Buffer.from(newVal, 'utf8'));
      console.log('Cleared Gamemaster password');
    }
  }
  await db.close();
}
main().catch(console.error);
```

## Config location

Default data path on this machine: `~/Library/Application Support/FoundryVTT`

The `options.json` at `<dataPath>/Config/options.json` has a `"world"` key that sets the auto-launch world. Setting it to `null` makes Foundry boot to the Setup panel instead of a specific world — useful for admin access when you're locked out.

## Pitfalls

- **Foundry locks its data directory.** If you kill and restart too fast, the new process gets "Foundry VTT cannot start in this directory which is already locked by another process." Wait until the port is freed (`lsof -i :<port>`) before restarting.
- **License verification can fail** after restart if the license signature doesn't match the config. Check `Logs/error.*.log` for "Software license verification failed." If this happens, the `Config/license.json` may need to be revalidated by re-entering the license key in Setup > Configure.
- **Mac App Translocation**: If Foundry was launched via a `.app` bundle that macOS translocated, the binary path includes `/private/var/folders/.../AppTranslocation/...`. Running `node /Applications/FoundryVTT.app/Contents/Resources/app/main.js` directly (bypassing the bundle) avoids this issue entirely.