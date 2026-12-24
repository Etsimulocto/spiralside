# CLAUDE.md — Spiralside

Context file for AI-assisted sessions (Claude Code, Claude Projects).
Last verified against production: **July 3, 2026** (BloomStudio section: Dec 20, 2026). If this file and the live
site disagree, the live site wins — fetch the deployed file before patching.

---

## WHAT THIS IS

**Spiralside** (spiralside.com) — a browser-first, local-first multi-agent
creative OS. Core loop: **Make → Remember → Share**. A crew of AI characters
(Sky, Cold, Monday, GRIT) plus a user-created "You card." Sky is the demo,
the default, the showroom — users forge their own characters; it's their
story, their team, their world.

Original IP: **Bloomcore / Spiral City** (Sky, Monday, Cold, GRIT, Architect, Cat).

Sole developer: **Architect** (GitHub: Etsimulocto, org: quarterbitgames).

---

## STACK (current, verified)

| Layer     | Service                                              | Repo / local path              |
|-----------|------------------------------------------------------|--------------------------------|
| Frontend  | Vercel → spiralside.com                              | Etsimulocto/spiralside → `~/spiralside` |
| Backend   | Railway FastAPI → web-production-4e6f3.up.railway.app | Etsimulocto/spiralside-api → `~/spiralside-api` |
| DB/Auth   | Supabase (project `qfawusrelwthxabfbglg`)            | —                              |
| AI        | Anthropic API                                        | —                              |
| Video gen | fal.ai — PixVerse V6 (`FAL_KEY` on Railway)          | old HuggingFace endpoint deprecated |
| TTS       | ElevenLabs (Railway `/tts`)                          | —                              |
| Payments  | PayPal (credit packs + gift codes), Gumroad, Lemon Squeezy | **NOT Stripe** — old docs are wrong |
| DNS       | Cloudflare                                           | —                              |
| Local dev | Windows + Git Bash, Python at `C:/Users/quart/AppData/Local/Programs/Python/Python313/python.exe` | — |

Sub-products:
- **Canon Forge** — standalone at forge.spiralside.com. Separate
  `forge_credits` column in `user_usage` (30 credits/forge). Do not mix with
  the main `credits` column.
- **Cannonized** (in-app tab) — essence-block memory forge. Calls the Vercel
  serverless proxy `api/cannonize.js` (NOT Railway).
- **SpiralCut v0.2** — video editor tab, gen via Railway `/generate-video`
  → fal.ai PixVerse V6 (540p, 5s, 30 credits/clip).

---

## FRONTEND ARCHITECTURE

Single `index.html` shell (~3,700 lines: tokens, shell CSS, all view divs,
inline scripts) + ~25 view modules in `js/app/`. Most modules are
self-contained: `injectStyles()` + `init{Name}View()`. A few older views
still live inline in index.html (codex/vault/forge/library/style).

Design tokens are CSS vars in `:root` (teal `#00F6D6`, pink `#FF4BCB`,
purple `#7B5FFF`; DM Mono + Syne). Spacing/radius scale added July 2026
(`--space-*`, `--radius-*`, `--sidebar-w`).

**Responsive shell (July 2026, Phase A):** mobile is a flex phone column;
at ≥900px `#screen-app` becomes a CSS grid — the single `#tab-bar` is
repositioned as a left sidebar via `grid-template-areas`. No duplicate nav
DOM. All `.view` elements share the `main` grid cell.

### Adding a tab — 4-step recipe
1. Tab button in `#tab-bar` in `index.html`
2. View div `#view-{id}` (class `view`) in `index.html`
3. Entry in `viewInits` inside `switchView()` in `js/app/ui.js`
   (**`viewInits` lives in ui.js, NOT main.js**)
4. Import + `window.initXxxView` global in `js/app/main.js`

### Display rules — do not violate
- `.view { display:none }` / `.view.active { display:flex }` **own display**.
  Never set `display` on `#view-{id}` in injected module CSS — only
  `flex-direction`, `overflow`, etc.
- Scroll containers: `flex:1; min-height:0; overflow-y:auto`
- Do NOT touch `.screen` / `.view` CSS without reading handoff history.
- Substring trap: `initSpiralCutView` contains `initSpiral` — always match
  full import paths, never loose substrings.

### Background loops (Dec 2026)
- BloomStudio is a same-origin iframe = same main thread as the shell. Every shell rAF loop must idle while
  `body.gm-full` (bloom2d / bloom3d open) and while its own view is hidden: sky.js, spiral.js, particles.js,
  musicview.js (rafGen counter), views/bloomengine.js all do (setTimeout 250 check-back). New loops: same pattern.

### Data / state
- IndexedDB `spiralside` — bump DB version when adding object stores.
- `you_card` lives in the **sheets** IDB store (`id:'you'`) — NOT prints.
- `onForgeOpen` owns the forge load lifecycle — check the you_card branch first.
- `cloud:hydrated` custom event fires after Supabase hydration — tabs listen
  to re-render with fresh data.
- Auth: Supabase JS from **unpkg.com** — never jsdelivr (blocked by Edge
  tracking prevention).

---

## HARD RULES (learned the expensive way)

1. `interactive-widget=resizes-content` must **NEVER** be in the viewport
   meta tag (black screen on iOS keyboard open).
2. Supabase CDN stays on **unpkg.com**.
3. Railway 403 "Host not in allowlist" with no error logs = zombie state →
   manual redeploy from dashboard. Not a code fix.
4. **Never force-push the backend** (spiralside-api). Frontend: plain
   `git push origin main` — no `--force` (breaks the Vercel webhook).
5. Windows repo = **CRLF** line endings. Preserve them in generated files.
6. Git Bash `python -c` strings: no emoji/non-ASCII (silently wipes files),
   no `!` (history expansion), no em dashes, no `\n` escapes writing to
   files. Multiline `-c` is unreliable — write a script file first.
7. Syntax-check Railway's main.py before any push:
   `python.exe -m py_compile main.py && echo OK`
8. Railway 500 with no CORS headers = crash before FastAPI responds —
   not a CORS config issue. `401 Not authenticated` on curl = route live.
9. Fetch the **live deployed file** before writing any patch anchor —
   local and deployed diverge constantly. Normalize CRLF before matching.
   When an anchor misses, print `repr(src[idx:idx+300])` to expose whitespace.
10. Supabase free-tier siblings: run `SELECT NOW()` periodically to prevent
    inactivity pause. Never relay JS file content through Supabase SQL
    (quote mangling).

---

## WORKING STYLE (Architect's preferences)

- **Full scripts, every line commented — no snippets.**
- Thorough planning before coding; talk out new features first.
  Bugs: direct diagnosis, fast iteration.
- Step-by-step guidance on unfamiliar platforms.
- Session rhythm: patch → run locally → paste terminal output → next patch.
- Session handoffs live in Supabase `handoff_docs` (key/content). Read the
  newest handoff at session start.

---

## BLOOMSTUDIO (bloom2d tab) — updated Dec 20, 2026

Single-file 2D game engine at `bloomstudio/index.html` (iframe in `js/app/views/bloomstudio.js`).
Engine **v2.29.6 · build 261**. Archive + roadmap README: GitHub `Etsimulocto/BloomStudio`.

- **Ship a build:** write `scripts/bloomstudio_buildNNN_patch.py` (copy the previous one; ASCII only;
  every anchor must match exactly once — check counts first) → run it → self-test (~461 checks, must be
  0 fail) + a live Playwright test of the feature → plain `git push origin main` → check Vercel READY →
  copy to `Etsimulocto/BloomStudio` as `BloomStudio_v2.x.y_YYYYMMDD.html`.
- **Bundle format:** the app is a JSON string in `<script type="__bundler/template">`; decode with
  `json.loads`, patch, re-encode with `json.dumps(ensure_ascii=True).replace("<","\\u003c")`.
  Bump ENGINE + BLOOM_BUILD in the outer head and the inner meta / `window.ENGINE` strings; prepend
  a WHAT'S NEW entry (it lands on the manual's UPDATES tab automatically).
- **Cloud saves:** `bloom_projects (user_id, slot, project_json, engine_version, updated_at)`;
  slot 0 = autosave. Trigger `bloom_slot_cap_trg` caps free users at 1 named slot (paid = 10, via
  `user_usage.bloomstudio_paid`). Local FILES live in IndexedDB `bloomstudio-files` (build 187).
- **Demo games:** `bloom_published (id, owner, slot, label, sort, active)` — admin adds rows with SQL;
  read only via `bloom_published_list()` / `bloom_published_get(id)` (security definer, anon OK).
  Rows now: `demo` = Architect FILE 3 (BloomTest), `cat` = Cat's FILE 3 (beta tester).
- **Test project:** Bloomfall `.bloom.json` (rooms: Yard, Tunnel, Water Way, Dungeon, Boss!!!!, Level 2).
- **Rooms:** `addRoom` / `bsRoomDelete` (build 256; pure remap `bsRoomDelData`: numbered door `to`, tele `room`, rule goto_room `val`,
  menu item `arg`, `settings.startRoom`, `tileBackups` keys). Doors: `to` = 'prev' | number | anything else = next.
- **Perf rule (build 257):** never render sprite art as a DIV per pixel. `buildSpritePreview` = one `<img>` from `bsPxURL(px)`
  (WeakMap cache + checksum). The old grids put 266k nodes in the Actor tool and froze the tab ("page not responding").
- **CLEAN UP (build 258):** Project panel button -> `bsCleanUp` (stashBackup first): `bsCleanRooms` (bgImage/bgLib when bg!='image',
  leftover layer/overlay img, unused rayPaint looks renumbered, all-zero rayFloorH/rayLift) + `bsCleanLib` (lib ids not found in bloomData text,
  credits [img:name] kept) + dangling tileWallFace / entitySkins; clears caches + tileBackups. New leftover kinds go in those two functions.
- **Images:** `state.imageLib = [{id,name,url}]`; layers use `{src:'lib', lib:id}`, title/menu use `'lib:<id>'` refs.
  Room FX keys must be listed in `Component.ROOM_XKEYS` or backups drop them.
- **Hero looks:** `state.heroLooks = { outfits:[{id,name,when,poses:{pose:spriteId}}], parts:[{id,part:'Slot|name',when,behind}] }`.
  Outfits point at sprites by **id**; parts are sprites with `slot`, pose from the last name word.
- **New sprite-index refs** must be added to `deleteSprite` remaps (`bsRemapPoses` / `bsRemapRoomSprites`),
  `bsUsedBy` and `bsSpriteRefs`, and new project keys to PROJECT_KEYS + `bloomData` + `bloomPatchFrom`.
- **Powers:** `REWARD_POWERS` drives every list (brush, abilities, Logic, STATUS, LOOKS); per-power colour / glyph /
  blurb in `POWER_INFO`, names also in `POWER_NAMES`. Tuning: `state.gearTune` (`gearTune()`), `state.powerTune` (`powerTune()`).
- **HUD:** tool 14 · HUD = play stage not running (`_hudPreview`, sample values via `bsHudSample`). HUD FRAME (build 255): `hud.frame = {on,src:'paint'|'lib',lib,w,h,px,op,fps}`
  (`bsHudFrameOf`), canvas `[data-hud-frame]` z 214 over the board via `bsHudFrameSync` (placeHudOffsets + drawRaycaster); editor = imperative
  overlay `bsHudFrameEditor` (PEN/ERASE/RECT/FILL/PICK, presets `bsHudFramePreset` doom/visor/corners, `bsHudFrameResample`). Dragged badges store
  `pos {x,y,ax,ay}` (fractions of the board) and live in the `[data-hud-free]` layer; others still flow in zones.
- **First-person (raycast rooms):** `drawRaycaster()` — rays are un-normalised (perpendicular distance, no fisheye).
  Shots / bombs / blasts are canvas-drawn by `bsRayShots` (their DOM nodes sit under the canvas); world flashes via
  `bsRayFxAdd`; screen feedback in `bsRayOverlay`; billboards from `rasterEl` carry a glow margin (`rec.pad`). Game-wide FPS settings in `state.fpsCfg`
  (`bsFpsCfg()`: fov, sens, mouse, pitch, invert, fill, map, res); mouse look = pointer lock on `_playStage`
  (`bsRayLockTry` / `bsRayMouseMove`), pitch = horizon shift `_rayPitch`; minimap in `bsRayHud`.
  Per-room looks (ROOM_XKEYS): `rayFloorLook` / `rayCeilLook` ('room' | 'mat:<NAME>' | 'fl:<slot id>', pixels via
  `bsRayPlaneTex`, 8x8-tile floor-maker art, flows with bgMove), `rayFog` (tiles), `rayFogCol`. `rayHeight` = ceiling height in blocks (1-4, `bsRayHeight`; walls stack via `bsRayWallCol`, eye stays at 0.5, billboards clamped under the ceiling) — build 249.
  Floor heights (build 250): `room.rayFloorH` = number per cell (-2..+3, clamped to ceiling-0.75 by `bsRayHClamp`); any non-zero → `bsRayDrawH`
  (column y-buffer renderer into one pixel buffer: floors at height, step faces, flat ceiling, stacked walls; ledge occlusion
  for billboards in `_rayOcc` / `bsRayOccBot`). Flat rooms keep the old path (now eye-height aware: `bsRayEyeZ`). Hero `player.z/vz`
  in `bsRayZStep` (gravity 12, jump 4.3 = J / SPACE when mouse-locked / pad A; build 261: FPS pad X/R2 fire, fire reads SPACE not `action`; steps <= 0.55 walk up); `collides()` hook
  `bsRayHBlock` (hero: cell > z+0.55; others: probes straddling > 0.55). Map brush 'rayheight' (`bsRayHPaint`, `bsRayHUI`, badges `bsRayHLayer`).
  Build 251: hazard floors `room.rayHurt = {src: bool}` (`bsRayHurtOn`: override, else painted lava/nukage/acid/slime/magma hurt by name,
  room base look safe) in `bsRayHazardStep` (1 heart/s when grounded on it; heat suit safe); lifts `room.rayLift` (1 per cell, brush flag
  `state.rayLiftMode`): `bsRayFH` = `bsRayFHBase` + live lift overlay `bsRayLiftF` (`_rayLifts.groups` {cells,top,low,cur,st}) stepped by `bsRayLiftStep`.
  Build 252 (260: every first-person room, `_rayOn`; crosshair + overlay at screen centre H/2, untargeted shots climb at look pitch/32 per px): shots carry `rz`/`rvz` — hero shots auto-aim vertically at the monster nearest the
  line of fire (`bsRayArrowZ`, else look pitch), monster shots aim at the hero (`bsRayFoeZ`); a cell floor above the shot stops it; hits need
  `bsRayZIn` vs `bsRayEnBody`. Pickups gated by height via `bsRayPickGate` (wraps updateEntities, hides items >0.6 off for one frame).
  Flyers (`bsRayEnFlies`: behavior fly / ax.mv fly|float / fpsLift>0) skip the ledge rule via `_rayCurEn` set in updateEntities. Enemies with a sprite billboard from its pixels (`bsRaySpriteRec`).
  Painted floor/ceiling cells: `room.rayPaint = {looks:[src], floor:[cell->look+1], ceil:[...]}`, brushKind 'rayfloor'
  (`bsRayPaint`), pixels per cell via `bsRayPaintPT`; looks cached by cfg in `bsRayPlaneTexSrc` / `bsRayLookSwatch`.
  Minimap drawing is shared (`bsMiniMapDraw`); HUD kind 'minimap' (`bsHudMapPaint`) suppresses the corner map;
  the HUD tool previews first-person rooms via `bsRayPreviewDraw` (rayMode also true when `_hudPreview`).
  Wall faces: `state.tileWallFace = {tile: spriteId}` (PROJECT_KEY) read first in `rayTileTex` (Tiles › FIRST-PERSON WALL FACE).
  Enemy blueprint `fpsLift` / `fpsSize` (`bsFpsEnemyOf`); fpsCfg also turn, bob, gunSize, gunX, gunY; weapon skin slot
  `weapon:<id>:fp` = first-person gun sprite (WEAPON_SLOTS 'fp'); also listed in Sprites › ENTITIES as "Weapon · <name> · FPS" (kind 'wfp', build 248).
- **DOOM!!!!! (Architect FILE 4)** is the first-person showcase: HANGAR → NUKAGE PLANT → HELL KEEP, Imp / Pinky /
  Lost Soul sprites (folder DOOM/Monsters), Overlord boss = Cacodemon. Add new first-person features there.
- **Next:** timer WHEN IT STARTS, 2-player live, real-controller check of the stick + ladder fixes.

---

## ACTIVE WORK (July 2026)

- **Makeover Phases:** A = responsive shell + token refresh (shipped in
  index.html). B = BloomStudio as iframe-embedded tab. C = per-view desktop
  layouts (de-phone the stretched views).
- Idea queue: loading screen → home screen with per-tab icons; onboarding
  comic (6 panels, name-input moment); voice bank for forged characters;
  STT via Railway `/transcribe` + Whisper; vault backend routes; credits
  audit before monetization push.
