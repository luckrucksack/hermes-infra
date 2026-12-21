// Wire missing scene backgrounds (and broken thumbs) in a world DB for
// Delta Green: Extremophilia module scenes that ship without img/background set.
// Usage: node wire-scene-backgrounds.js <worldDataDir>  (Foundry must be stopped)
const { ClassicLevel } = require('classic-level');

const MOD = 'modules/delta-green-extremophilia';

// scene name -> module asset (relative to module root)
const MAP = {
  'Eyes Only':                     'tiles/Delta_Green_Digital_Asset_Eyes_Only_Background.webp',
  'In the Green Box':              'scenes/Delta_Green_Extremophilia_Scene_In_the_Green_Box.webp',
  'Oakland Pit':                   'scenes/Delta_Green_Extremophilia_Scene_Oakland_Pit.webp',
  'Fungal Child':                  'scenes/Delta_Green_Extremophilia_Scene_Fungal_Child.webp',
  'Extremophilia':                 'scenes/Delta_Green_Extremophilia_Scene_Extremophilia.webp',
  'The Outer Ones':                'scenes/Delta_Green_Extremophilia_Scene_The_Outer_Ones.webp',
  'The Star People':               'scenes/Delta_Green_Extremophilia_Scene_The_Star_People.webp',
  'Benthic Company Floorplan':     'maps/Delta_Green_Extremophilia_Map_Benthic_Company_Floorplan.webp',
  'Devils Tower National Monument':'maps/Delta_Green_Extremophilia_Map_Devils_Tower_National_Monument.webp',
  'Lewis and Clark County':        'maps/Delta_Green_Extremophilia_Map_Lewis_and_Clark_County.webp',
  'Operations Map':                'maps/Delta_Green_Extremophilia_Operations_Map_Montana.webp',
};

// native image dims (px) for scale-fit: name -> [w, h]
const DIMS = {
  'Eyes Only': [1600, 900],
  'In the Green Box': [2315, 1294],
  'Oakland Pit': [1200, 800],
  'Fungal Child': [2100, 1400],
  'Extremophilia': [1275, 3300],
  'The Outer Ones': [4200, 2825],
  'The Star People': [1400, 3622],
  'Benthic Company Floorplan': [2351, 1406],
  'Devils Tower National Monument': [1147, 1330],
  'Lewis and Clark County': [2550, 1650],
  'Operations Map': [3200, 1800],
};

(async () => {
  const dir = process.argv[2];
  if (!dir) { console.error('usage: node wire-scene-backgrounds.js <scenesDataDir>'); process.exit(1); }
  const db = new ClassicLevel(dir, { keyEncoding: 'utf8', valueEncoding: 'utf8' });
  await db.open();

  const batch = [];
  let updated = 0, unmatched = 0;
  for await (const [k, v] of db.iterator({ keys: true, values: true })) {
    if (k.includes('.')) continue;          // skip embedded children
    let d; try { d = JSON.parse(v); } catch { continue; }
    const img = MAP[d.name];
    if (!img) { if (d.name !== 'Foundry Virtual Tabletop') unmatched++; continue; }
    const [iw, ih] = DIMS[d.name];
    const sx = +(d.width / iw), sy = +(d.height / ih);
    const bg = {
      src: `${MOD}/${img}`,
      tint: '#ffffff', rotation: 0,
      offsetX: 0, offsetY: 0,
      scaleX: sx, scaleY: sy,
    };
    d.background = bg;      // v12+ Scene.background
    d.img = `${MOD}/${img}`; // legacy field kept for compat
    d.thumb = `${MOD}/${img}`; // fix broken worlds/test/... thumbnail
    batch.push({ type: 'put', key: k, value: JSON.stringify(d) });
    updated++;
  }
  await db.batch(batch);
  await db.close();
  console.log(`wired ${updated} scene background(s); unmatched non-default scenes: ${unmatched}`);
})().catch(e => { console.error('ERR:', e.message); process.exit(1); });
