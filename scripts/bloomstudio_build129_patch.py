"""Patch the spiralside.com BloomStudio bundle from build 128 to build 129: bullets on the ENTITIES shelf.

  * Every projectile is now on Sprite tool -> SPRITES -> ENTITIES, next to the entity looks:
      - "Bullet . <weapon>" for every ranged weapon (Bow arrow, Pistol, Shotgun, SMG, Rifle, Sniper,
        Beam, Missile). Same look as Actor -> weapon -> BULLET.
      - "Enemy bullet . <enemy>" for every enemy (its BULLET slot).
      - "Boss bullet . <boss>" for every boss. NEW: bosses can have their own bullet; before, they
        always fired the turret's bullet.
      - The turret's bullet was already listed (Turret . BULLET).
  * NEW COPY / LOOK / EDIT work the same as for entities. With no custom look, enemy and boss bullets
    use the turret's bullet, and weapon bullets use their built-in coloured shot, which NEW COPY turns
    into pixel art.
  * Deleting a sprite also keeps boss bullets pointing at the right sprite.
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build129_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.20", "2.10.21"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "128", "129"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# Component methods: where each kind of look is stored, and built-in bullet drawings
# ---------------------------------------------------------------------------------------------
BULLET_METHODS = r"""
  // ---- Bullets on the ENTITIES shelf (build 129) ----
  bsLookGet(e) {
    // Sprite index a look uses now (-1 = built-in). Enemy/boss bullets live on the blueprint.
    if (e.kind === 'ebullet') { const b = (this.state.enemies || []).find(x => x.id === e.enemyId); return b && b.spriteShot != null && b.spriteShot >= 0 ? b.spriteShot : -1; }
    if (e.kind === 'bbullet') { const b = this.bossList()[e.boss]; return b && b.spriteShot != null && b.spriteShot >= 0 ? b.spriteShot : -1; }
    return this._skinIdx(e.key);
  }
  bsLookSet(e, v) {
    // Point a look at sprite v (-1 = built-in), then save.
    const val = v == null || v < 0 ? null : v;
    if (e.kind === 'ebullet') {
      this.setState(s => ({ enemies: (s.enemies || []).map(x => x.id === e.enemyId ? Object.assign({}, x, { spriteShot: val }) : x) }));
      setTimeout(() => this.saveState(), 0);
      return;
    }
    if (e.kind === 'bbullet') {
      this.writeBoss(e.boss, b => Object.assign({}, b, { spriteShot: val }));
      setTimeout(() => this.saveState(), 0);
      return;
    }
    this.setEntitySkin(e.key, val == null ? -1 : val);
  }
  bsBulletLooks() {
    // Weapon bullets (ranged weapons), each enemy's bullet, each boss's bullet.
    const out = [];
    Object.keys(this.WEAPONS || {}).forEach(id => {
      const w = this.WEAPONS[id] || {};
      if (!w.ranged) return;
      out.push({ key: 'weapon:' + id + ':shot', kind: 'wshot', weapon: id, state: '', label: 'Bullet \u00b7 ' + (w.name || id) + (id === 'bow' ? ' (arrow)' : '') });
    });
    (this.state.enemies || []).forEach(en => out.push({ key: 'ebullet:' + en.id, kind: 'ebullet', enemyId: en.id, state: '', label: 'Enemy bullet \u00b7 ' + (en.name || 'Enemy') }));
    this.bossList().forEach((b, i) => out.push({ key: 'bbullet:' + i, kind: 'bbullet', boss: i, state: '', label: 'Boss bullet \u00b7 ' + (b.name || ('Boss ' + (i + 1))) }));
    return out;
  }
  bsShotGlyph(id, size) {
    // Built-in weapon bullet, drawn like the game draws it when there's no skin (centred in a square).
    const w = this.WEAPONS[id] || {}, k = size / 32;
    const dims = id === 'missile' ? [16, 8] : id === 'bow' ? [20, 6] : w.beam ? [14, 6] : [10, 6];
    const bg = id === 'missile' ? 'linear-gradient(90deg,#fff,' + w.color + ' 55%,' + w.accent + ')'
      : id === 'bow' ? 'linear-gradient(90deg,' + w.accent + ',' + w.color + ')'
      : 'radial-gradient(circle at 30% 40%,#fff,' + w.color + ')';
    return React.createElement('div', { style: { width: size + 'px', height: size + 'px', display: 'flex', alignItems: 'center', justifyContent: 'center' } },
      React.createElement('div', { style: { width: Math.round(dims[0] * k * 1.4) + 'px', height: Math.round(dims[1] * k * 1.4) + 'px', borderRadius: Math.round(dims[1] * k) + 'px', background: bg } }));
  }
"""

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Bullets (2.10.21): ranged weapons and every enemy have a bullet entry.
      {
        const keys = this.bsEntityLooks().map(e => e.key);
        ok('bullets: the bow arrow and every enemy bullet are listed', keys.includes('weapon:bow:shot') && !keys.includes('weapon:sword:shot') && (this.state.enemies || []).every(en => keys.includes('ebullet:' + en.id)), keys.length);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.21', color: '#f8d66d', rows: [
          ['Bullets on the ENTITIES shelf', 'Every projectile sits with the entity looks: each ranged weapon\u2019s bullet (the bow\u2019s arrow, the missile\u2026), each enemy\u2019s bullet, each boss\u2019s bullet and the turret\u2019s. NEW COPY, LOOK and EDIT work the same.'],
          ['Boss bullets', 'Bosses can have their own bullet now. Without one they still fire the turret\u2019s.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 129 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- New methods, inserted before the shelf's list builder. ---
    patch("  bsEntityLooks() {", BULLET_METHODS + "  bsEntityLooks() {")

    # --- The list: bullets join the entity looks (still sorted by name). ---
    patch("    Object.keys(this.WEAPONS || {}).forEach(id => out.push({ key: 'weapon:' + id,",
          "    this.bsBulletLooks().forEach(b => out.push(b));\n"
          "    Object.keys(this.WEAPONS || {}).forEach(id => out.push({ key: 'weapon:' + id,")

    # --- Built-in look for each bullet kind (enemy and boss bullets fall back to the turret's). ---
    patch("try { g = e.kind === 'weapon' ? this.weaponGlyph(size, e.weapon) : this.entityDefaultGlyph(e.kind, size, e.state || undefined); }",
          "try { g = e.kind === 'weapon' ? this.weaponGlyph(size, e.weapon) : e.kind === 'wshot' ? this.bsShotGlyph(e.weapon, size)"
          " : (e.kind === 'ebullet' || e.kind === 'bbullet') ? (this._noSkin = false, this.entitySkinGlyph('turret', size, 'shot') || (this._noSkin = true, this.entityDefaultGlyph('turret', size, 'shot')))"
          " : this.entityDefaultGlyph(e.kind, size, e.state || undefined); }")

    # --- Shelf rows and NEW COPY read and write through the new accessors. ---
    patch("cur = this._skinIdx(e.key);", "cur = this.bsLookGet(e);")
    patch("() => this.setEntitySkin(e.key, idx)", "() => this.bsLookSet(e, idx)")
    patch("const cur = this._skinIdx(e.key), has", "const cur = this.bsLookGet(e), has")
    patch("this.setEntitySkin(e.key, v);", "this.bsLookSet(e, v);")

    # --- Bosses fire their own bullet when they have one. ---
    patch("sprite: (b.sprite == null ? null : b.sprite), poses: b.poses || null,",
          "sprite: (b.sprite == null ? null : b.sprite), poses: b.poses || null, sprShot: (b.spriteShot == null ? null : b.spriteShot),")

    # --- Deleting a sprite shifts boss bullets too; "Used by" names them. ---
    patch("out.bosses = s.bosses.map(b => Object.assign({}, b, { sprite: m(b.sprite), poses: mp(b.poses) }));",
          "out.bosses = s.bosses.map(b => Object.assign({}, b, { sprite: m(b.sprite), poses: mp(b.poses), spriteShot: m(b.spriteShot) }));")
    patch("out.boss = Object.assign({}, s.boss, { sprite: m(s.boss.sprite), poses: mp(s.boss.poses) });",
          "out.boss = Object.assign({}, s.boss, { sprite: m(s.boss.sprite), poses: mp(s.boss.poses), spriteShot: m(s.boss.spriteShot) });")
    patch("(s.enemies || []).forEach(e => add(e.spriteShot, (e.name || 'Enemy') + ' bullet'));",
          "(s.enemies || []).forEach(e => add(e.spriteShot, (e.name || 'Enemy') + ' bullet'));\n"
          "    this.bossList().forEach((b, i) => add(b.spriteShot, (b.name || ('Boss ' + (i + 1))) + ' bullet'));")

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.20'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.20'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 128 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 129 bundle")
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
