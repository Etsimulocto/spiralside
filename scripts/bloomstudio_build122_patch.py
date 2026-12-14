"""Patch the spiralside.com BloomStudio bundle from build 121 to build 122.

Ports four features from Sky's Thee-Ashshaph patches (github.com/Etsimulocto/Thee-Ashshaph)
into the public engine, with BloomStudio's own colours and no Ashshaph names:

  1. Pause HUD: Start / Esc / P (or the HUD button) pauses into a screen with the room map,
     equipment and menu. Stop and Fullscreen become editable HUD badges. The playfield fills
     the window while running. EDIT HUD in the pause menu, plus a HEALTH PIPS shortcut.
  2. Character Sheets & Cards: Actor -> CHARACTER SHEETS & CARDS opens the sheet workspace
     (Characters, Weapons, Items, collectible card export) seeded from the selected actor.
  3. Import Animation Rows: Sprite tool buttons for 16, 32 and 64 px sheets, one animation per
     row, clips of any length.
  4. Side-scroll profile pose: heroPoses.profile is used in side-scrolling rooms, and a new
     HERO POSE row in the Sprite tool assigns any pose (including profile) by hand.

Usage (Git Bash):
  python bloomstudio_build122_patch.py bloomstudio/index.html Character-Sheets.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template and the pause menu line
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.13", "2.10.14"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "121", "122"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# 1. Pause HUD: styles, overlay markup and helper methods (Sky's patch_play_ui, recoloured)
# ---------------------------------------------------------------------------------------------
STYLE = """
<style id="bs-play-ui">
  /* Compact HUD row: badges start at the left, top-right zone pushed to the right edge. */
  [data-bs-stage] [data-hud-row] {
    justify-content: flex-start !important; padding-left: 12px !important;
    background: none !important;
  }
  /* While editing the HUD from the pause menu, hide the HUD button so it can't be clicked. */
  [data-bs-stage][data-bs-hud-authoring="true"] .bs-hud-button { display: none; }
  [data-bs-stage] [data-hud-zone="topRight"] { margin-left: auto; }
  /* Pause screen and HUD button share BloomStudio's pixel face. */
  .bs-hud, .bs-hud-button { font-family: 'Silkscreen', 'JetBrains Mono', monospace !important; }
  .bs-hud-button, .bs-hud button {
    font: inherit !important; line-height: 1.4 !important;
    color: #f7f3ff; background: #20243b; border: 1px solid #2b3150; border-radius: 3px;
    padding: 8px 12px; cursor: pointer; touch-action: manipulation;
  }
  /* HUD button: top-right corner, clear of phone notches. */
  .bs-hud-button {
    position: absolute; top: max(8px, env(safe-area-inset-top));
    right: max(10px, env(safe-area-inset-right)); z-index: 220;
    font-size: 11px !important;
  }
  /* Dimmed full-stage backdrop behind the pause panels. */
  .bs-overlay {
    position: absolute; inset: 0; z-index: 300;
    display: grid; place-items: center; overflow: auto;
    background: #090b17d0; padding: 12px; box-sizing: border-box;
  }
  /* Three panels: map, menu, equipment. */
  .bs-hud {
    width: min(100%, 840px); display: grid; grid-template-columns: 1fr 1fr 1fr;
    align-items: start; gap: 10px; box-sizing: border-box;
    font-size: 13px; text-align: left; color: #f7f3ff;
  }
  .bs-panel { background: #151a30; border: 1px solid #2b3150; border-radius: 4px; padding: 12px; }
  .bs-panel h2 { margin: 0 0 10px; font-size: 13px; letter-spacing: 1px; color: #d85cff; }
  .bs-panel p { margin: 8px 0 0; color: #c7cbe0; line-height: 1.5; }
  .bs-hud button { width: 100%; margin: 2px 0; box-sizing: border-box; text-align: left; }
  .bs-hud button[data-selected="true"] { background: rgba(216,92,255,0.18); border-color: #d85cff; }
  /* Room map is drawn one pixel per tile, then scaled up crisp. */
  .bs-map { width: 100%; image-rendering: pixelated; display: block; }
  /* Narrow screens: menu on its own row above map and equipment. */
  @media (max-width: 620px) {
    .bs-hud { grid-template-columns: 1fr 1fr; }
    .bs-hud > :nth-child(2) { grid-column: 1 / -1; grid-row: 1; }
  }
</style>
"""

# Pause overlay contents. The panel title is the project's game name.
PAUSE = """
<div class="bs-overlay">
  <div class="bs-hud" aria-label="Expanded HUD">
    <section class="bs-panel"><h2>MAP</h2>{{ bsMap }}<p>{{ bsRoom }}</p></section>
    <section class="bs-panel">
      <h2>{{ bsGameName }}</h2>
      <sc-for list="{{ menuItems }}" as="mi" hint-placeholder-count="3">
        <button onclick="{{ mi.onClick }}" data-selected="{{ mi.selected }}">{{ mi.label }}</button>
      </sc-for>
    </section>
    <section class="bs-panel"><h2>EQUIPMENT</h2><p>{{ bsWeapon }}</p><p>{{ bsHealth }}</p></section>
  </div>
</div>
"""

# Methods added to the component: room map canvas, real browser fullscreen,
# Stop/Fullscreen HUD badges, and the default HUD with those badges added.
PLAY_METHODS = """
  bsMap() {
    // Current room as a tiny canvas: one pixel per tile, player as a pink dot.
    const { cols, rows, mapTiles } = this.state;
    if (!cols || !rows || !mapTiles) return null;
    const colors = this.TILE_COLORS;
    const player = this.player;
    const cx = player ? Math.floor((player.px + 16) / 32) : -1;
    const cy = player ? Math.floor((player.py + 16) / 32) : -1;
    return React.createElement('canvas', {
      className: 'bs-map', width: cols, height: rows,
      role: 'img', 'aria-label': 'Current room map with player position',
      ref: (canvas) => {
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;
        for (let i = 0; i < cols * rows; i++) {
          ctx.fillStyle = colors[mapTiles[i]] || colors[0];
          ctx.fillRect(i % cols, Math.floor(i / cols), 1, 1);
        }
        ctx.fillStyle = '#eb94ff';
        if (player) ctx.fillRect(cx, cy, 1, 1);
      }
    });
  }
  bsFullscreen() {
    // Toggle real browser fullscreen. Some browsers only allow this from a click or tap.
    const doc = document;
    if (doc.fullscreenElement && doc.exitFullscreen) {
      doc.exitFullscreen().catch(() => {});
    } else if (doc.documentElement.requestFullscreen) {
      doc.documentElement.requestFullscreen().catch(() => {});
    }
  }
  bsAddHudControls(cfg) {
    // Add STOP and FULLSCREEN button badges to the top-right zone once per HUD.
    // The flag means an author who deletes them later keeps them deleted.
    if (cfg.bsControlsAdded) return cfg;
    const zones = { ...cfg.zones };
    const badges = this.HUD_ZONES.flatMap(zone => zones[zone] || []);
    const ids = new Set(badges.map(badge => badge.id));
    const controls = [
      { id:'stop', kind:'button', action:'stop', icon:'\\u25a0', text:'STOP', color:'#ff6f91', show:'always' },
      { id:'fs', kind:'button', action:'fullscreen', icon:'\\u26f6', color:'#78a9ff', show:'always' }
    ];
    const added = controls.filter(control => !badges.some(badge => badge.kind === 'button' && badge.action === control.action));
    for (const badge of added) {
      const base = badge.id;
      for (let number = 1; ids.has(badge.id); number++) badge.id = base + '-' + number;
      ids.add(badge.id);
    }
    zones.topRight = [...(zones.topRight || []), ...added];
    return { ...cfg, zones, bsControlsAdded:true };
  }
  bsDefaultHud() {
    // Stock default HUD plus the two control badges (Ashshaph's compact HUD is not used here).
    return this.bsAddHudControls(this.defaultHud());
  }
"""

# ---------------------------------------------------------------------------------------------
# 1b. HUD editing from the pause menu, and the HEALTH PIPS shortcut (Sky's patch_hud_editor)
# ---------------------------------------------------------------------------------------------
HUD_EDIT_METHODS = """  bsIsHealthPips(badge) {
    // A pips badge bound to hp or hearts counts as the health display.
    return badge.kind === 'pips' && ['hp', 'hearts'].includes(badge.bind);
  }
  bsHealthPipId() {
    // Prefer the stock 'hp' badge, else any health pips badge.
    const badges = this.HUD_ZONES.flatMap(zone => this.hudBadges(zone));
    return badges.find(badge => badge.id === 'hp' && this.bsIsHealthPips(badge))?.id ||
      badges.find(badge => this.bsIsHealthPips(badge))?.id || null;
  }
  bsEditHealthPips() {
    // Select the health pips for editing, adding them back if the author removed them.
    let id = this.bsHealthPipId();
    if (!id) {
      id = 'hp';
      for (let number = 1; this.hudFind(id); number++) id = 'health-pips-' + number;
      const health = this.defaultHud().zones.topCenter.find(badge => badge.id === 'hp');
      if (health) this.hudMutate(cfg => { cfg.zones.topCenter.push({ ...health, id }); });
    }
    this.setState({ hudSel:id, hudEdit:true });
  }
  hudBadgeLabel(b) {
    if (this.bsIsHealthPips(b)) return 'Health Pips';"""

# Button style shared by the new rail buttons (matches BloomStudio's MANUAL / BACKUP buttons).
RAIL_BTN = ("display:block;width:100%;margin-top:8px;padding:8px;border:1px solid #d85cff;border-radius:3px;"
            "background:rgba(216,92,255,0.1);color:#d85cff;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit")

# ---------------------------------------------------------------------------------------------
# 2. Character Sheets & Cards inside the Actor tool (Sky's actor_sheets.patch_editor)
# ---------------------------------------------------------------------------------------------
# The stock actor preview opening tag. The sheet pane is inserted before it, and the
# preview is hidden while the sheets are open.
ACTOR_PREVIEW = """        <sc-if value="{{ showActor }}" hint-placeholder-val="{{ true }}">
          <div style="width:100%;height:100%;box-sizing:border-box;display:flex;gap:0;align-items:stretch;flex-wrap:wrap;justify-content:center;overflow:auto;padding:20px 24px"""

# The sheet pane: a title bar with a back button, then the sheets tool in an iframe.
ACTOR_SHEETS = """
          <div style="{{ bsActorSheetPaneStyle }}">
            <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;padding:8px 12px;border-bottom:1px solid #2b3150;color:#f7f3ff;font-size:11px;letter-spacing:1px">
              <span>ACTOR SHEETS \u00b7 {{ actorTitle }}</span>
              <button type="button" onclick="{{ bsActorCloseSheets }}" style="padding:5px 10px;background:#20243b;border:1px solid #2b3150;border-radius:3px;color:#c7cbe0;font:inherit;cursor:pointer">BACK TO PREVIEW</button>
            </div>
            {{ bsActorFrame }}
          </div>
"""

# The button in the Actor inspector that opens the sheets.
OPEN_BUTTON = """
            <button type="button" onclick="{{ bsActorOpenSheets }}" style="display:block;width:100%;padding:8px;margin:0 0 14px;border:1px solid #d85cff;border-radius:3px;background:rgba(216,92,255,0.1);color:#d85cff;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit">CHARACTER SHEETS &amp; CARDS</button>
"""

# Builds the iframe and posts the selected actor's details into it.
FRAME_METHOD = """
  bsBuildActorFrame(context) {
    const deliver = (frame) => {
      if (!frame || !frame.contentWindow) return;
      frame.contentWindow.postMessage({ type:'ashshaph.actor-context', context }, '*');
    };
    const signature = JSON.stringify(context);
    return React.createElement('iframe', {
      title:'Character, weapon, and item sheets',
      srcDoc:window.BLOOM_SHEETS_HTML,
      style:{ border:0, flex:'1 1 auto', minHeight:'360px', width:'100%', background:'#090b17' },
      ref:(frame) => {
        if (frame && frame._bsContext !== signature) {
          frame._bsContext = signature;
          deliver(frame);
        }
      },
      onLoad:(event) => deliver(event.currentTarget),
    });
  }
"""

# Render-context values for the sheet pane. Runs inside the Actor tool's render code,
# where isPlayerActor, curNpc, curEnemy, curBossActor, bossBase, actorTitleVal and eqW exist.
CONTEXT_JS = """
      bsShowActorPreview: mode === 'actor' && !this._bsActorSheets,
      bsActorSheetPaneStyle: mode === 'actor' && this._bsActorSheets ?
        'width:100%;height:100%;min-height:0;display:flex;flex-direction:column;box-sizing:border-box;background:#0f1222;border:1px solid #2b3150' :
        'display:none',
      bsActorOpenSheets: () => { this._bsActorSheets = true; this._bsActorSheetsLoaded = true; this.forceUpdate(); },
      bsActorCloseSheets: () => { this._bsActorSheets = false; this.forceUpdate(); },
      bsActorFrame: this._bsActorSheetsLoaded ? (() => {
        const sprite = isPlayerActor ? s.playerSprite : isNpcActor ? curNpc.sprite :
          isEnemyActor ? curEnemy.sprite : isBossActor ? curBossActor.sprite :
          isPetActor ? s.petSprite : null;
        const spriteName = s.sprites?.[sprite]?.name || '';
        const art = Number.isInteger(sprite) && sprite >= 0 && this.spriteHasArt(sprite)
          ? this.spriteDataURL(sprite, 0) : '';
        const projectName = s.project?.game_name || '';
        const name = isPlayerActor && spriteName && !/^(player|hero)$/i.test(spriteName) ? spriteName : actorTitleVal;
        const role = isPlayerActor ? 'Hero' : isNpcActor ? 'NPC' : isPetActor ? 'Sidekick' :
          isBossActor ? 'Boss' : 'Enemy';
        const dialogue = isNpcActor ? (s.dialogues || []).find(entry => entry.id === curNpc.dialogue) : null;
        const lines = Array.isArray(dialogue?.lines) ? dialogue.lines.filter(line => typeof line === 'string' && line.trim()) : [];
        const actorId = isNpcActor ? curNpc.id : isEnemyActor ? curEnemy.id :
          isBossActor ? (curBossActor.id || (s.actorIndex - bossBase)) : role;
        const source = role + '/' + String(actorId ?? s.actorIndex);
        return this.bsBuildActorFrame({
          actor:{ kind:'character', source:projectName+'/'+source, name, role, portrait:art || '',
            palette:(isNpcActor ? curNpc.color : isEnemyActor ? curEnemy.color : isBossActor ? curBossActor.color : '') || '',
            dialogue:lines.map(text => ({ cue:'BloomStudio dialogue', speaker:dialogue.speaker || name, text })) },
          weapon:isPlayerActor ? { kind:'weapon', source:projectName+'/weapon/'+s.weaponId, name:eqW.name || '', role:'Equipped weapon', effect:eqW.desc || '' } : null,
        });
      })() : null,
"""

# Sheet tool recolouring: Ashshaph's brown and violet -> BloomStudio's navy, pink and blue.
# The collectible card's own parchment colours are left alone.
SHEET_COLOURS = {
    "--bg:#100d15": "--bg:#090b17",
    "--panel:#1b1521": "--panel:#151a30",
    "--edge:#695148": "--edge:#2b3150",
    "--gold:#efd2a0": "--gold:#f8d66d",
    "--ink:#f0e9ef": "--ink:#f7f3ff",
    "--muted:#bcb0c4": "--muted:#8f93af",
    "--violet:#dca0fc": "--violet:#d85cff",
    "#dca0fc99": "#d85cff99",
    "#100d15": "#090b17",
    "#282030": "#20243b",
    "#3e284b": "#2a1f45",
    "#18111c": "#0f1222",
    "#30213a": "#20243b",
    "#2e2734": "#1b1f36",
    "#261a24": "#151a30",
    "#201a25": "#12152a",
    "#160e1d": "#0d1020",
    "#54445a": "#3a4060",
}

# ---------------------------------------------------------------------------------------------
# 4. Hero pose slots in the Sprite tool
# ---------------------------------------------------------------------------------------------
POSE_ROW = """            <div title="Use this sprite for one of the hero's poses. SIDE is the side view in top-down rooms; PROFILE is the side view in side-scrolling rooms. Click a lit pose again to clear it." style="font-size:10px;letter-spacing:1px;color:#78a9ff;margin:0 0 6px;cursor:help">HERO POSE</div>
            <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px">
              <sc-for list="{{ bsPoseSlots }}" as="ps" hint-placeholder-count="6">
                <button onclick="{{ ps.onClick }}" title="{{ ps.title }}" style="{{ ps.style }}">{{ ps.label }}</button>
              </sc-for>
            </div>
"""

POSE_METHODS = """
  bsPoseSlots() {
    // One button per hero pose; lit when the sprite being edited is that pose.
    const s = this.state, hp = s.heroPoses || {}, idx = s.spriteIndex;
    const tips = { up:'Walking up (back view), top-down rooms', side:'Walking left or right, top-down rooms',
      profile:'Side-scrolling rooms (standing and walking)', jump:'In the air, side-scrolling rooms',
      hurt:'Taking a hit', ball:'Morph ball' };
    return ['up', 'side', 'profile', 'jump', 'hurt', 'ball'].map(k => {
      const on = hp[k] === idx;
      return { label: k.toUpperCase(), title: tips[k], onClick: () => this.bsSetPose(k),
        style: 'padding:5px 8px;border-radius:3px;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit;border:1px solid ' +
          (on ? '#78a9ff;background:rgba(120,169,255,0.18);color:#f7f3ff' : '#2b3150;background:#20243b;color:#8f93af') };
    });
  }
  bsSetPose(k) {
    // Toggle: assign the current sprite to pose k, or clear it if it already is.
    const idx = this.state.spriteIndex;
    const name = (this.state.sprites[idx] || {}).name || 'sprite';
    const was = (this.state.heroPoses || {})[k] === idx;
    this.setState(s => { const hp = Object.assign({}, s.heroPoses || {}); if (hp[k] === idx) delete hp[k]; else hp[k] = idx; return { heroPoses: hp }; });
    setTimeout(() => this.saveState(), 0);
    this.log(was ? ('Hero ' + k + ' pose cleared.') : (name + ' \\u2192 hero ' + k + ' pose'), '#78a9ff');
  }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.14', color: '#d85cff', rows: [
          ['Pause screen', 'Press Start, Esc or P while playing (or tap HUD) to pause. You get the room map, your equipment and the menu. The game fills the window while it runs.'],
          ['Stop & Fullscreen badges', 'STOP and FULLSCREEN are now HUD badges in the top-right zone, so you can move, restyle or delete them in EDIT HUD. EDIT HUD is also in the pause menu.'],
          ['Character sheets & cards', 'Actor \u2192 CHARACTER SHEETS & CARDS opens character, weapon and item sheets started from the selected actor, with top-down and side-view art, dialogue, history and collectible card export.'],
          ['Import animation rows', 'Sprite \u2192 IMPORT ANIMATION ROWS slices a 16, 32 or 64 px PNG sheet: every row becomes one sprite, and clips can be any length.'],
          ['Profile pose', 'Side-scrolling rooms use the hero\u2019s PROFILE pose, separate from the top-down SIDE pose. Assign any pose by hand with the HERO POSE buttons in the Sprite tool.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build 121 hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_play_ui(app):
    """Pause HUD, Stop/Fullscreen badges, full-window playfield, profile pose at run time."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # Styles go into the app's <helmet> head block.
    patch("<x-dc>\n<helmet>", "<x-dc>\n<helmet>" + STYLE)
    # Mark the play stage so the styles above can target it.
    patch('data-nosec="1" style="{{ playStageStyle }}"',
          'data-nosec="1" data-bs-stage="1" data-bs-hud-authoring="{{ bsHudAuthoring }}" style="{{ playStageStyle }}"')
    # Remove the fullscreen-only corner buttons; they become HUD badges instead.
    corner_start = app.index('<sc-if value="{{ isFullscreen }}"', app.index('title="Stop playing"') - 500)
    corner_end = app.index("</sc-if>", corner_start) + len("</sc-if>")
    if 'title="Stop playing"' not in app[corner_start:corner_end]:
        raise ValueError("Build 121 fullscreen controls hook is missing.")
    app = app[:corner_start] + app[corner_end:]
    # Swap the stock pause box for the three-panel pause screen.
    pause_start = app.index('<sc-if value="{{ paused }}"')
    start = app.index(">", pause_start) + 1
    end = app.index("</sc-if>", start)
    app = app[:start] + PAUSE + app[end:]
    # HUD button that opens and closes the pause screen.
    patch('<div data-hud-row="1"', '<button class="bs-hud-button" onclick="{{ bsToggleHud }}">HUD</button>\n<div data-hud-row="1"')
    # Pause menu entries (this is the editor, so EDIT HUD and BACK TO EDITOR are included).
    app, count = re.subn(r"(?m)^  PAUSE_MENU = [^\n]+",
        "  PAUSE_MENU = [{ label: 'RESUME', action: 'resume' }, "
        "{ label: 'FULLSCREEN', action: 'fullscreen' }, "
        "{ label: 'EDIT HUD', action: 'hud-edit' }, { label: 'BACK TO EDITOR', action: 'quit' }];", app)
    if count != 1:
        raise ValueError("Build 121 pause menu hook is missing.")
    # New component methods, inserted before an existing method.
    patch("  openTitle() {", PLAY_METHODS + "  openTitle() {")
    # HUD configs: invalid ones fall back to the default plus controls; valid ones gain the controls once.
    patch("if (!h || !h.zones || !(h.v === 1 || h.v === 2)) return this.defaultHud();",
          "if (!h || !h.zones || !(h.v === 1 || h.v === 2)) return this.bsDefaultHud();")
    patch("// v1 -> v2 is additive (per-badge `style` is optional), so no data migration is needed.\n    return h;",
          "// v1 -> v2 is additive. Add the Stop and Fullscreen badges once if they are missing.\n    return this.bsAddHudControls(h);")
    # What the new badge actions do when clicked in play.
    patch("        if (b.action === 'fullscreen') this.toggleFullscreen();",
          "        if (b.action === 'fullscreen') this.bsFullscreen();\n"
          "        else if (b.action === 'stop') { this.stopPlay(); }")
    # Badge tooltip, label, the action dropdown and inspector name for the Stop action.
    patch("el.title = b.action === 'fullscreen' ? 'Fullscreen' :",
          "el.title = b.action === 'stop' ? 'Stop playing' : b.action === 'fullscreen' ? 'Fullscreen' :")
    patch("          : (b.action === 'fullscreen' ? (fsOn ? 'EXIT' : 'FULLSCREEN')",
          "          : (b.action === 'stop' ? 'STOP' : b.action === 'fullscreen' ? (fsOn ? 'EXIT' : 'FULLSCREEN')")
    patch("        { value: 'fullscreen', label: 'fullscreen toggle' },",
          "        { value: 'fullscreen', label: 'Fullscreen' },\n"
          "        { value: 'stop', label: 'Stop' },")
    patch("    if (b.kind === 'button') return (b.action || 'button');",
          "    if (b.kind === 'button') return ({ stop:'Stop', fullscreen:'Fullscreen' })[b.action] || b.action || 'button';")
    # RESET HUD uses the default plus controls.
    patch("this.setState({ hud: this.defaultHud(), hudSel: null }",
          "this.setState({ hud: this.bsDefaultHud(), hudSel: null }")
    # The old floating fullscreen chip is replaced by the badge (chat chip stays as it was).
    patch("hudChromeFs: !this.hudHasAction('fullscreen'),", "hudChromeFs: false,")
    # Highlight the pause menu entry picked with the D-pad.
    patch("onClick: () => { this.setState({ menuIndex: i }); this.activateAction(m.action); }",
          "selected: String(sel), onClick: () => { this.setState({ menuIndex: i }); this.activateAction(m.action); }")
    # While running (and not editing the HUD) the playfield counts as fullscreen and fills the window.
    patch("isFullscreen() { return !!this.state.nativeFs || !!this.state.cssFullscreen; }",
          "isFullscreen() { return (!!this.state.running && !this.state.bsHudAuthoring) || !!this.state.nativeFs || !!this.state.cssFullscreen; }")
    # Touch controls: don't force them on just because the playfield is full-window.
    patch("m === 'always' || fsActive || this._isTouchDevice() || this._padConnected",
          "m === 'always' || this._isTouchDevice()")
    patch("const fsActive = !!s.nativeFs || !!s.cssFullscreen;",
          "const fsActive = (!!s.running && !s.bsHudAuthoring) || !!s.nativeFs || !!s.cssFullscreen;")
    # Render-context values for the pause screen. Weapon name comes from the weapon table.
    patch("toggleFullscreen: () => this.toggleFullscreen(),",
          "toggleFullscreen: () => this.bsFullscreen(),\n"
          "      bsFullscreen: () => this.bsFullscreen(),\n"
          "      bsToggleHud: () => this.togglePause(),\n"
          "      bsHudAuthoring: String(!!s.bsHudAuthoring),\n"
          "      bsMap: s.paused ? this.bsMap() : null,\n"
          "      bsRoom: s.rooms[s.roomIndex]?.name || '',\n"
          "      bsGameName: String((s.project && s.project.game_name) || 'PAUSED').toUpperCase(),\n"
          "      bsWeapon: (this.WEAPONS[s.weaponId] || {}).name || 'No weapon',\n"
          "      bsHealth: 'Health ' + (this.hp ?? 0) + ' / ' + (this._maxHp ?? 0),")
    patch("if (action === 'fullscreen') this.toggleFullscreen();", "if (action === 'fullscreen') this.bsFullscreen();")
    patch("fsActive ? 'EXIT FULLSCREEN' : 'FULLSCREEN'", "document.fullscreenElement ? 'EXIT FULLSCREEN' : 'FULLSCREEN'")
    # Profile pose: side-scroll rooms always use profile (or side), never the front view.
    patch("else if (sideMode) pose = Math.abs(ddx) > 0.01 ? 'side' : null;",
          "else if (sideMode) pose = hpz.profile != null ? 'profile' : 'side';\n"
          "        if (sideMode && pose === 'jump' && hpz.jump == null && hpz.profile != null) pose = 'profile';")
    # Keep the top-down facing order now that the line above ends the else-chain.
    patch("        else if (Math.abs(ddy) > Math.abs(ddx) + 0.01)",
          "        if (!sideMode && !pose && Math.abs(ddy) > Math.abs(ddx) + 0.01)")
    patch("        else if (Math.abs(ddx) > 0.01) pose = 'side';",
          "        else if (!sideMode && !pose && Math.abs(ddx) > 0.01) pose = 'side';")
    return app


def patch_hud_editor(app):
    """EDIT HUD from the pause menu, DONE EDITING, and the HEALTH PIPS shortcut."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch("  hudBadgeLabel(b) {", HUD_EDIT_METHODS)
    patch("      hudThemeVal: cfg.theme || 'neon',",
          "      bsHealthPipsLabel: this.bsHealthPipId() ? 'HEALTH PIPS' : 'ADD HEALTH PIPS',\n"
          "      bsEditHealthPips: () => this.bsEditHealthPips(),\n"
          "      hudThemeVal: cfg.theme || 'neon',")
    # Pause menu EDIT HUD: leave the pause screen, show the normal layout, open the HUD inspector.
    patch("    else if (action === 'quit') this.stopPlay();",
          """    else if (action === 'hud-edit') {
      this.exitFullscreen();
      this.keys.clear();
      this._padHeld.clear();
      this._pointerDown = false;
      this._mouseFire = false;
      this.setState({ bsHudAuthoring:true, paused:false, hudEdit:true, hudSel:this.bsHealthPipId() });
    }
    else if (action === 'quit') this.stopPlay();""")
    # Stopping play always ends HUD editing.
    patch("  stopPlay() {", "  stopPlay() {\n    this.setState({ bsHudAuthoring:false, hudEdit:false, hudSel:null });")
    patch("      bsHudAuthoring: String(!!s.bsHudAuthoring),",
          "      bsHudAuthoring: String(!!s.bsHudAuthoring),\n"
          "      bsShowHudDone: !!s.bsHudAuthoring,\n"
          "      bsHudDone: () => this.setState({ bsHudAuthoring:false, hudEdit:false, hudSel:null }),")
    # HEALTH PIPS and DONE EDITING buttons under the EDIT HUD button.
    patch('<button onclick="{{ hudEditToggle }}" style="{{ hudEditBtnStyle }}">{{ hudEditLabel }}</button>',
          '<button onclick="{{ hudEditToggle }}" style="{{ hudEditBtnStyle }}">{{ hudEditLabel }}</button>\n'
          '              <button type="button" onclick="{{ bsEditHealthPips }}" style="' + RAIL_BTN + '">{{ bsHealthPipsLabel }}</button>\n'
          '              <sc-if value="{{ bsShowHudDone }}">\n'
          '                <button type="button" onclick="{{ bsHudDone }}" style="' + RAIL_BTN + '">DONE EDITING HUD</button>\n'
          '              </sc-if>')
    return app


def patch_sprite_import(app):
    """IMPORT ANIMATION ROWS: 16/32/64 px grids, one sprite per row, any clip length."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    hint = "Import a transparent PNG with one animation per row. Each button sets the frame cell size."
    buttons = "".join(
        '<button type="button" onclick="{{ bsImportSheet' + str(size) + ' }}" '
        'style="flex:1;padding:6px;background:#202b40;border:1px solid #51688e;border-radius:3px;'
        'color:#b8d0ff;cursor:pointer;font-size:10px;letter-spacing:1px;font-family:inherit">' + str(size) + '\u00d7' + str(size) + '</button>'
        for size in (16, 32, 64)
    )
    # Button row, placed just above the ASSIGN heading in the Sprite tool.
    anchor = '            <div title="Set this sprite as the look of the hero'
    patch(anchor, '            <div title="' + hint + '" style="margin:0 0 14px">'
          '<div style="margin-bottom:5px;color:#b8d0ff;font-size:10px;letter-spacing:1px">IMPORT ANIMATION ROWS</div>'
          '<div style="display:flex;gap:5px">' + buttons + '</div></div>\n' + anchor)
    # Each button picks an image and slices it at its cell size.
    anchor = '      importSpriteSheet: () => this.importSpriteSheet(),'
    patch(anchor, anchor + ''.join(
        '\n      bsImportSheet' + str(size) + ': () => this.pickImage((img, name) => '
        'this._sliceSheet(img, name, ' + str(size) + ')),'
        for size in (16, 32, 64)
    ))
    # The slicer takes an optional grid size; without one it behaves exactly as before.
    patch('  _sliceSheet(img, fname) {', '  _sliceSheet(img, fname, gridSize) {')
    patch('    const N = 16;\n    const cols = Math.ceil(img.width / N), rows = Math.ceil(img.height / N);',
          '''    const N = gridSize || 16;
    if (gridSize && (img.width % N || img.height % N)) {
      this.log('Sheet dimensions must be multiples of ' + N + ' px for this grid.', '#ff6f91');
      return;
    }
    const cols = Math.ceil(img.width / N), rows = Math.ceil(img.height / N);''')
    patch(r'max 4096 cells (e.g. 1024\u00d71024).', 'max 4096 cells.')
    # Row mode: the whole occupied run of a row is one clip; blank cells inside it stay as blank frames.
    patch('    const found = [];\n    for (let r = 0; r < rows; r++) {\n      let chunk = [];',
          '''    const found = [];
    for (let r = 0; r < rows; r++) {
      if (gridSize) {
        const cells = Array.from({ length: cols }, (_, c) => cellPx(c, r));
        const first = cells.findIndex(Boolean);
        if (first >= 0) {
          const frames = cells.slice(first, cells.findLastIndex(Boolean) + 1);
          found.push(frames.map(px => px || new Array(N * N).fill(0)));
        }
        continue;
      }
      let chunk = [];''')
    # Row mode refuses rather than silently cutting rows when the sprite cap is near.
    patch("    const MAX = Math.min(64, allow), cut = found.length > MAX, list = found.slice(0, MAX);",
          '''    if (gridSize && found.length > allow) {
      this.log('This sheet has ' + found.length + ' animation rows, with room for ' + allow +
        ' more sprites. Export fewer rows and try again.', '#ff6f91');
      return;
    }
    const MAX = gridSize ? allow : Math.min(64, allow);
    const cut = found.length > MAX, list = found.slice(0, MAX);''')
    # New sprites record their cell size.
    patch("name: base + ' ' + (i + 1), pixels: fr[0], frames: fr.slice(1)",
          "name: base + ' ' + (i + 1), size: N, pixels: fr[0], frames: fr.slice(1)")
    patch(r""" + '" \u2014 sliced on a 16\u00d716 grid; runs of up to 4 cells in a row became animation frames.' + """,
          """ + '" \u2014 ' + (gridSize ? N + '\u00d7' + N + ' grid, one animation per occupied row.'
        : '16\u00d716 grid, up to four frames per sprite.') + """)
    return app


def patch_actor_sheets(app, sheets_html):
    """CHARACTER SHEETS & CARDS workspace in the Actor tool."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # Embed the sheets tool as a string the iframe loads with srcdoc.
    sheet_js = json.dumps(sheets_html, ensure_ascii=True).replace("<", "\\u003c")
    patch("<head>", "<head><script>window.BLOOM_SHEETS_HTML=" + sheet_js + ";</script>")
    # Sheet pane before the actor preview; the preview hides while sheets are open.
    patch(ACTOR_PREVIEW, ACTOR_SHEETS + ACTOR_PREVIEW.replace("{{ showActor }}", "{{ bsShowActorPreview }}"))
    # Open button above the "tune the numbers" block in the Actor inspector.
    patch('\n            <div title="tune the numbers"', OPEN_BUTTON + '            <div title="tune the numbers"')
    patch("  openTitle() {", FRAME_METHOD + "  openTitle() {")
    patch("      showActor: mode === 'actor',", "      showActor: mode === 'actor'," + CONTEXT_JS)
    return app


def patch_hero_poses(app):
    """HERO POSE buttons in the Sprite tool; rebuilding poses keeps a hand-set profile."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch('            <button onclick="{{ genPoses }}"', POSE_ROW + '            <button onclick="{{ genPoses }}"')
    patch("      genPoses: () => this.genHeroPoses(),",
          "      genPoses: () => this.genHeroPoses(),\n      bsPoseSlots: this.bsPoseSlots(),")
    patch("  genHeroPoses() {", POSE_METHODS + "  genHeroPoses() {")
    # BUILD POSES used to replace every pose; now it only replaces the five it generates.
    patch("return { sprites, heroPoses: poses };",
          "return { sprites, heroPoses: Object.assign({}, st.heroPoses || {}, poses) };")
    return app


def patch_version(app):
    """Bump the engine version inside the app and add the WHAT'S NEW entry."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.6 \u00b7 STORY PAGES'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.6 \u00b7 STORY PAGES'")
    return app


def prepare_sheets(html):
    """Retitle and recolour Sky's Character Sheets tool for the public engine."""
    html = replace_once(html, "<title>Ashshaph Character Sheets</title>", "<title>Character Sheets</title>")
    html = replace_once(html, "<h1>Ashshaph Character Sheets</h1>", "<h1>Character Sheets</h1>")
    # Separate browser roster from the Ashshaph editor's.
    html = replace_once(html, "indexedDB.open('ashshaph-character-sheets',1)", "indexedDB.open('bloomstudio-character-sheets',1)")
    # Longest keys first so the CSS variable lines change before bare colour codes.
    for old in sorted(SHEET_COLOURS, key=len, reverse=True):
        html = html.replace(old, SHEET_COLOURS[old])
    return html


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 121 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("sheets", type=Path, help="Character-Sheets.html from Thee-Ashshaph/tools")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 122 bundle")
    args = parser.parse_args()

    # Read with utf-8-sig so a Windows BOM can't break the hooks; normalise CRLF line endings.
    bundle = args.engine.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    sheets = args.sheets.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    match = BUNDLE_TEMPLATE.search(bundle)
    if not match or 'const BLOOM_BUILD = "' + OLD_BUILD + '";' not in bundle:
        parser.error("Expected a bundled BloomStudio build " + OLD_BUILD + " HTML file.")

    # Decode the app document, apply every patch, re-encode the same way the bundler does.
    app = json.loads(match[2])
    app = patch_play_ui(app)
    app = patch_hud_editor(app)
    app = patch_sprite_import(app)
    app = patch_actor_sheets(app, prepare_sheets(sheets))
    app = patch_hero_poses(app)
    app = patch_version(app)
    template = json.dumps(app, ensure_ascii=True).replace("<", "\\u003c")
    output = bundle[:match.start(2)] + template + bundle[match.end(2):]

    # Outer bundle identity: page title, meta tags, and the scannable ENGINE/BUILD constants.
    output = replace_once(output, "<title>BloomStudio v" + OLD_ENGINE + " \u00b7 build " + OLD_BUILD + "</title>",
                          "<title>BloomStudio v" + NEW_ENGINE + " \u00b7 build " + NEW_BUILD + "</title>")
    output = replace_once(output, '<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
                          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    output = replace_once(output, '<meta name="bloomstudio-build" content="' + OLD_BUILD + '">',
                          '<meta name="bloomstudio-build" content="' + NEW_BUILD + '">')
    output = replace_once(output, 'const ENGINE = "' + OLD_ENGINE + '";', 'const ENGINE = "' + NEW_ENGINE + '";')
    output = replace_once(output, 'const BLOOM_BUILD = "' + OLD_BUILD + '";', 'const BLOOM_BUILD = "' + NEW_BUILD + '";')

    # Write the patched bundle (may be the same path as the input).
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(output, encoding="utf-8", newline="\n")
    print(args.output, len(output), "bytes")


if __name__ == "__main__":
    main()
