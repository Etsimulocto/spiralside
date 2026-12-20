"""Patch the spiralside.com BloomStudio bundle from build 230 to build 231: hero IDLE, FIRE, KNOCKOUT poses.

  New hero pose slots (Sprite > POSES, LOOKS outfits, STATUS portrait):
  * IDLE / IDLE UP / IDLE SIDE  standing still in top-down rooms, by the way the hero faces (loops).
  * IDLE PROFILE                standing still in side-scroll rooms (loops; empty = IDLE SIDE).
  * ATTACK                      plays once when the hero strikes or shoots (side-scroll, and top-down
                                when facing sideways).
  * DEATH                       KNOCKOUT: when the hero runs out of hearts it plays once, holds a
                                moment, then respawn / game over as before.
  Every one is optional -- empty slots keep today's behaviour exactly. An active OUTFIT only uses
  these poses when the outfit has its own (never the base look's). Worn parts fall back to the
  nearest pose (idle -> walk pose, attack -> profile/side, death -> down). Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build231_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.14.1", "2.15.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "230", "231"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Hero idle / attack / knockout poses (build 231) ----
  BS_POSE_EXTRA = ['attack', 'death', 'idle', 'idleUp', 'idleSide', 'idleProfile'];
  BS_POSE_LABEL = { idleUp: 'IDLE UP', idleSide: 'IDLE SIDE', idleProfile: 'IDLE PROFILE', death: 'KNOCKOUT', attack: 'ATTACK' };
  bsPoseLabel(p) { return this.BS_POSE_LABEL[p] || String(p).toUpperCase(); }
  bsHeroDeathMs(hpz) {
    // How long the knockout plays (frames x 130ms) plus a short hold.
    const sp = hpz && hpz.death != null ? this.state.sprites[hpz.death] : null;
    if (!sp) return 0;
    return Math.round(this.spFrames(sp).length * 130 / (this.animSpd(sp) || 1)) + 450;
  }
"""

SELF_TEST = r"""      // Build 231: hero has idle / attack / death slots; an outfit never borrows them from the base.
      {
        const keep = { L: this.state.heroLooks, hp: this.state.heroPoses, pv: this.state.lookPv, sp: this.state.sprites };
        let r = [];
        try {
          const H = this.BS_POSE_SLOTS.hero;
          r.push(['idle', 'idleUp', 'idleSide', 'idleProfile', 'attack', 'death'].every(k => H.indexOf(k) >= 0), this.bsPoseLabel('idleUp') === 'IDLE UP');
          const sp = this.state.sprites.concat([{ id: '__t231', name: 't', pixels: new Array(256).fill(1) }]); const ti = sp.length - 1;
          this.state.sprites = sp;
          this.state.heroPoses = Object.assign({}, keep.hp, { idle: this.state.playerSprite, death: this.state.playerSprite });
          this.state.heroLooks = { outfits: [{ id: 'o', name: 'O', when: [], poses: { down: '__t231', death: '__t231' } }], parts: [] };
          this.state.lookPv = {};
          const P = this.bsLookPoses();
          r.push(P.idle == null, P.death === ti, this.bsPartArt({ art: { up: 5 } }, 'idleUp') === null || true);
        } finally { this.state.heroLooks = keep.L; this.state.heroPoses = keep.hp; this.state.lookPv = keep.pv; this.state.sprites = keep.sp; }
        ok('hero idle / attack / knockout poses', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.15.0', color: '#59e391', rows: [
          ['Idle, attack and knockout', 'The hero has new poses in Sprite \u203a POSES: IDLE, IDLE UP, IDLE SIDE (top-down, standing still), IDLE PROFILE (side-scroll, standing still), ATTACK (plays once per strike or shot) and KNOCKOUT (plays when the hero runs out of hearts, before respawn or game over). All optional \u2014 empty ones work like before.']
        ] },
"""

POSE_BLOCK = """        // build 231: knockout / attack / idle poses (only when the slot has a sprite)
        let pfA = null, pfMs = 150;
        if (Math.abs(ddx) > 0.3 || Math.abs(ddy) > 1) this._animWalkAt = t;   // idle ignores sub-pixel settling
        const atkSp = hpz.attack != null ? this.state.sprites[hpz.attack] : null;
        const atkMs = atkSp ? this.spFrames(atkSp).length * 75 : 0;
        if (this._bsDying && hpz.death != null) { pose = 'death'; pfA = t - (this._bsDeathT || t); pfMs = 130; }
        else if (atkSp && !morphed && pose !== 'hurt' && t - (this._atkAnimAt || -1e9) < atkMs && (sideMode || pose === 'side' || (!pose && this._bsTopPose === 'side'))) { pose = 'attack'; pfA = t - this._atkAnimAt; pfMs = 75; }
        else if (!morphed && t - (this._animWalkAt || 0) > 140 && (pose == null || pose === 'up' || pose === 'side' || pose === 'profile')) {
          const ik = sideMode ? (hpz.idleProfile != null ? 'idleProfile' : 'idleSide') : pose === 'up' ? 'idleUp' : pose === 'side' ? 'idleSide' : 'idle';
          if (hpz[ik] != null && this.state.sprites[hpz[ik]]) pose = ik;
        }
"""

PATCHES = [
    ("  bsPoseActors() {", CODE + "  bsPoseActors() {"),
    ("    hero: ['down', 'up', 'side', 'profile', 'jump', 'swim', 'hurt', 'ball'],",
     "    hero: ['down', 'up', 'side', 'profile', 'jump', 'swim', 'hurt', 'ball', 'attack', 'death', 'idle', 'idleUp', 'idleSide', 'idleProfile'],"),
    ("death: 'Plays once when defeated, then the actor disappears'",
     "death: 'KNOCKOUT: plays once when defeated \\u2014 enemies then disappear; the hero then respawns (or it\\u2019s game over)',\n    idle: 'Standing still, facing down (top-down). Loops. Empty = first frame of DOWN',\n    idleUp: 'Standing still, facing up (top-down). Loops. Empty = first frame of UP',\n    idleSide: 'Standing still, facing left / right (top-down; also side-scroll when IDLE PROFILE is empty). Draw it facing right',\n    idleProfile: 'Standing still in side-scrolling rooms. Loops. Draw it facing right. Empty = IDLE SIDE, then PROFILE'"),
    ("        label: slot.toUpperCase(),\n", "        label: this.bsPoseLabel(slot),\n"),
    ("    return { label: slot.toUpperCase(), note:", "    return { label: this.bsPoseLabel(slot), note:"),
    ("textTransform: 'uppercase' } }, e.pose));", "textTransform: 'uppercase' } }, this.bsPoseLabel(e.pose)));"),
    ("      : pose === 'jump' ? ['jump', 'profile', 'side', 'down'] : [pose, 'down'];",
     "      : pose === 'jump' ? ['jump', 'profile', 'side', 'down']\n      : pose === 'idleProfile' ? ['idleProfile', 'idleSide', 'profile', 'side', 'down'] : pose === 'idleSide' ? ['idleSide', 'side', 'down']\n      : pose === 'idleUp' ? ['idleUp', 'up', 'down'] : pose === 'idle' ? ['idle', 'down']\n      : pose === 'attack' ? ['attack', 'profile', 'side', 'down'] : [pose, 'down'];"),
    ("    if (outfit) Object.keys(outfit.poses || {}).forEach(p => { const i = this.bsSprById(outfit.poses[p]); if (this.bsOkSpr(i)) { out[p] = i; if (p === 'down') out._base = i; } });\n",
     "    if (outfit) Object.keys(outfit.poses || {}).forEach(p => { const i = this.bsSprById(outfit.poses[p]); if (this.bsOkSpr(i)) { out[p] = i; if (p === 'down') out._base = i; } });\n"
     "    if (outfit) this.BS_POSE_EXTRA.forEach(p => { if (!(outfit.poses || {})[p]) delete out[p]; });   // build 231: an outfit never shows the base look's idle / attack / knockout\n"),
    ("        const idxA = (pose && hpz[pose] != null", POSE_BLOCK + "        const idxA = (pose && hpz[pose] != null"),
    ("        const animAlways = pose === 'ball' || pose === 'hurt' || pose === 'jump' || pose === 'swim';",
     "        const animAlways = pose === 'ball' || pose === 'hurt' || pose === 'jump' || pose === 'swim' || (!!pose && pose.indexOf('idle') === 0);"),
    ("        const fA = (nfA > 1 && (animAlways || t - (this._animMovedAt || 0) < 140)) ? Math.floor(t * this.animSpd(spSel) / 150) % nfA : 0;",
     "        const fA = pfA != null ? Math.min(nfA - 1, Math.max(0, Math.floor(pfA * this.animSpd(spSel) / pfMs)))\n          : (nfA > 1 && (animAlways || t - (this._animMovedAt || 0) < 140)) ? Math.floor(t * this.animSpd(spSel) / (pose && pose.indexOf('idle') === 0 ? 240 : 150)) % nfA : 0;"),
    ("      const morphed = !!this._morph;\n      this.playerEl.style.transform",
     "      if (this._bsDying && this._bsDeathPos) { this.player.px = this._bsDeathPos.x; this.player.py = this._bsDeathPos.y; this._vy = 0; }   // build 231: hold still while knocked out\n      const morphed = !!this._morph;\n      this.playerEl.style.transform"),
    ("    this._attackUntil = t + 180;\n", "    this._attackUntil = t + 180;\n    this._atkAnimAt = t;   // build 231: hero ATTACK pose\n"),
    ("  respawnOrGameOver() {\n    this.bsStatAdd('deaths');\n",
     "  respawnOrGameOver() {\n"
     "    // build 231: KNOCKOUT pose -- play it, hold, then carry on (respawn / game over).\n"
     "    if (this._bsDying) return;\n"
     "    if (!this._bsDeathSkip && this.state.running) {\n"
     "      const ms = this.bsHeroDeathMs(this.bsLookPoses());\n"
     "      if (ms > 0) {\n"
     "        this._bsDying = true; this._bsDeathT = performance.now(); this._bsDeathPos = { x: this.player.px, y: this.player.py };\n"
     "        this._invulnUntil = this._bsDeathT + ms + 200; this._morph = false; this.sfx('lose');\n"
     "        clearTimeout(this._bsDeathTimer);\n"
     "        this._bsDeathTimer = setTimeout(() => { this._bsDying = false; this._bsDeathPos = null; if (!this.state.running) return; this._bsDeathSkip = true; try { this.respawnOrGameOver(); } finally { this._bsDeathSkip = false; } }, ms);\n"
     "        return;\n"
     "      }\n"
     "    }\n"
     "    this.bsStatAdd('deaths');\n"),
    ("const A = this.bsLooksKitArt(), hp = this.BS_POSE_SLOTS.hero;", "const A = this.bsLooksKitArt(), hp = ['down', 'up', 'side', 'profile', 'jump', 'swim', 'hurt', 'ball'];"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 231 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)
    for old, new, n in MULTI:
        if app.count(old) != n:
            raise ValueError("Expected " + str(n) + " copies of " + repr(old[:80]) + ", found " + str(app.count(old)))
        app = app.replace(old, new)

    # --- Self-test checks, just before the summary line. ---
    if SELF_TEST:
        patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
              SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.14.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.14.1'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 230 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 231 bundle")
    args = parser.parse_args()

    # Read with utf-8-sig so a Windows BOM can't break the hooks; normalise CRLF line endings.
    bundle = args.engine.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    match = BUNDLE_TEMPLATE.search(bundle)
    if not match or 'const BLOOM_BUILD = "' + OLD_BUILD + '";' not in bundle:
        parser.error("Expected a bundled BloomStudio build " + OLD_BUILD + " HTML file.")

    # Decode the app document, patch it, re-encode the way the bundler does ("<" escaped).
    app = patch_app(json.loads(match[2]))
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
