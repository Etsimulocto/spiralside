"""Patch the spiralside.com BloomStudio bundle from build 219 to build 220: hero LOOKS (stage 1).

  Actor > Hero > LOOKS - the hero's look changes with what they have:
  * BASE = the hero's normal poses (street clothes).
  * OUTFITS: full alternate pose sets (any of DOWN / UP / SIDE / PROFILE / JUMP / SWIM / HURT / BALL;
    empty = base) with a WHEN rule (all must hold: gear, power, weapon / wand, variable). The first
    outfit whose WHEN holds wins; up / down arrows set the order.
  * WORN PARTS: Parts-shelf pieces (sprites marked PART: ...) layered live over the current look,
    each with its own WHEN; BEHIND draws it behind the body (in front when facing up). Uses the
    Builder's compositor and pose fallbacks; cached, so no per-frame cost. Not drawn in ball form.
  * PREVIEW chips ("has Boots", "has Morph Ball"...) show the result in the editor.
  * Saved with the project and backups (sprite ids, so deleting / moving sprites is safe).
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build220_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.12.1", "2.13.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "219", "220"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Hero LOOKS: outfits + live worn parts (build 220) ----
  bsLookCondOpts() {
    // Everything a WHEN rule can test: [code, label, group].
    const out = [];
    this.BS_GEAR_LIST.concat([['cape', 'Cape']]).forEach(([k, l]) => out.push(['gear:' + k, l, 'GEAR']));
    this.REWARD_POWERS.forEach(([k, l]) => out.push(['power:' + k, l, 'POWERS']));
    Object.keys(this.WEAPONS || {}).forEach(k => out.push(['weapon:' + k, (this.WEAPONS[k] || {}).name || k, 'WEAPONS & WANDS']));
    Object.keys(this.state.vars || {}).forEach(k => out.push(['var:' + k, k + ' > 0', 'VARIABLES']));
    return out;
  }
  bsLookCondLabel(code) { const o = this.bsLookCondOpts().find(x => x[0] === code); return o ? o[1] : String(code || '').split(':').pop(); }
  bsLookHas(code) {
    // Does the hero have this right now? In the editor: the PREVIEW ticks.
    const s = this.state;
    if (!s.running) return !!(s.lookPv || {})[code];
    const off = ((this._collected || {}).__off) || {};
    if (off[code]) return false;
    const i = String(code).indexOf(':'), k = String(code).slice(0, i), v = String(code).slice(i + 1);
    if (k === 'gear') return !!(s.gear || {})[v];
    if (k === 'power') return !!(this._runAbilities || {})[v];
    if (k === 'weapon') return (this.runWeapons || [s.weaponId]).indexOf(v) >= 0;
    if (k === 'var') return Number((this._vars || {})[v]) > 0;
    return false;
  }
  bsLookPoses() {
    // Hero pose map for the current look: base poses, overridden by the active outfit. Also works out
    // the worn parts (this._lookParts) and a key for the combination (this._lookKey).
    const s = this.state, L = s.heroLooks || {}, base = s.heroPoses || {};
    const okWhen = w => (w || []).every(c => this.bsLookHas(c));
    const outfit = (L.outfits || []).find(o => o && okWhen(o.when)) || null;
    const out = Object.assign({}, base);
    if (outfit) Object.keys(outfit.poses || {}).forEach(p => { const i = this.bsSprById(outfit.poses[p]); if (this.bsOkSpr(i)) { out[p] = i; if (p === 'down') out._base = i; } });
    const parts = (L.parts || []).filter(p => p && p.part && okWhen(p.when));
    this._lookOutfit = outfit; this._lookParts = parts;
    this._lookKey = (outfit ? outfit.id : '') + '|' + parts.map(p => p.id + (p.behind ? 'b' : '')).join(',');
    return out;
  }
  bsPxURL(px) {
    // Pixels -> PNG data URL (cached).
    this._pxuC = this._pxuC || {};
    const key = px.join('');
    if (this._pxuC[key]) return this._pxuC[key];
    const n = this.pxN(px), cv = document.createElement('canvas'); cv.width = n; cv.height = n;
    const g = cv.getContext('2d'), pc = this.state.penColors || this.PEN_COLORS;
    for (let i = 0; i < n * n; i++) { const v = px[i]; if (v) { g.fillStyle = pc[v] || '#000'; g.fillRect(i % n, Math.floor(i / n), 1, 1); } }
    if (Object.keys(this._pxuC).length > 160) this._pxuC = {};
    return (this._pxuC[key] = cv.toDataURL());
  }
  bsLookURL(idx, f, pose) {
    // The hero image for a pose frame with the worn parts layered on (plain sprite when none).
    const parts = this._lookParts || [];
    if (!parts.length || pose === 'ball' || !this.state.sprites[idx]) return this.spriteDataURL(idx, f);
    if (this._lookCS !== this.state.sprites) { this._lookCS = this.state.sprites; this._lookC = new Map(); }
    const key = idx + '|' + pose + '|' + this._lookKey;
    let frames = this._lookC.get(key);
    if (!frames) {
      const P = this.bsParts(), bodyFrames = this.spFrames(this.state.sprites[idx]), n = this.pxN(bodyFrames[0]);
      const behind = [], front = [];
      parts.forEach(w => {
        const part = P[w.part]; if (!part) return;
        const si = this.bsPartArt(part, pose === 'swim' || pose === 'hurt' ? 'side' : pose); if (si == null) return;
        const fr = this.spFrames(this.state.sprites[si]); if (this.pxN(fr[0]) !== n) return;
        (w.behind && pose !== 'up' ? behind : front).push({ frames: fr, dx: 0, dy: 0, bob: true });
      });
      frames = this.bsCompose(bodyFrames, behind.concat([{ body: true }], front));
      this._lookC.set(key, frames);
    }
    return this.bsPxURL(frames[(f || 0) % frames.length]);
  }
  bsLooksEdit(fn) {
    this.setState(s => { const L = JSON.parse(JSON.stringify(s.heroLooks || {})); L.outfits = L.outfits || []; L.parts = L.parts || []; fn(L); return { heroLooks: L }; });
    clearTimeout(this._looksT); this._looksT = setTimeout(() => this.saveState(), 400);
  }
  bsHeroLooksUI() {
    // Actor > Hero > LOOKS panel.
    const h = React.createElement, s = this.state, L = s.heroLooks || {}, pv = s.lookPv || {};
    const opts = this.bsLookCondOpts(), groups = [];
    opts.forEach(o => { if (groups.indexOf(o[2]) < 0) groups.push(o[2]); });
    const lab = (t, extra) => h('div', { 'data-secskip': '1', style: Object.assign({ fontSize: '8px', letterSpacing: '1px', color: '#7a7f9c', margin: '10px 0 5px' }, extra || {}) }, t);
    const btn = (label, fn, col, tip, on) => h('button', { onClick: fn, title: tip || '', style: { padding: '4px 7px', border: '1px solid ' + (on ? (col || '#d85cff') : '#2b3150'), borderRadius: '3px', background: on ? 'rgba(216,92,255,0.12)' : '#20243b', color: on ? '#f7f3ff' : (col || '#b6b0ca'), fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    const selSt = { flex: 1, minWidth: 0, padding: '3px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' };
    const condSel = (onAdd, key) => h('select', { key: key, value: '', onKeyDown: e => e.stopPropagation(), onChange: e => { if (e.target.value) onAdd(e.target.value); }, style: selSt },
      [h('option', { key: 'n', value: '' }, '\uff0b when has\u2026')].concat(groups.map(g => h('optgroup', { key: g, label: g }, opts.filter(o => o[2] === g).map(o => h('option', { key: o[0], value: o[0] }, o[1]))))));
    const whenRow = (when, set) => h('div', { 'data-secskip': '1', style: { display: 'flex', flexWrap: 'wrap', gap: '3px', alignItems: 'center', margin: '4px 0' } },
      h('span', { style: { fontSize: '8px', color: '#7a7f9c', letterSpacing: '1px' } }, 'WHEN'),
      (when || []).length ? (when || []).map((c, i) => h('button', { key: c, title: 'Remove this rule', onClick: () => set((when || []).filter((x, j) => j !== i)), style: { padding: '2px 6px', border: '1px solid #59e391', borderRadius: '10px', background: 'rgba(89,227,145,0.1)', color: '#59e391', fontSize: '8px', cursor: 'pointer', fontFamily: 'inherit' } }, (i ? '+ ' : '') + this.bsLookCondLabel(c) + ' \u2715'))
        : h('span', { style: { fontSize: '8px', color: '#5b6079' } }, 'always'),
      h('div', { style: { flex: '1 1 110px', display: 'flex', minWidth: 0 } }, condSel(c => { if ((when || []).indexOf(c) < 0) set((when || []).concat([c])); }, 'add')));
    const sprOpts = (s.sprites || []).map((sp, i) => sp && sp.id && this.spriteHasArt(i) ? [sp.id, sp.name || ('sprite ' + (i + 1))] : null).filter(Boolean);
    const poses = this.BS_POSE_SLOTS.hero;
    const card = (kids, key) => h('div', { key: key, 'data-secskip': '1', style: { padding: '7px', margin: '5px 0', border: '1px solid #2b3150', borderRadius: '4px', background: '#141829' } }, kids);
    // Preview: the look as it would be with the ticked items.
    const P = this.bsLookPoses();
    const pvImg = (p) => { const idx = P[p] != null ? P[p] : (p === 'down' ? (P._base != null ? P._base : s.playerSprite) : null); if (idx == null || !this.bsOkSpr(idx)) return null;
      return h('div', { key: p, style: { display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '2px' } },
        h('div', { 'data-art': '1', style: { width: '44px', height: '44px', backgroundImage: 'url(' + this.bsLookURL(idx, 0, p) + ')', backgroundSize: 'contain', backgroundRepeat: 'no-repeat', backgroundPosition: 'center', imageRendering: 'pixelated' } }),
        h('span', { style: { fontSize: '7px', color: '#7a7f9c', letterSpacing: '1px' } }, p.toUpperCase())); };
    const outfits = L.outfits || [], parts = L.parts || [], shelf = this.bsParts(), shelfKeys = Object.keys(shelf);
    const used = []; outfits.concat(parts).forEach(x => (x && x.when || []).forEach(c => { if (used.indexOf(c) < 0) used.push(c); }));
    return h('div', { 'data-sec': '1', style: { marginTop: '18px' } },
      h('div', { title: 'Change how the hero looks as they find gear, powers and weapons', style: { display: 'flex', alignItems: 'baseline', gap: '8px', marginBottom: '6px', cursor: 'help' } },
        h('span', { style: { fontSize: '12px', letterSpacing: '1px', color: '#ff75bd' } }, 'LOOKS'),
        h('span', { style: { fontSize: '8px', color: '#5b6079' } }, 'outfits + parts that come with what you find')),
      h('div', { 'data-secskip': '1', style: { fontSize: '9px', color: '#7a7f9c', lineHeight: 1.55 } }, 'BASE = the hero\u2019s normal poses (Sprite \u203a POSES) \u2014 street clothes. An OUTFIT swaps in its own poses when its WHEN holds (first one wins). WORN PARTS layer on top.'),
      lab(used.length ? 'PREVIEW \u00b7 AS IF THE HERO HAS (items your rules use)' : 'PREVIEW \u00b7 AS IF THE HERO HAS'),
      h('div', { 'data-secskip': '1', style: { display: 'flex', flexWrap: 'wrap', gap: '3px' } }, (used.length ? opts.filter(o => used.indexOf(o[0]) >= 0) : opts.filter(o => o[2] === 'GEAR' || o[2] === 'POWERS')).map(o => h('div', { key: o[0] }, btn(o[1], () => this.setState({ lookPv: Object.assign({}, pv, { [o[0]]: !pv[o[0]] }) }), '#59e391', 'Preview only (not saved)', !!pv[o[0]])))),
      h('div', { 'data-secskip': '1', style: { display: 'flex', justifyContent: 'center', gap: '10px', padding: '9px', margin: '6px 0', borderRadius: '4px', background: 'repeating-conic-gradient(#151a30 0 25%, #0e1120 0 50%) 0 0/12px 12px' } },
        ['down', 'up', 'side', 'profile'].map(pvImg)),
      h('div', { 'data-secskip': '1', style: { fontSize: '9px', color: this._lookOutfit ? '#f8d66d' : '#7a7f9c', textAlign: 'center' } }, 'Wearing: ' + (this._lookOutfit ? (this._lookOutfit.name || 'outfit') : 'BASE (street clothes)') + ((this._lookParts || []).length ? ' + ' + this._lookParts.map(p => (shelf[p.part] || {}).name || 'part').join(', ') : '')),
      lab('OUTFITS \u00b7 first match wins', { color: '#f8d66d' }),
      outfits.map((o, oi) => card([
        h('div', { key: 'hd', style: { display: 'flex', gap: '4px', alignItems: 'center' } },
          h('input', { value: o.name || '', placeholder: 'outfit name', onKeyDown: e => e.stopPropagation(), onChange: e => { const v = e.target.value; this.bsLooksEdit(x => { x.outfits[oi].name = v; }); }, style: Object.assign({}, selSt, { fontSize: '10px', padding: '4px 6px' }) }),
          btn('\u25b2', () => this.bsLooksEdit(x => { if (oi > 0) { const t = x.outfits[oi]; x.outfits[oi] = x.outfits[oi - 1]; x.outfits[oi - 1] = t; } }), null, 'Higher priority'),
          btn('\u25bc', () => this.bsLooksEdit(x => { if (oi < x.outfits.length - 1) { const t = x.outfits[oi]; x.outfits[oi] = x.outfits[oi + 1]; x.outfits[oi + 1] = t; } }), null, 'Lower priority'),
          btn('\u2715', () => { if (window.confirm('Remove the outfit \u201c' + (o.name || 'outfit') + '\u201d? (its sprites stay)')) this.bsLooksEdit(x => { x.outfits.splice(oi, 1); }); }, '#ff6f91', 'Remove this outfit')),
        h('div', { key: 'w' }, whenRow(o.when, w => this.bsLooksEdit(x => { x.outfits[oi].when = w; }))),
        h('div', { key: 'p', style: { display: 'grid', gridTemplateColumns: 'auto 1fr', gap: '3px 6px', alignItems: 'center', marginTop: '4px' } }, poses.map(p => [
          h('span', { key: p + 'l', style: { fontSize: '8px', color: '#7a7f9c', letterSpacing: '1px' } }, p.toUpperCase()),
          h('select', { key: p, value: (o.poses || {})[p] || '', onKeyDown: e => e.stopPropagation(), onChange: e => { const v = e.target.value; this.bsLooksEdit(x => { x.outfits[oi].poses = Object.assign({}, x.outfits[oi].poses || {}); if (v) x.outfits[oi].poses[p] = v; else delete x.outfits[oi].poses[p]; }); }, style: selSt },
            [h('option', { key: 'n', value: '' }, '\u2014 base pose \u2014')].concat(sprOpts.map(([id, nm]) => h('option', { key: id, value: id }, nm))))]))
      ], 'o' + (o.id || oi))),
      h('div', { 'data-secskip': '1', style: { display: 'flex' } }, btn('\uff0b ADD OUTFIT', () => this.bsLooksEdit(x => { x.outfits.push({ id: 'of_' + Date.now().toString(36), name: 'Outfit ' + (x.outfits.length + 1), when: [], poses: {} }); }), '#f8d66d', 'A whole new set of hero poses')),
      lab('WORN PARTS \u00b7 layered on top', { color: '#78a9ff' }),
      shelfKeys.length ? null : h('div', { 'data-secskip': '1', style: { fontSize: '9px', color: '#5b6079', lineHeight: 1.55 } }, 'No parts yet \u2014 in Sprite, set PART: (Headwear, Cape\u2026) on a sprite. Name them like \u201cboots down\u201d, \u201cboots side\u201d to give each pose its own art.'),
      parts.map((w, wi) => card([
        h('div', { key: 'hd', style: { display: 'flex', gap: '4px', alignItems: 'center' } },
          h('select', { value: w.part || '', onKeyDown: e => e.stopPropagation(), onChange: e => { const v = e.target.value; this.bsLooksEdit(x => { x.parts[wi].part = v; }); }, style: selSt },
            [h('option', { key: 'n', value: '' }, 'pick a part\u2026')].concat(shelfKeys.map(k => h('option', { key: k, value: k }, (shelf[k].slot || '').toUpperCase() + ' \u00b7 ' + shelf[k].name)))),
          btn(w.behind ? 'BEHIND' : 'IN FRONT', () => this.bsLooksEdit(x => { x.parts[wi].behind = !x.parts[wi].behind; }), '#78a9ff', 'Behind the body (capes, wings) or in front (helmets, boots)', !!w.behind),
          btn('\u2715', () => this.bsLooksEdit(x => { x.parts.splice(wi, 1); }), '#ff6f91', 'Stop wearing this part')),
        h('div', { key: 'w' }, whenRow(w.when, ww => this.bsLooksEdit(x => { x.parts[wi].when = ww; })))
      ], 'p' + (w.id || wi))),
      shelfKeys.length ? h('div', { 'data-secskip': '1', style: { display: 'flex' } }, btn('\uff0b ADD WORN PART', () => this.bsLooksEdit(x => { x.parts.push({ id: 'wp_' + Date.now().toString(36), part: shelfKeys[0], when: [], behind: false }); }), '#78a9ff', 'Layer a part over the hero when its WHEN holds')) : null);
  }
"""

SELF_TEST = r"""      // Build 220: hero LOOKS - outfit by WHEN, base fallback.
      {
        const keep = { L: this.state.heroLooks, pv: this.state.lookPv }; let r = [];
        try {
          const si = (this.state.sprites || []).findIndex((sp, i) => sp && sp.id && this.spriteHasArt(i));
          if (si >= 0) {
            const id = this.state.sprites[si].id;
            this.state.heroLooks = { outfits: [{ id: 'o1', name: 'Suit', when: ['gear:tunic'], poses: { down: id } }], parts: [] };
            this.state.lookPv = {}; const a = this.bsLookPoses();
            this.state.lookPv = { 'gear:tunic': true }; const b = this.bsLookPoses();
            r = [a._base == null && !this._lookOutfit === false ? true : a._base == null, b._base === si, this._lookOutfit && this._lookOutfit.id === 'o1', this.bsLookCondOpts().some(o => o[0] === 'power:morph')];
          } else r = [true];
        } finally { this.state.heroLooks = keep.L; this.state.lookPv = keep.pv; this.bsLookPoses(); }
        ok('hero LOOKS: outfit swaps in with its WHEN, base otherwise', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.13.0', color: '#ff75bd', rows: [
          ['Hero looks', 'Actor \u203a Hero \u203a LOOKS: the hero starts in BASE (street clothes). OUTFITS swap in whole pose sets WHEN the hero has certain gear, powers or weapons (first match wins). WORN PARTS from your Parts shelf layer on live \u2014 boots appear when you find Boots, a cape when you get the Cape. PREVIEW shows it without playing.']
        ] },
"""

PATCHES = [
    ("  bsHeroGlowCfg() {", CODE + "  bsHeroGlowCfg() {"),
    ("        const hpz = this.state.heroPoses || {};", "        const hpz = this.bsLookPoses();"),
    ("? hpz[pose] : this.state.playerSprite;", "? hpz[pose] : (hpz._base != null ? hpz._base : this.state.playerSprite);"),
    ("if (fA !== this._animPF || idxA !== this._animPI) { this._animPF = fA; this._animPI = idxA;",
     "if (fA !== this._animPF || idxA !== this._animPI || this._lookKey !== this._animPK) { this._animPF = fA; this._animPI = idxA; this._animPK = this._lookKey;"),
    ("const uA = this.spriteDataURL(idxA, fA); if (uA) this.playerImgEl.style.backgroundImage = 'url(' + uA + ')'; }",
     "const uA = this.bsLookURL(idxA, fA, pose || 'down'); if (uA) this.playerImgEl.style.backgroundImage = 'url(' + uA + ')'; }"),
    ("heroGlowEl: s.actorIndex === 0 ? this.bsMenuSafe('hero glow', () => this.bsHeroGlowUI()) : null,",
     "heroGlowEl: s.actorIndex === 0 ? this.bsMenuSafe('hero glow', () => this.bsHeroGlowUI()) : null,\n      heroLooksEl: s.actorIndex === 0 ? this.bsMenuSafe('hero looks', () => this.bsHeroLooksUI()) : null,"),
    ('<div>{{ heroGlowEl }}</div>', '<div>{{ heroGlowEl }}</div>\n              <div>{{ heroLooksEl }}</div>'),
    ("'menuDesign','endings','pageTarget','imageLib','heroGlow'];", "'menuDesign','endings','pageTarget','imageLib','heroGlow','heroLooks'];"),
    ("      heroGlow: this.state.heroGlow || null,\n", "      heroGlow: this.state.heroGlow || null,\n      heroLooks: this.state.heroLooks || null,\n"),
    ("          if (d.heroGlow && typeof d.heroGlow === 'object') next.heroGlow = d.heroGlow;", "          if (d.heroGlow && typeof d.heroGlow === 'object') next.heroGlow = d.heroGlow;\n          if (d.heroLooks && typeof d.heroLooks === 'object') next.heroLooks = d.heroLooks;"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 220 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.12.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.12.1'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 219 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 220 bundle")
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
