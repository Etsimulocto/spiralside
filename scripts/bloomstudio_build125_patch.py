"""Patch the spiralside.com BloomStudio bundle from build 124 to build 125: the layered Sprite Builder.

Phase 3 of the Sprite Builder spec (claude.ai doc "BloomStudio Sprite Builder spec"):

  * The POSES panel gets a BUILDER tab. Start it from an actor's current poses: those become the
    BODY. Then stack layers (Hair, Headwear, Cape, Weapon...) back to front, pick a part for each,
    and BAKE: every pose is composited into ordinary sprites and assigned to the actor.
  * Parts are library sprites with a PART slot. A part's pose comes from the end of its name:
    "iron helm" is the front art, "iron helm up" / "iron helm side" / "iron helm profile" the
    others. Missing poses fall back (profile -> side -> front).
  * A 1-frame part bobs with the body's walk automatically; a part with the same frame count as
    the body is drawn frame for frame. NUDGE moves a layer per pose for this actor only.
  * HIDES: a closed helmet can hide Hair. FRONT IN UP VIEW: a cape behind the body comes in front
    in the back view.
  * The recipe is saved with the project, so swapping a helmet and pressing BAKE again rebuilds
    every pose. Baked sprites go in the Baked/<actor> folder and are overwritten, never piled up.
  * Five new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build125_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.16", "2.10.17"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "124", "125"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# Component methods
# ---------------------------------------------------------------------------------------------
BUILDER_METHODS = r"""
  // ---- Sprite Builder (build 125) ----
  // Pose-word endings recognised in part names ("iron helm side"); front/back are aliases.
  BS_POSE_WORDS = { down: 'down', front: 'down', up: 'up', back: 'up', side: 'side', profile: 'profile',
    jump: 'jump', hurt: 'hurt', attack: 'attack', death: 'death', ball: 'ball' };
  bsPartInfo(sp) {
    // Which part a sprite belongs to and which pose it draws, from its slot and name.
    const name = String((sp && sp.name) || '').trim();
    const m = /^(.*\S)[\s_-]+([A-Za-z]+)$/.exec(name);
    const word = m ? this.BS_POSE_WORDS[m[2].toLowerCase()] : null;
    const base = word ? m[1] : name;
    return { key: (sp.slot || '') + '|' + base.toLowerCase(), name: base, pose: word || 'down' };
  }
  bsParts() {
    // Every part in the library: key -> { slot, name, art: { pose: sprite index } }.
    const out = {};
    (this.state.sprites || []).forEach((sp, i) => {
      if (!sp || !sp.slot) return;
      const p = this.bsPartInfo(sp);
      const e = out[p.key] = out[p.key] || { key: p.key, slot: sp.slot, name: p.name, art: {} };
      if (e.art[p.pose] == null) e.art[p.pose] = i;
    });
    return out;
  }
  bsPartArt(part, pose) {
    // A part's sprite index for a pose, with fallbacks: profile -> side -> front; jump -> profile -> side -> front.
    if (!part) return null;
    const A = part.art, chain = pose === 'profile' ? ['profile', 'side', 'down']
      : pose === 'jump' ? ['jump', 'profile', 'side', 'down'] : [pose, 'down'];
    for (const k of chain) if (A[k] != null && this.bsOkSpr(A[k])) return A[k];
    return null;
  }
  bsTopRow(px, n) {
    // First row with any pixel (used to follow the body's walk bob); -1 when blank.
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (px[y * n + x]) return y;
    return -1;
  }
  bsCompose(bodyFrames, entries) {
    // Pure: draw stack entries back to front over transparent frames the body's size.
    // entry = { body: true } or { frames: [pixels...], dx, dy, bob: bool }; index 0 = transparent.
    const n = this.pxN(bodyFrames[0]), N = n * n;
    const tops = bodyFrames.map(f => this.bsTopRow(f, n)), top0 = tops[0];
    return bodyFrames.map((bf, f) => {
      const out = new Array(N).fill(0);
      entries.forEach(e => {
        let src, dx = 0, dy = 0;
        if (e.body) src = bf;
        else {
          if (!e.frames || !e.frames.length) return;
          if (this.pxN(e.frames[0]) !== n) return;
          src = e.frames.length === bodyFrames.length ? e.frames[f] : e.frames[f % e.frames.length];
          dx = e.dx || 0; dy = e.dy || 0;
          if (e.bob && e.frames.length === 1 && top0 >= 0 && tops[f] >= 0) dy += tops[f] - top0;
        }
        for (let y = 0; y < n; y++) {
          const ty = y + dy; if (ty < 0 || ty >= n) continue;
          for (let x = 0; x < n; x++) {
            const v = src[y * n + x]; if (!v) continue;
            const tx = x + dx; if (tx < 0 || tx >= n) continue;
            out[ty * n + tx] = v;
          }
        }
      });
      return out;
    });
  }
  bsSprById(id) {
    // Sprite index for a stable id (null when gone).
    if (!id) return null;
    const i = (this.state.sprites || []).findIndex(sp => sp && sp.id === id);
    return i >= 0 ? i : null;
  }
  bsRecipePose(r, pose, parts) {
    // Composited frames for one pose of a recipe, plus any parts that didn't fit; null without body art.
    const bi = this.bsSprById((r.body || {})[pose]);
    if (!this.bsOkSpr(bi)) return null;
    const bodySp = this.state.sprites[bi], bodyFrames = this.spFrames(bodySp), n = this.pxN(bodyFrames[0]);
    const on = (r.stack || []).filter(L => L.body || (L.on !== false && L.part));
    const hidden = new Set();
    on.forEach(L => { if (!L.body) (L.hides || []).forEach(sl => hidden.add(sl)); });
    let order = on.filter(L => L.body || !hidden.has(L.slot));
    if (pose === 'up') {
      // FRONT IN UP VIEW: layers stacked behind the body move just in front of it.
      const bodyAt = order.findIndex(L => L.body);
      const lift = order.filter((L, i) => i < bodyAt && L.frontInUp);
      if (lift.length) { order = order.filter(L => lift.indexOf(L) < 0); const b = order.findIndex(L => L.body); order.splice(b + 1, 0, ...lift); }
    }
    const misfit = [];
    const entries = order.map(L => {
      if (L.body) return { body: true };
      const si = this.bsPartArt(parts[L.part], pose);
      if (si == null) return null;
      const fr = this.spFrames(this.state.sprites[si]);
      if (this.pxN(fr[0]) !== n) { misfit.push(parts[L.part].name); return null; }
      const fit = (L.fit || {})[pose] || [0, 0];
      return { frames: fr, dx: fit[0], dy: fit[1], bob: true };
    }).filter(Boolean);
    return { frames: this.bsCompose(bodyFrames, entries), bodyIdx: bi, misfit };
  }
  bsPixURL(px) {
    // Data URL for a raw pixel array (cached by content).
    const C = this._bsPixC = this._bsPixC || new Map(), k = px.join('');
    if (C.has(k)) return C.get(k);
    const n = this.pxN(px), cv = document.createElement('canvas'); cv.width = n; cv.height = n;
    const ctx = cv.getContext('2d'), pc = this.state.penColors || this.PEN_COLORS;
    for (let i = 0; i < n * n; i++) { const v = px[i]; if (v) { ctx.fillStyle = pc[v] || '#000'; ctx.fillRect(i % n, Math.floor(i / n), 1, 1); } }
    const u = cv.toDataURL();
    if (C.size > 400) C.clear();
    C.set(k, u);
    return u;
  }
  bsAnimTick() {
    // Animate every builder preview on screen (data-bs-anim = frame URLs separated by spaces).
    if (this._bsAnimTimer) return;
    this._bsAnimTimer = setInterval(() => {
      const els = document.querySelectorAll('[data-bs-anim]');
      if (!els.length) return;
      const f = Math.floor(performance.now() / 150);
      els.forEach(el => {
        const urls = el.getAttribute('data-bs-anim').split(' '), u = urls[f % urls.length];
        if (el._bsU !== u) { el._bsU = u; el.style.backgroundImage = 'url(' + u + ')'; }
      });
    }, 150);
  }
  bsRecipeEdit(a, fn) {
    // Change one actor's recipe through a function on a copy, then save.
    this.setState(s => {
      const all = Object.assign({}, s.bsRecipes || {});
      if (!all[a.key]) return {};
      const r = JSON.parse(JSON.stringify(all[a.key]));
      const next = fn(r);
      all[a.key] = next || r;
      return { bsRecipes: all };
    });
    setTimeout(() => this.saveState(), 0);
  }
  bsStartRecipe(a) {
    // New recipe: the actor's current poses become the BODY; the stack starts with just the body.
    const fixed = this.bsFixIds(this.state.sprites || []);
    if (fixed !== this.state.sprites) this.setState({ sprites: fixed });
    const body = {};
    this.BS_POSE_SLOTS[a.kind].forEach(k => {
      const i = this.bsPoseGet(a, k);
      if (this.bsOkSpr(i) && fixed[i] && fixed[i].id && !fixed[i].bakedFrom) body[k] = fixed[i].id;
    });
    if (!Object.keys(body).length) { this.log('Give ' + a.label + ' at least a DOWN pose first \u2014 that becomes the body.', '#ff9d5c'); return; }
    this.setState(s => ({ bsRecipes: Object.assign({}, s.bsRecipes || {}, { [a.key]: { body, stack: [{ id: 'body', body: true }] } }), bsLayerSel: null }));
    setTimeout(() => this.saveState(), 0);
    this.log('Builder started for ' + a.label + ' \u2014 its poses are the body. Add layers, then BAKE.', '#d85cff');
  }
  bsBake(a) {
    // Composite every pose that has body art into sprites named "<actor> \u00b7 <pose>" and assign them.
    const r = (this.state.bsRecipes || {})[a.key];
    if (!r) return;
    const parts = this.bsParts(), sprites = this.state.sprites.slice(), assign = [], misfit = new Set();
    let added = 0;
    this.BS_POSE_SLOTS[a.kind].forEach(pose => {
      const res = this.bsRecipePose(r, pose, parts);
      if (!res) return;
      res.misfit.forEach(m => misfit.add(m));
      const bodySp = sprites[res.bodyIdx];
      const baked = { name: a.label + ' \u00b7 ' + pose, pixels: res.frames[0], frames: res.frames.slice(1),
        bakedFrom: a.key, bakedPose: pose, folder: 'Baked/' + a.label };
      ['spd', 'gscale', 'anchor', 'mask', 'solid'].forEach(k => { if (bodySp[k] != null) baked[k] = bodySp[k]; });
      let idx = sprites.findIndex(sp => sp && sp.bakedFrom === a.key && sp.bakedPose === pose);
      if (idx >= 0) sprites[idx] = Object.assign({}, baked, { id: sprites[idx].id });
      else { idx = sprites.length; sprites.push(baked); added++; }
      assign.push([pose, idx]);
    });
    if (!assign.length) { this.log('Nothing to bake \u2014 the body has no poses.', '#ff9d5c'); return; }
    if (sprites.length > this.capFor('sprites')) { this.openUpgrade('sprites'); return; }
    this.setState({ sprites: this.bsFixIds(sprites) });
    assign.forEach(([pose, idx]) => this.bsPoseSet(a, pose, idx));
    this.log('Baked ' + a.label + ': ' + assign.map(x => x[0]).join(' \u00b7 ') + (added ? ' (' + added + ' new sprites)' : ''), '#59e391');
    if (misfit.size) this.log('Skipped (not the body\u2019s size): ' + [...misfit].join(', '), '#ff9d5c');
  }
  bsBuilder() {
    // The BUILDER tab of the POSES panel.
    if (this.state.bsPanelMode !== 'builder' || this.state.activeTool !== 'Sprite') return null;
    const h = React.createElement, s = this.state, a = this.bsPoseActor(), r = (s.bsRecipes || {})[a.key];
    const small = { fontSize: '8px', color: '#5b6079', lineHeight: 1.5 };
    const btn = (label, onClick, extra, title) => h('button', { onClick, title: title || '', style: Object.assign({ padding: '5px 7px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#b6b0ca', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' }, extra || {}) }, label);
    const hot = { borderColor: '#d85cff', color: '#d85cff', background: 'rgba(216,92,255,0.1)' };
    if (!r) {
      return h('div', null,
        h('div', { style: Object.assign({ marginBottom: '10px' }, small) }, 'Dress ' + a.label + ' in layers: hair, helmets, capes, weapons. Its current poses become the BODY; parts are library sprites with a PART slot. BAKE turns the stack into poses.'),
        btn('START FROM CURRENT POSES', () => this.bsStartRecipe(a), Object.assign({ width: '100%', padding: '8px' }, hot)));
    }
    this.bsAnimTick();
    const parts = this.bsParts(), slots = this.BS_POSE_SLOTS[a.kind];
    const withBody = slots.filter(k => this.bsOkSpr(this.bsSprById((r.body || {})[k])));
    const pose = slots.includes(s.bsBuildPose) ? s.bsBuildPose : (withBody[0] || 'down');
    // Live previews of every pose.
    const cards = slots.map(k => {
      const res = this.bsRecipePose(r, k, parts), sel = k === pose;
      const box = { width: '40px', height: '40px', margin: '0 auto', backgroundSize: '100% 100%', imageRendering: 'pixelated', boxSizing: 'border-box' };
      const thumb = res ? h('div', { 'data-bs-anim': res.frames.map(f => this.bsPixURL(f)).join(' '), style: Object.assign(box, { backgroundImage: 'url(' + this.bsPixURL(res.frames[0]) + ')' }) })
        : h('div', { style: Object.assign(box, { border: '1px dashed #2b3150', borderRadius: '3px' }) });
      return h('div', { key: 'c' + k, onClick: () => this.setState({ bsBuildPose: k }), title: res ? 'Preview of ' + k + '. Click to nudge layers in this pose.' : 'No body art for ' + k + ' \u2014 pick the pose, then BODY \u2190 CURRENT SPRITE.',
        style: { padding: '5px 2px 4px', borderRadius: '4px', cursor: 'pointer', textAlign: 'center', border: '1px solid ' + (sel ? '#d85cff' : '#1b1f36'), background: sel ? 'rgba(216,92,255,0.12)' : '#12152a' } },
        thumb, h('div', { style: { fontSize: '7px', letterSpacing: '1px', marginTop: '3px', color: res ? '#f7f3ff' : '#5b6079' } }, k.toUpperCase()));
    });
    // Body art for the selected pose.
    const bodyIdx = this.bsSprById((r.body || {})[pose]);
    const bodyRow = h('div', { style: { display: 'flex', gap: '4px', alignItems: 'center', margin: '8px 0' } },
      h('div', { style: { flex: 1, minWidth: 0, fontSize: '8px', color: '#8f93af', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' } },
        'BODY \u00b7 ' + pose.toUpperCase() + ': ' + (this.bsOkSpr(bodyIdx) ? s.sprites[bodyIdx].name : 'none')),
      btn('\u2190 CURRENT', () => {
        const sp = s.sprites[s.spriteIndex]; if (!sp) return;
        if (sp.bakedFrom) { this.log('That sprite is baked output \u2014 pick the original body sprite.', '#ff9d5c'); return; }
        const fixed = this.bsFixIds(s.sprites); if (fixed !== s.sprites) this.setState({ sprites: fixed });
        const id = fixed[s.spriteIndex].id;
        this.bsRecipeEdit(a, rr => { rr.body = Object.assign({}, rr.body, { [pose]: id }); });
      }, null, 'Use the sprite you are editing as the body for ' + pose),
      bodyIdx != null ? btn('\u2715', () => this.bsRecipeEdit(a, rr => { rr.body = Object.assign({}, rr.body); delete rr.body[pose]; }), { color: '#ff6f91' }, 'Remove the body art for ' + pose) : null);
    // The stack, back to front.
    const stack = r.stack || [], selId = s.bsLayerSel;
    const move = (i, d) => this.bsRecipeEdit(a, rr => { const j = i + d; if (j < 0 || j >= rr.stack.length) return; const t = rr.stack[i]; rr.stack[i] = rr.stack[j]; rr.stack[j] = t; });
    const rows = stack.map((L, i) => {
      const sel = L.id === selId;
      const opts = Object.values(parts).filter(p => p.slot === L.slot);
      const partSel = L.body ? h('div', { style: { flex: 1, fontSize: '9px', color: '#f7f3ff', letterSpacing: '1px' } }, 'BODY')
        : h('select', { value: L.part || '', onClick: e => e.stopPropagation(), onChange: e => { const v = e.target.value; this.bsRecipeEdit(a, rr => { rr.stack[i].part = v || null; }); },
            style: { flex: 1, minWidth: 0, padding: '3px 4px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' } },
            [h('option', { key: '', value: '', style: { background: '#151a30' } }, '\u2014 none \u2014')].concat(opts.map(p => h('option', { key: p.key, value: p.key, style: { background: '#151a30' } }, p.name))));
      return h('div', { key: L.id, onClick: () => this.setState({ bsLayerSel: L.body ? null : L.id }),
        style: { display: 'flex', alignItems: 'center', gap: '4px', padding: '4px', marginBottom: '3px', borderRadius: '3px', cursor: L.body ? 'default' : 'pointer', border: '1px solid ' + (sel ? '#78a9ff' : '#1b1f36'), background: L.body ? '#151a30' : '#12152a' } },
        L.body ? h('span', { style: { width: '20px' } }) : btn(L.on === false ? '\u2013' : '\u25c9', e => { e.stopPropagation(); this.bsRecipeEdit(a, rr => { rr.stack[i].on = rr.stack[i].on === false; }); }, { width: '20px', padding: '3px 0', color: L.on === false ? '#5b6079' : '#59e391' }, 'Show / hide this layer'),
        L.body ? null : h('div', { style: { width: '58px', fontSize: '8px', color: '#78a9ff', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' } }, L.slot.toUpperCase()),
        partSel,
        btn('\u25b2', e => { e.stopPropagation(); move(i, 1); }, { padding: '3px 5px' }, 'Move toward the front'),
        btn('\u25bc', e => { e.stopPropagation(); move(i, -1); }, { padding: '3px 5px' }, 'Move toward the back'),
        L.body ? null : btn('\u2715', e => { e.stopPropagation(); this.bsRecipeEdit(a, rr => { rr.stack.splice(i, 1); }); }, { padding: '3px 5px', color: '#ff6f91' }, 'Remove layer'));
    });
    // Add a layer by slot.
    const slotNames = this.BS_SLOTS.filter(x => x !== 'Body').concat(Object.values(parts).map(p => p.slot)).filter((x, i, l) => x && l.indexOf(x) === i);
    const addSel = h('select', { value: '', onChange: e => {
        const slot = e.target.value; if (!slot) return;
        const first = Object.values(parts).find(p => p.slot === slot);
        const id = 'L' + Date.now().toString(36);
        this.bsRecipeEdit(a, rr => { rr.stack.push({ id, slot, part: first ? first.key : null, on: true, fit: {}, hides: [], frontInUp: false }); });
        this.setState({ bsLayerSel: id });
      }, style: { width: '100%', padding: '5px 4px', border: '1px dashed #59e391', borderRadius: '3px', background: 'rgba(89,227,145,0.06)', color: '#59e391', fontSize: '9px', fontFamily: 'inherit', cursor: 'pointer', margin: '3px 0 8px' } },
      [h('option', { key: '', value: '', style: { background: '#151a30' } }, '+ ADD LAYER\u2026')].concat(slotNames.map(x => h('option', { key: x, value: x, style: { background: '#151a30' } }, x.toUpperCase()))));
    // Options for the selected layer.
    let opts = null;
    const li = stack.findIndex(L => L.id === selId && !L.body);
    if (li >= 0) {
      const L = stack[li], fit = (L.fit || {})[pose] || [0, 0];
      const nudge = (dx, dy) => this.bsRecipeEdit(a, rr => { const f = rr.stack[li].fit = rr.stack[li].fit || {}; const c = f[pose] || [0, 0]; f[pose] = [c[0] + dx, c[1] + dy]; });
      const others = stack.filter(x => !x.body && x.slot !== L.slot).map(x => x.slot).filter((x, i, l) => l.indexOf(x) === i);
      opts = h('div', { style: { border: '1px solid #2b3150', borderRadius: '4px', padding: '7px', marginBottom: '8px' } },
        h('div', { style: { fontSize: '8px', color: '#78a9ff', letterSpacing: '1px', marginBottom: '6px' } }, L.slot.toUpperCase() + ' \u00b7 NUDGE IN ' + pose.toUpperCase() + ' (' + fit[0] + ', ' + fit[1] + ')'),
        h('div', { style: { display: 'flex', gap: '4px', marginBottom: '6px' } },
          btn('\u25c0', () => nudge(-1, 0)), btn('\u25b2', () => nudge(0, -1)), btn('\u25bc', () => nudge(0, 1)), btn('\u25b6', () => nudge(1, 0)),
          btn('RESET', () => this.bsRecipeEdit(a, rr => { const f = rr.stack[li].fit = rr.stack[li].fit || {}; delete f[pose]; }))),
        btn((L.frontInUp ? '\u2713 ' : '') + 'FRONT IN UP VIEW', () => this.bsRecipeEdit(a, rr => { rr.stack[li].frontInUp = !rr.stack[li].frontInUp; }),
          Object.assign({ width: '100%', marginBottom: '6px' }, L.frontInUp ? { borderColor: '#78a9ff', color: '#f7f3ff' } : {}), 'For a layer behind the body (a cape): draw it in front in the back (UP) view'),
        others.length ? h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '4px', alignItems: 'center' } },
          h('span', { style: small }, 'HIDES'),
          others.map(sl => { const onH = (L.hides || []).includes(sl);
            return h('span', { key: sl }, btn((onH ? '\u2713 ' : '') + sl.toUpperCase(), () => this.bsRecipeEdit(a, rr => { const hs = rr.stack[li].hides = rr.stack[li].hides || []; const k = hs.indexOf(sl); if (k >= 0) hs.splice(k, 1); else hs.push(sl); }),
              onH ? { borderColor: '#ff9d5c', color: '#ff9d5c', padding: '3px 6px' } : { padding: '3px 6px' }, 'While this layer shows, hide every ' + sl + ' layer (a closed helmet hides hair)')); })) : null);
    }
    return h('div', null,
      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(4,minmax(0,1fr))', gap: '5px' } }, cards),
      bodyRow,
      h('div', { style: { fontSize: '8px', color: '#8f93af', letterSpacing: '1px', margin: '4px 0 4px' } }, 'STACK \u00b7 FRONT LAYER ON TOP'),
      h('div', null, rows.slice().reverse()),
      addSel,
      opts,
      btn('BAKE TO ' + a.label.toUpperCase(), () => this.bsBake(a), Object.assign({ width: '100%', padding: '9px' }, { borderColor: '#59e391', color: '#59e391', background: 'rgba(89,227,145,0.1)' }), 'Build every pose from the stack and assign them to ' + a.label),
      h('div', { style: Object.assign({ marginTop: '8px' }, small) }, 'Parts: give a sprite a PART slot. Name the poses "<part>", "<part> up", "<part> side", "<part> profile". A 1-frame part bobs with the body. BAKE again after any change.'),
      btn('REMOVE BUILDER', () => { if (!window.confirm('Remove the builder for ' + a.label + '? Baked sprites stay.')) return; this.setState(st => { const all = Object.assign({}, st.bsRecipes || {}); delete all[a.key]; return { bsRecipes: all }; }); setTimeout(() => this.saveState(), 0); },
        { width: '100%', marginTop: '8px', color: '#5b6079' }, 'Forget the layer stack for this actor (baked sprites stay)'));
  }
"""

# Tabs above the cards, and the builder after them.
PANEL_TABS = r"""
  bsPanelTabs() {
    // POSES / BUILDER switch in the panel header.
    const mode = this.state.bsPanelMode === 'builder' ? 'builder' : 'poses', h = React.createElement;
    const tab = (id, label, title) => h('button', { key: id, onClick: () => this.setState({ bsPanelMode: id }), title,
      style: { flex: 1, padding: '5px', borderRadius: '3px', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit',
        border: '1px solid ' + (mode === id ? '#d85cff' : '#2b3150'), background: mode === id ? 'rgba(216,92,255,0.14)' : '#20243b', color: mode === id ? '#f7f3ff' : '#8f93af' } }, label);
    return h('div', { style: { display: 'flex', gap: '4px', marginBottom: '10px' } },
      tab('poses', 'POSES', 'Every pose of this actor'), tab('builder', 'BUILDER', 'Dress this actor in layers and bake the poses'));
  }
"""

# Five checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Sprite Builder (2.10.17): part names, stacking order, bob, nudge, clipping.
      {
        const P = (n, v) => { const a = new Array(256).fill(0); n.forEach(i => { a[i] = v; }); return a; };
        const pi = this.bsPartInfo({ name: 'Iron Helm side', slot: 'Headwear' });
        ok('builder: "<part> side" is the side art of that part', pi.pose === 'side' && pi.key === 'Headwear|iron helm', pi);
        const body = [P([16 * 4 + 4], 1)], top = [P([16 * 4 + 4], 2)];
        ok('builder: later layers draw over the body', this.bsCompose(body, [{ body: true }, { frames: top }])[0][68] === 2, null);
        ok('builder: the body draws over layers behind it', this.bsCompose(body, [{ frames: top }, { body: true }])[0][68] === 1, null);
        const walk = [P([16 * 4 + 4], 1), P([16 * 3 + 4], 1)];
        ok('builder: a 1-frame part bobs with the body', this.bsCompose(walk, [{ body: true }, { frames: [P([0], 3)], bob: true }])[1][0] === 0 && this.bsCompose(walk, [{ body: true }, { frames: [P([16], 3)], bob: true }])[1][0] === 3, null);
        ok('builder: nudged pixels off the edge are dropped', this.bsCompose(body, [{ frames: [P([15], 3)], dx: 1 }])[0].every(v => v === 0), null);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.17', color: '#d85cff', rows: [
          ['Sprite Builder', 'Sprite tool \u2192 POSES panel \u2192 BUILDER. Start from an actor\u2019s poses (they become the body), stack hair, helmets, capes and weapons back to front, then BAKE: every pose is drawn and assigned for you.'],
          ['Parts', 'Any sprite with a PART slot is a part. Name its poses \u201ciron helm\u201d, \u201ciron helm up\u201d, \u201ciron helm side\u201d, \u201ciron helm profile\u201d. A 1-frame part bobs with the walk on its own.'],
          ['Fit, hide, flip', 'NUDGE moves a layer per pose for one actor. HIDES lets a closed helmet hide the hair. FRONT IN UP VIEW brings a cape to the front in the back view.'],
          ['Swap & rebake', 'The stack is saved with the project. Pick a different helmet and press BAKE again \u2014 the baked sprites are updated in place.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 125 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- New methods, inserted before an existing one. ---
    patch("  openTitle() {", BUILDER_METHODS + PANEL_TABS + "  openTitle() {")

    # --- POSES panel: wider in builder mode, tabs under the header, cards only in POSES mode. ---
    patch('          <div style="flex:0 1 250px;min-width:210px;padding:12px;background:#0b0e1a;border:1px solid #2b3150;box-sizing:border-box;max-height:100%;overflow:auto">',
          '          <div style="{{ bsPanelStyle }}">')
    patch("              {{ bsPoseActorSelect }}\n            </div>\n",
          "              {{ bsPoseActorSelect }}\n            </div>\n            {{ bsPanelTabs }}\n"
          '            <sc-if value="{{ bsPosesMode }}" hint-placeholder-val="{{ true }}">\n')
    patch("Click a filled pose to edit it. Right-click clears.</div>\n",
          "Click a filled pose to edit it. Right-click clears.</div>\n            </sc-if>\n            {{ bsBuilder }}\n")
    patch("      bsPoseHint: this.bsPoseHint(),",
          "      bsPoseHint: this.bsPoseHint(),\n"
          "      bsPosesMode: this.state.bsPanelMode !== 'builder',\n"
          "      bsPanelTabs: this.state.activeTool === 'Sprite' ? this.bsPanelTabs() : null,\n"
          "      bsBuilder: this.bsBuilder(),\n"
          "      bsPanelStyle: 'flex:0 1 ' + (this.state.bsPanelMode === 'builder' ? '330px;min-width:290px' : '250px;min-width:210px') + ';padding:12px;background:#0b0e1a;border:1px solid #2b3150;box-sizing:border-box;max-height:100%;overflow:auto',")

    # --- Saving: recipes live at the top level; baked sprites remember where they came from. ---
    patch("'heroPoses','petPoses',", "'heroPoses','petPoses','bsRecipes',")
    patch("      petPoses: this.state.petPoses || null,", "      petPoses: this.state.petPoses || null,\n      bsRecipes: this.state.bsRecipes || null,")
    patch("            if (d.petPoses && typeof d.petPoses === 'object') next.petPoses = d.petPoses;",
          "            if (d.petPoses && typeof d.petPoses === 'object') next.petPoses = d.petPoses;\n"
          "            if (d.bsRecipes && typeof d.bsRecipes === 'object') next.bsRecipes = d.bsRecipes;")
    patch("id: sp.id, folder: sp.folder, tags: sp.tags, slot: sp.slot }))",
          "id: sp.id, folder: sp.folder, tags: sp.tags, slot: sp.slot, bakedFrom: sp.bakedFrom, bakedPose: sp.bakedPose }))")
    patch("if (sp.slot) out.slot = String(sp.slot); return out; });",
          "if (sp.slot) out.slot = String(sp.slot); if (sp.bakedFrom) { out.bakedFrom = String(sp.bakedFrom); out.bakedPose = String(sp.bakedPose || ''); } return out; });")

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.16'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.16'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 124 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 125 bundle")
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
