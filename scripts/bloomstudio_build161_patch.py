"""Patch the spiralside.com BloomStudio bundle from build 160 to build 161: a full TITLE SCREEN designer
in Tool 09 Run (the inspector next to the title screen), with the END CREDITS editor moved there too.

  Run tool inspector (while not playing):  SHOW / HIDE TITLE SCREEN,  PLAY CREDITS,  then folding
  sections, every change live on the title screen:
  * TITLE       text or a LOGO image (+ width); font, size, letter spacing; colour, optional second
                colour (gradient); glow colour + size; outline; animation (pulse / float / glow /
                flicker).
  * SUBTITLE    text, font, size, colour, spacing, blink.
  * BACKGROUND  base colour; NONE / COVER / IMAGE; DIM; scroll X / Y, STRETCH / TILE + SCALE.
  * OVERLAY     a second image layer over the background (clouds, fog, sparkles): its own scroll,
                opacity and blend.
  * MENU BOX    show the box or not; width; colour + opacity; border colour / width / roundness;
                glow; position CENTER / HIGH / LOW / LEFT / RIGHT.
  * MENU ITEMS  how many FILE slots (1-3); words for FILE / NEW GAME / CONTINUE / EMPTY; font; text,
                highlight, NEW GAME and CONTINUE colours; item background; save details on / off;
                SOUND and FULLSCREEN buttons, the hint lines and the MADE WITH badge on / off.
                Keyboard and gamepad skip any hidden button.
  * MUSIC       none, a bank tune or a song - plays while the title screen is up, stops when a
                file starts.
  * END CREDITS (moved from the Project home): text, speed, colours, font, roll after winning.
  The Project home keeps NOTES + TO-DO and VERSION HISTORY, with a button to the Run designer.
  * Self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build161_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.52", "2.10.53"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "160", "161"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The title screen (rendered in JS now) + its designer + title music + nav. Inserted before bsTitleVals.
CODE = r"""  // ---- Title screen designer (build 161) ----
  BS_TS_MORE = { nameColor2: '', glowSize: 18, spacing: 3, stroke: 0, strokeColor: '#000000', anim: 'none', logoW: 420,
    subSize: 9, subFont: '', subSpacing: 3, bgColor: '#05070d', bgScale: 1, ovImg: null, ovMove: null, ovOp: 0.8, ovBlend: 'normal',
    box: true, borderW: 2, radius: 0, glow: 44, width: 520, itemFont: '', itemColor: '#b6b0ca', selColor: '#d85cff', newColor: '#ff75bd',
    contColor: '#59e391', itemBg: '#151a30', lblFile: 'FILE', lblNew: 'NEW GAME', lblCont: 'CONTINUE', lblEmpty: '\u2014 EMPTY \u2014',
    files: 3, details: true, showSound: true, showFs: true, showHints: true, showBadge: true, music: null };
  bsTitleNav() {
    // Which title-menu rows the keyboard / gamepad visit (hidden buttons are skipped).
    const T = this.bsTitleD(), n = Math.max(1, Math.min(3, Number(T.files) || 3)), out = [];
    for (let i = 0; i < n; i++) out.push(i);
    if (T.showSound !== false) out.push(3);
    if (T.showFs !== false) out.push(4);
    out.push(5);
    return out;
  }
  bsTitleStep(d) {
    const nav = this.bsTitleNav();
    this.setState(st => { let k = nav.indexOf(st.titleIndex || 0); if (k < 0) k = 0; return { titleIndex: nav[(k + d + nav.length) % nav.length] }; });
  }
  bsPlayMusicRef(mode, ref) {
    // Play a bank tune or a song (same as a room's MUSIC ON ENTER). Returns true if something started.
    if (!(this.state.settings || {}).sound) return false;
    if (mode === 'tune') {
      const tu = (this.state.musBank || [])[ref]; if (!tu) return false;
      const ctx = this._musCtx(); if (!ctx) return false;
      if (this._musTimer) clearInterval(this._musTimer);
      this._songOn = false; this._songSeq = null; this._songMark(-1);
      this._musOverride = JSON.parse(JSON.stringify(tu));
      this._musOn = true; this._musI = 0; this._musNext = ctx.currentTime + 0.06;
      this._musTimer = setInterval(() => this._musTick(), 40);
      return true;
    }
    if (mode === 'song') {
      const sg = this.songBank8()[ref]; if (!sg || !(sg.song || []).some(v => v != null)) return false;
      this._songSeq = (sg.song || []).slice(); this.songPlay(); return true;
    }
    return false;
  }
  bsTitleMusicStart() {
    const M = this.bsTitleD().music;
    if (this._tsMusic) { this.musicStop(); this._tsMusic = false; }
    if (M && M.mode && this.state.title && !this.state.running) this._tsMusic = this.bsPlayMusicRef(M.mode, M.ref);
  }
  bsTitleMusicStop() { if (this._tsMusic) { this.musicStop(); this._tsMusic = false; } }
  bsTitleScreen() {
    // The whole title screen, built from titleDesign.
    const h = React.createElement, s = this.state, T = this.bsTitleD(), p = s.project || {};
    const m = this._bsTitleStage || { w: 1000, h: 640 }, sel = s.titleIndex || 0;
    const hex = (c, a) => { const x = /^#([0-9a-f]{6})$/i.exec(c || ''); if (!x) return c; const n = parseInt(x[1], 16); return 'rgba(' + (n >> 16 & 255) + ',' + (n >> 8 & 255) + ',' + (n & 255) + ',' + a + ')'; };
    const pix = "'Silkscreen',monospace", iFont = T.itemFont || pix;
    const url = T.bg === 'cover' ? p.cover : T.bg === 'image' ? T.bgImg : null;
    const W = Math.max(10, m.w), H = Math.max(10, m.h);
    const layers = [];
    if (url) layers.push(h('div', { key: 'bg', style: { position: 'absolute', inset: 0, pointerEvents: 'none' } },
      this.bsMoveLayer('tsbg', url, Object.assign({ mode: 'stretch', scale: T.bgScale }, T.bgMove || {}), W, H, 0),
      h('div', { style: { position: 'absolute', inset: 0, background: 'rgba(0,0,0,' + Math.max(0, Math.min(0.9, Number(T.dim) || 0)) + ')' } })));
    if (T.ovImg) layers.push(h('div', { key: 'ov', style: { position: 'absolute', inset: 0, pointerEvents: 'none', opacity: Math.max(0, Math.min(1, Number(T.ovOp == null ? 0.8 : T.ovOp))), mixBlendMode: T.ovBlend || 'normal' } },
      this.bsMoveLayer('tsov', T.ovImg, Object.assign({ mode: 'tile', scale: 1 }, T.ovMove || {}), W, H, 0)));
    const ANIM = { pulse: 'bsTsPulse 2.4s ease-in-out infinite', float: 'bsTsFloat 3s ease-in-out infinite', glow: 'bsTsGlow 2s ease-in-out infinite', flicker: 'bsTsFlicker 4s steps(1) infinite' };
    const nameTxt = (T.name || p.game_name || 'BLOOMQUEST').toUpperCase();
    const gs = Math.max(0, Math.min(60, Number(T.glowSize) || 0));
    const nameSt = { fontFamily: T.nameFont || pix, fontSize: Math.max(10, Math.min(96, Number(T.nameSize) || 26)) + 'px', letterSpacing: (Number(T.spacing) || 0) + 'px', textAlign: 'center', lineHeight: 1.15, animation: ANIM[T.anim] || 'none' };
    if (T.nameColor2) Object.assign(nameSt, { backgroundImage: 'linear-gradient(180deg,' + T.nameColor + ',' + T.nameColor2 + ')', WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', filter: gs ? 'drop-shadow(0 0 ' + Math.round(gs / 2) + 'px ' + T.nameGlow + ')' : 'none' });
    else Object.assign(nameSt, { color: T.nameColor, textShadow: gs ? '0 0 ' + gs + 'px ' + T.nameGlow : 'none' });
    if (Number(T.stroke) > 0) nameSt.WebkitTextStroke = Number(T.stroke) + 'px ' + T.strokeColor;
    const name = T.logo ? h('img', { key: 'logo', src: T.logo, alt: nameTxt, style: { maxWidth: Math.max(80, Math.min(900, Number(T.logoW) || 420)) + 'px', width: '100%', imageRendering: 'pixelated', display: 'block', animation: ANIM[T.anim] || 'none', filter: gs ? 'drop-shadow(0 0 ' + Math.round(gs / 2) + 'px ' + T.nameGlow + ')' : 'none' } })
      : h('div', { key: 'name', style: nameSt }, nameTxt);
    const sub = h('div', { key: 'sub', style: { fontFamily: T.subFont || 'inherit', fontSize: Math.max(6, Math.min(40, Number(T.subSize) || 9)) + 'px', color: T.subColor, letterSpacing: (Number(T.subSpacing) || 0) + 'px', textAlign: 'center', animation: T.subBlink ? 'bmblink 1.6s infinite' : 'none' } }, (T.sub || p.subtitle || 'select a file').toUpperCase());
    const files = Math.max(1, Math.min(3, Number(T.files) || 3)), rows = [];
    for (let n = 1; n <= files; n++) {
      const d = this.readSlot(n), on = sel === n - 1;
      const roomName = d ? (((s.rooms || [])[d.room] || {}).name || 'room') : '';
      rows.push(h('div', { key: 'f' + n, onClick: () => this.beginSlot(n), onContextMenu: ev => { ev.preventDefault(); ev.stopPropagation(); this.eraseSlot(n); }, onMouseEnter: () => this.setState({ titleIndex: n - 1 }),
        style: { display: 'flex', alignItems: 'center', gap: '10px', width: '100%', boxSizing: 'border-box', padding: '11px 13px', borderRadius: Math.min(20, Number(T.radius) || 0) / 2 + 4 + 'px', cursor: 'pointer', border: '2px solid ' + (on ? T.selColor : hex(T.itemColor, 0.25)), background: on ? hex(T.selColor, 0.12) : T.itemBg, color: on ? '#ffffff' : T.itemColor } },
        h('span', { style: { fontFamily: iFont, fontSize: '11px', letterSpacing: '1px', whiteSpace: 'pre' } }, (on ? '\u25b6 ' : '\u00a0\u00a0 ') + (T.lblFile || 'FILE') + ' ' + n),
        h('span', { style: { fontSize: '9px', opacity: 0.7, flex: 1, textAlign: 'center', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' } }, d ? (T.details !== false ? ((d.game ? d.game + ' \u00b7 ' : '') + '\u2665\u00d7' + (d.maxHp || 3) + ' \u00b7 \u25c9 ' + (d.score || 0) + ' \u00b7 \u26b7 ' + (d.keyCount || 0) + ' \u00b7 ' + roomName) : '') : (T.lblEmpty || '')),
        h('span', { style: { fontFamily: iFont, fontSize: '8px', letterSpacing: '1px', color: d ? T.contColor : T.newColor } }, d ? (T.lblCont || 'CONTINUE') : (T.lblNew || 'NEW GAME')),
        d ? h('span', { title: 'Erase this file', onClick: ev => { ev.stopPropagation(); this.eraseSlot(n); }, style: { fontSize: '10px', color: '#ff6f91', cursor: 'pointer', padding: '0 4px' } }, '\u2715') : null));
    }
    const opt = (idx, label, on, fn) => h('button', { key: 'o' + idx, onClick: fn, onMouseEnter: () => this.setState({ titleIndex: idx }),
      style: { flex: 1, padding: '9px 6px', borderRadius: '4px', fontFamily: iFont, fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', border: '2px solid ' + (sel === idx ? T.selColor : hex(T.itemColor, 0.25)), background: sel === idx ? hex(T.selColor, 0.12) : hex(T.itemBg, 0.7), color: on ? T.contColor : T.itemColor } }, label);
    const opts = [];
    if (T.showSound !== false) opts.push(opt(3, 'SOUND \u00b7 ' + ((s.settings || {}).sound ? 'ON' : 'OFF'), !!(s.settings || {}).sound, () => { const willOn = !(s.settings || {}).sound; this.toggleSetting('sound'); if (willOn) { this.resumeAudio(); setTimeout(() => this.bsTitleMusicStart(), 60); } else this.bsTitleMusicStop(); }));
    if (T.showFs !== false) opts.push(opt(4, 'AUTO FULLSCREEN \u00b7 ' + ((s.settings || {}).autoFullscreen ? 'ON' : 'OFF'), !!(s.settings || {}).autoFullscreen, () => this.toggleSetting('autoFullscreen')));
    const back = h('button', { key: 'back', onClick: () => this.closeTitle(), title: 'Editor only \u2014 players won\u2019t get this button', onMouseEnter: () => this.setState({ titleIndex: 5 }),
      style: { width: '100%', padding: '8px', borderRadius: '4px', fontFamily: iFont, fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', border: '2px solid ' + (sel === 5 ? T.selColor : hex(T.itemColor, 0.2)), background: 'transparent', color: T.itemColor } }, '\u21a9 BACK TO EDITOR');
    const box = T.box !== false;
    const panel = h('div', { key: 'panel', style: { position: 'relative', zIndex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '16px', padding: box ? '34px 44px' : '10px', boxSizing: 'border-box',
        width: Math.max(280, Math.min(900, Number(T.width) || 520)) + 'px', maxWidth: '94%',
        background: box ? hex(T.panel, Math.max(0, Math.min(1, T.panelOp == null ? 1 : Number(T.panelOp)))) : 'transparent',
        border: box ? (Number(T.borderW) || 0) + 'px solid ' + T.border : 'none', borderRadius: (Number(T.radius) || 0) + 'px',
        boxShadow: box && Number(T.glow) ? '0 0 ' + Number(T.glow) + 'px ' + hex(T.border, 0.35) : 'none' } },
      name, sub,
      h('div', { key: 'rows', style: { display: 'flex', flexDirection: 'column', gap: '8px', width: '100%' } }, rows),
      opts.length ? h('div', { key: 'opts', style: { display: 'flex', gap: '8px', width: '100%' } }, opts) : null,
      back,
      T.showHints !== false ? h('div', { key: 'hint', style: { fontSize: '8px', color: hex(T.itemColor, 0.6), letterSpacing: '1px', textAlign: 'center', lineHeight: 1.6 } }, '\u2191 \u2193 SELECT \u00b7 ENTER START \u00b7 X / RIGHT-CLICK ERASES A FILE', h('br'), '\u271a SAVE STATIONS WRITE TO THE FILE YOU PICK') : null,
      T.showBadge !== false ? h('div', { key: 'badge', style: { display: 'flex', alignItems: 'center', gap: '6px', fontSize: '7px', letterSpacing: '2px', color: hex(T.itemColor, 0.5) } }, h('span', { style: { width: '8px', height: '8px', borderRadius: '2px', background: 'linear-gradient(135deg,#ff75bd,#78a9ff)' } }), 'MADE WITH BLOOMSTUDIO') : null);
    const POS = { center: ['center', 'center'], low: ['center', 'flex-end'], high: ['center', 'flex-start'], left: ['flex-start', 'center'], right: ['flex-end', 'center'] }[T.pos] || ['center', 'center'];
    return h('div', { ref: this.bsMenuMeasure('_bsTitleStage'), 'data-nosec': '1', 'data-title-screen': '1',
      style: { position: 'relative', width: 'calc(100% + 52px)', height: 'calc(100% + 52px)', margin: '-26px', display: 'flex', flexDirection: 'column', alignItems: POS[0], justifyContent: POS[1], padding: '6%', overflow: 'hidden', boxSizing: 'border-box', background: T.bgColor || '#05070d', fontFamily: "'JetBrains Mono',monospace" } },
      h('style', { key: 'kf' }, '@keyframes bsTsPulse{0%,100%{transform:scale(1)}50%{transform:scale(1.05)}}@keyframes bsTsFloat{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}@keyframes bsTsGlow{0%,100%{filter:brightness(1)}50%{filter:brightness(1.45)}}@keyframes bsTsFlicker{0%,100%{opacity:1}92%{opacity:1}93%{opacity:0.35}95%{opacity:1}97%{opacity:0.5}}'),
      layers, panel);
  }
  bsTitleEditor() {
    // Run tool inspector: the title screen designer + END CREDITS.
    const h = React.createElement, s = this.state, p = s.project || {}, T = this.bsTitleD(), C = this.bsCredD(), set = q => this.bsTitleSet(q);
    const open = s.bsTsOpen || { title: true };
    const stop = e => e.stopPropagation();
    const inSt = { width: '100%', boxSizing: 'border-box', padding: '5px 7px', border: '1px solid #2b3150', borderRadius: '3px', background: '#0d1020', color: '#f7f3ff', fontSize: '11px', fontFamily: 'inherit' };
    const lab = t => h('div', { style: { fontSize: '8px', letterSpacing: '1px', color: '#7a7f9c', margin: '7px 0 3px' } }, t);
    const btn = (label, fn, col, extra) => h('button', { key: label, onClick: fn, style: Object.assign({ padding: '5px 8px', border: '1px solid ' + (col || '#2b3150'), borderRadius: '3px', background: '#20243b', color: col || '#b6b0ca', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' }, extra || {}) }, label);
    const chip = (label, on, fn) => h('button', { key: label, onClick: fn, style: { padding: '4px 7px', border: '1px solid ' + (on ? '#d85cff' : '#2b3150'), borderRadius: '3px', background: on ? 'rgba(216,92,255,0.16)' : '#181c30', color: on ? '#f7f3ff' : '#8f93af', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    const chips = (list) => h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '4px' } }, list);
    const txt = (key, ph) => h('input', { key: key, value: T[key] || '', placeholder: ph || '', onKeyDown: stop, onChange: e => set({ [key]: e.target.value }), style: inSt });
    const colour = (key, label) => h('label', { key: key, style: { display: 'flex', alignItems: 'center', gap: '5px', fontSize: '10px', color: '#b6b0ca', cursor: 'pointer' } },
      h('span', { style: { position: 'relative', width: '20px', height: '15px', borderRadius: '3px', border: '1px solid #2b3150', background: T[key] || 'transparent', overflow: 'hidden' } },
        h('input', { type: 'color', value: /^#[0-9a-f]{6}$/i.test(T[key] || '') ? T[key] : '#ffffff', onChange: e => set({ [key]: e.target.value }), style: { position: 'absolute', inset: 0, opacity: 0, width: '100%', height: '100%', cursor: 'pointer' } })), label);
    const colours = list => h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '9px', margin: '4px 0' } }, list);
    const slider = (key, label, min, max, step, fmt, val, fn) => { const v = val != null ? val : (Number(T[key]) || 0); return h('div', { key: key, style: { display: 'flex', alignItems: 'center', gap: '6px', margin: '3px 0' } },
      h('span', { style: { flex: '0 0 58px', fontSize: '8px', letterSpacing: '1px', color: '#7a7f9c' } }, label),
      h('input', { type: 'range', min: min, max: max, step: step, value: v, onChange: e => (fn || (x => set({ [key]: x })))(Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#d85cff' } }),
      h('span', { style: { flex: '0 0 42px', fontSize: '9px', color: '#e7e2f5', textAlign: 'right' } }, fmt ? fmt(v) : v)); };
    const fontSel = (key) => h('select', { key: key, value: T[key] || '', onKeyDown: stop, onChange: e => set({ [key]: e.target.value }), style: inSt },
      [h('option', { key: 'd', value: '' }, 'Pixel (default)')].concat(this.HUD_FONTS.map(f => h('option', { key: f.value, value: f.value }, f.label))));
    const spd = v => v === 0 ? 'still' : (v > 0 ? '+' : '') + v + '/s';
    const moveRows = (key) => { const mv = T[key] || {}, ms = q => set({ [key]: Object.assign({}, mv, q) }); return [
      slider(key + 'x', 'X SPEED', -200, 200, 2, spd, Number(mv.x) || 0, x => ms({ x: x })), slider(key + 'y', 'Y SPEED', -200, 200, 2, spd, Number(mv.y) || 0, x => ms({ y: x })),
      chips([chip('STRETCH', mv.mode !== 'tile' && !(key === 'ovMove' && mv.mode == null), () => ms({ mode: 'stretch' })), chip('TILE', mv.mode === 'tile' || (key === 'ovMove' && mv.mode == null), () => ms({ mode: 'tile' }))]),
      slider(key + 's', 'SCALE', 0.25, 8, 0.25, x => x + '\u00d7', Number(mv.scale) || 1, x => ms({ scale: x }))]; };
    const pick = (key, max, png) => {
      const inp = document.createElement('input'); inp.type = 'file'; inp.accept = 'image/*';
      inp.onchange = () => { const f = inp.files && inp.files[0]; if (!f) return; const rd = new FileReader();
        rd.onload = () => { const img = new Image(); img.onload = () => {
          const sc = Math.min(1, max / Math.max(img.width, img.height)), cv = document.createElement('canvas');
          cv.width = Math.max(1, Math.round(img.width * sc)); cv.height = Math.max(1, Math.round(img.height * sc));
          const g = cv.getContext('2d'); g.imageSmoothingEnabled = sc < 1; g.drawImage(img, 0, 0, cv.width, cv.height);
          let url = png ? cv.toDataURL('image/png') : cv.toDataURL('image/jpeg', 0.86);
          if (png && url.length > 700000) { const w = cv.toDataURL('image/webp', 0.85); if (w.indexOf('data:image/webp') === 0 && w.length < url.length) url = w; }
          set(key === 'bgImg' ? { bg: 'image', bgImg: url } : { [key]: url });
          this.bsSizeNote('Title image set (' + cv.width + '\u00d7' + cv.height + ', ' + Math.round(url.length / 1024) + ' KB)');
        }; img.onerror = () => this.log('Could not read that image file.', '#ff6f91'); img.src = rd.result; };
        rd.readAsDataURL(f); };
      inp.click();
    };
    const section = (id, title, col, kids) => h('div', { key: id, style: { marginBottom: '6px', border: '1px solid #23283f', borderRadius: '4px', background: '#141829' } },
      h('button', { onClick: () => this.setState({ bsTsOpen: Object.assign({}, open, { [id]: !open[id] }) }), style: { width: '100%', display: 'flex', justifyContent: 'space-between', padding: '7px 9px', border: 0, background: 'transparent', color: col, fontSize: '10px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } },
        h('span', null, title), h('span', { style: { color: '#5b6079' } }, open[id] ? '\u25be' : '\u25b8')),
      open[id] ? h('div', { style: { padding: '0 9px 9px' } }, kids) : null);
    const songs = [['', 'No music']].concat((s.musBank || []).map((tu, i) => tu ? ['tune:' + i, '\u2669 Tune ' + (i + 1)] : null).filter(Boolean))
      .concat(this.songBank8().map((sg, i) => sg ? ['song:' + i, '\u266a ' + (sg.name || 'Song ' + (i + 1))] : null).filter(Boolean));
    const musVal = T.music && T.music.mode ? T.music.mode + ':' + T.music.ref : '';
    return h('div', { 'data-title-editor': '1' },
      h('div', { style: { fontSize: '11px', letterSpacing: '1px', color: '#ff75bd', marginBottom: '6px' } }, 'TITLE SCREEN DESIGNER'),
      h('div', { style: { display: 'flex', gap: '5px', marginBottom: '8px', flexWrap: 'wrap' } },
        s.title ? btn('\u25a0 HIDE TITLE', () => this.closeTitle(), '#8f93af') : btn('\u25b6 SHOW TITLE SCREEN', () => this.openTitle(), '#59e391'),
        btn('\u25b6 PLAY CREDITS', () => this.bsCreditsShow(true), '#f8d66d'),
        btn('RESET', () => { if (window.confirm('Title screen back to the built-in look?')) this.setState({ titleDesign: null }); setTimeout(() => this.saveState(), 0); }, '#ff6f91')),
      section('title', 'TITLE', '#ff75bd', [
        lab('TEXT (blank = game name)'), txt('name', p.game_name),
        h('div', { key: 'lg', style: { display: 'flex', gap: '4px', marginTop: '5px' } }, btn(T.logo ? 'CHANGE LOGO' : '\u2b06 LOGO IMAGE', () => pick('logo', 900, true), '#78a9ff'), T.logo ? btn('\u2715', () => set({ logo: null }), '#ff6f91') : null),
        T.logo ? slider('logoW', 'LOGO W', 80, 900, 10, v => v + 'px') : null,
        lab('FONT'), fontSel('nameFont'),
        slider('nameSize', 'SIZE', 10, 96, 1, v => v + 'px'), slider('spacing', 'SPACING', 0, 20, 1, v => v + 'px'),
        colours([colour('nameColor', 'Colour'), colour('nameColor2', T.nameColor2 ? 'Gradient' : '+ Gradient'), T.nameColor2 ? btn('\u2715', () => set({ nameColor2: '' }), '#ff6f91', { padding: '2px 6px' }) : null, colour('nameGlow', 'Glow')]),
        slider('glowSize', 'GLOW', 0, 60, 1, v => v + 'px'), slider('stroke', 'OUTLINE', 0, 4, 0.5, v => v + 'px'),
        Number(T.stroke) > 0 ? colours([colour('strokeColor', 'Outline colour')]) : null,
        lab('ANIMATION'), chips(['none', 'pulse', 'float', 'glow', 'flicker'].map(a => chip(a.toUpperCase(), (T.anim || 'none') === a, () => set({ anim: a }))))]),
      section('sub', 'SUBTITLE', '#9a6bd0', [
        lab('TEXT (blank = project subtitle)'), txt('sub', p.subtitle || 'select a file'), lab('FONT'), fontSel('subFont'),
        slider('subSize', 'SIZE', 6, 40, 1, v => v + 'px'), slider('subSpacing', 'SPACING', 0, 12, 1, v => v + 'px'),
        colours([colour('subColor', 'Colour')]), chips([chip('BLINK', !!T.subBlink, () => set({ subBlink: !T.subBlink }))])]),
      section('bg', 'BACKGROUND', '#59e391', [
        colours([colour('bgColor', 'Base colour')]),
        chips([chip('NONE', T.bg === 'none', () => set({ bg: 'none' })), chip('COVER', T.bg === 'cover', () => p.cover ? set({ bg: 'cover' }) : this.log('Set a COVER image on the Project home first.', '#ff9d5c')),
          chip(T.bgImg ? 'IMAGE' : 'IMAGE\u2026', T.bg === 'image', () => T.bgImg && T.bg !== 'image' ? set({ bg: 'image' }) : pick('bgImg', 1280, false)), T.bgImg ? btn('\u2b06 NEW', () => pick('bgImg', 1280, false), '#78a9ff', { padding: '3px 6px' }) : null]),
        T.bg !== 'none' ? [slider('dim', 'DIM', 0, 0.9, 0.05, v => Math.round(v * 100) + '%'), ...moveRows('bgMove')] : null]),
      section('ov', 'OVERLAY LAYER', '#78a9ff', [
        h('div', { key: 'n', style: { fontSize: '9px', color: '#7a7f9c', lineHeight: 1.5 } }, 'A second image over the background \u2014 clouds, fog, sparkles. PNG keeps transparency.'),
        h('div', { key: 'b', style: { display: 'flex', gap: '4px', margin: '5px 0' } }, btn(T.ovImg ? 'CHANGE IMAGE' : '\u2b06 OVERLAY IMAGE', () => pick('ovImg', 1024, true), '#78a9ff'), T.ovImg ? btn('\u2715', () => set({ ovImg: null }), '#ff6f91') : null),
        T.ovImg ? [...moveRows('ovMove'), slider('ovOp', 'OPACITY', 0, 1, 0.05, v => Math.round(v * 100) + '%', T.ovOp == null ? 0.8 : Number(T.ovOp)),
          chips(this.BS_FX_BLENDS.map(b => chip(b[1], (T.ovBlend || 'normal') === b[0], () => set({ ovBlend: b[0] }))))] : null]),
      section('box', 'MENU BOX', '#d85cff', [
        chips([chip(T.box !== false ? 'BOX ON' : 'NO BOX', T.box !== false, () => set({ box: T.box === false }))]),
        lab('POSITION'), chips(['center', 'high', 'low', 'left', 'right'].map(x => chip(x.toUpperCase(), (T.pos || 'center') === x, () => set({ pos: x })))),
        slider('width', 'WIDTH', 280, 900, 10, v => v + 'px'),
        T.box !== false ? [colours([colour('panel', 'Panel'), colour('border', 'Border')]), slider('panelOp', 'OPACITY', 0, 1, 0.05, v => Math.round(v * 100) + '%', T.panelOp == null ? 1 : Number(T.panelOp)),
          slider('borderW', 'BORDER', 0, 8, 1, v => v + 'px'), slider('radius', 'ROUND', 0, 40, 1, v => v + 'px'), slider('glow', 'GLOW', 0, 100, 2, v => v + 'px')] : null]),
      section('items', 'MENU ITEMS', '#f8d66d', [
        lab('FILE SLOTS'), chips([1, 2, 3].map(n => chip(String(n), (Number(T.files) || 3) === n, () => set({ files: n })))),
        lab('WORDS'), h('div', { key: 'w', style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '4px' } }, txt('lblFile', 'FILE'), txt('lblNew', 'NEW GAME'), txt('lblCont', 'CONTINUE'), txt('lblEmpty', '\u2014 EMPTY \u2014')),
        lab('FONT'), fontSel('itemFont'),
        colours([colour('itemColor', 'Text'), colour('selColor', 'Highlight'), colour('newColor', 'New game'), colour('contColor', 'Continue'), colour('itemBg', 'Item back')]),
        lab('SHOW'), chips([chip('SAVE DETAILS', T.details !== false, () => set({ details: T.details === false })), chip('SOUND', T.showSound !== false, () => set({ showSound: T.showSound === false })),
          chip('FULLSCREEN', T.showFs !== false, () => set({ showFs: T.showFs === false })), chip('HINTS', T.showHints !== false, () => set({ showHints: T.showHints === false })), chip('BADGE', T.showBadge !== false, () => set({ showBadge: T.showBadge === false }))])]),
      section('music', 'MUSIC', '#ffd27a', [
        h('select', { key: 'm', value: musVal, onKeyDown: stop, onChange: e => { const v = e.target.value; set({ music: v ? { mode: v.split(':')[0], ref: Number(v.split(':')[1]) } : null }); setTimeout(() => this.bsTitleMusicStart(), 60); }, style: inSt }, songs.map(o => h('option', { key: o[0], value: o[0] }, o[1]))),
        h('div', { key: 'n', style: { fontSize: '9px', color: '#7a7f9c', marginTop: '4px', lineHeight: 1.5 } }, 'Plays while the title screen is up (sound ON); stops when a file starts. Make tunes and songs in Tool 08 Music.')]),
      section('cred', 'END CREDITS', '#f8d66d', [
        chips([chip(C.on !== false ? 'ROLL AFTER WINNING' : 'OFF', C.on !== false, () => this.bsCredSet({ on: C.on === false })), chip('RESET TEXT', false, () => { if (window.confirm('Credits text back to the one made from your project info?')) this.bsCredSet({ text: null }); })]),
        h('div', { key: 'h', style: { fontSize: '9px', color: '#7a7f9c', margin: '5px 0' } }, '# HEADING \u00b7 Role | Name \u00b7 plain \u00b7 blank = space'),
        h('textarea', { key: 't', value: this.bsCredText(), rows: 9, onKeyDown: stop, onChange: e => this.bsCredSet({ text: e.target.value }), style: Object.assign({}, inSt, { resize: 'vertical', lineHeight: 1.45 }) }),
        slider('cspeed', 'ROLL', 8, 180, 1, v => v + 's', Number(C.speed) || 30, x => this.bsCredSet({ speed: x })),
        h('div', { key: 'c', style: { display: 'flex', flexWrap: 'wrap', gap: '9px', margin: '4px 0' } }, [['bg', 'Back'], ['color', 'Text'], ['head', 'Headings']].map(([k, l]) => h('label', { key: k, style: { display: 'flex', alignItems: 'center', gap: '5px', fontSize: '10px', color: '#b6b0ca', cursor: 'pointer' } },
          h('span', { style: { position: 'relative', width: '20px', height: '15px', borderRadius: '3px', border: '1px solid #2b3150', background: C[k], overflow: 'hidden' } }, h('input', { type: 'color', value: C[k], onChange: e => this.bsCredSet({ [k]: e.target.value }), style: { position: 'absolute', inset: 0, opacity: 0, width: '100%', height: '100%', cursor: 'pointer' } })), l))),
        lab('FONT'), h('select', { key: 'f', value: C.font || '', onKeyDown: stop, onChange: e => this.bsCredSet({ font: e.target.value }), style: inSt }, [h('option', { key: 'd', value: '' }, 'Pixel (default)')].concat(this.HUD_FONTS.map(f => h('option', { key: f.value, value: f.value }, f.label)))),
        h('div', { key: 'n', style: { fontSize: '9px', color: '#7a7f9c', marginTop: '5px', lineHeight: 1.5 } }, 'Rolls after the ending pages when the game is won. Logic \u203a STORY \u203a Roll the credits plays them any time.')]));
  }
  bsTitleVals() {"""

# Self-test checks (window.bloomHudTest()).
SELF_TEST = r"""      // Build 161: title designer - hidden buttons leave the nav, the screen renders, labels + slots apply.
      {
        const keepT = this.state.titleDesign, keepI = this.state.titleIndex;
        this.state.titleDesign = { files: 2, showSound: false, lblNew: 'BEGIN', box: false, pos: 'left', anim: 'float', nameColor2: '#00ff00' };
        const nav = this.bsTitleNav();
        let el = null; try { el = this.bsTitleScreen(); } catch (e) { el = null; }
        const html = JSON.stringify(el && el.props ? el.props.style : {});
        this.state.titleIndex = 0; this.bsTitleStep(-1);
        let ed = null; try { ed = this.bsTitleEditor(); } catch (e) { ed = null; }
        ok('title designer: 2 slots + no SOUND leaves nav [0,1,4,5], screen renders left-aligned, editor renders',
          JSON.stringify(nav) === '[0,1,4,5]' && !!el && /flex-start/.test(html) && !!ed, [nav, html.slice(0, 120)]);
        this.state.titleDesign = keepT; this.state.titleIndex = keepI;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.53', color: '#ff75bd', rows: [
          ['Title screen designer', 'Tool 09 Run \u203a inspector: TITLE (text or logo, font, size, spacing, colour + gradient, glow, outline, animation), SUBTITLE, BACKGROUND (colour, cover or image, dim, scroll), OVERLAY LAYER (clouds / fog that move), MENU BOX (on / off, size, colours, border, round, glow, position), MENU ITEMS (1\u20133 file slots, your own words, fonts, colours, which buttons show), MUSIC. Live on the title screen.'],
          ['Credits moved', 'END CREDITS editing now lives in the same Run inspector, with \u25b6 PLAY CREDITS. The Project home keeps notes, to-do and version history.']
        ] },
"""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    ("  bsTitleVals() {", CODE),
    # Defaults: the build 160 ones + the new ones.
    ("  bsTitleD() { return Object.assign({}, this.BS_TITLE_DEF, this.state.titleDesign || {}); }",
     "  bsTitleD() { return Object.assign({}, this.BS_TITLE_DEF, this.BS_TS_MORE, this.state.titleDesign || {}); }"),
    # The title screen is one JS element now; props for it + the Run inspector designer.
    ("      ...(t === 'Run' && !s.running && !!s.title ? this.bsTitleVals() : { titleSubtitle: '' }),",
     "      titleScreenEl: (t === 'Run' && !s.running && !!s.title) ? this.bsMenuSafe('title', () => this.bsTitleScreen()) : null,\n"
     "      runInspEl: (t === 'Run' && !s.running) ? this.bsMenuSafe('title editor', () => this.bsTitleEditor()) : null,"),
    ("      <div ref=\"{{ inspBodyRef }}\" style=\"flex:1;overflow:auto;padding:14px 15px;position:relative\">\n        <div data-secbar=\"1\" style=\"position:absolute;left:0;top:0;width:100%;height:0;z-index:14;pointer-events:none\"></div>\n",
     "      <div ref=\"{{ inspBodyRef }}\" style=\"flex:1;overflow:auto;padding:14px 15px;position:relative\">\n        <div data-secbar=\"1\" style=\"position:absolute;left:0;top:0;width:100%;height:0;z-index:14;pointer-events:none\"></div>\n        {{ runInspEl }}\n"),
    # Keyboard + gamepad step through the visible rows only.
    ("          if (key === 'arrowdown' || key === 's') { e.preventDefault(); this.setState(st => ({ titleIndex: ((st.titleIndex || 0) + 1) % N })); return; }\n"
     "          if (key === 'arrowup' || key === 'w') { e.preventDefault(); this.setState(st => ({ titleIndex: ((st.titleIndex || 0) - 1 + N) % N })); return; }",
     "          if (key === 'arrowdown' || key === 's') { e.preventDefault(); this.bsTitleStep(1); return; }\n"
     "          if (key === 'arrowup' || key === 'w') { e.preventDefault(); this.bsTitleStep(-1); return; }"),
    ("    if (up && !P.nav) { P.nav = true; this.setState(st => ({ titleIndex: ((st.titleIndex || 0) - 1 + N) % N })); }\n"
     "    else if (dn && !P.nav) { P.nav = true; this.setState(st => ({ titleIndex: ((st.titleIndex || 0) + 1) % N })); }",
     "    if (up && !P.nav) { P.nav = true; this.bsTitleStep(-1); }\n    else if (dn && !P.nav) { P.nav = true; this.bsTitleStep(1); }"),
    # Title music: start with the title screen, stop when it closes or a file starts.
    ("    this.setState({ title: true, titleIndex: Math.max(0, (this.state.saveSlot || 1) - 1), activeTool: 'Run' });",
     "    this.setState({ title: true, titleIndex: Math.min(Math.max(0, (this.state.saveSlot || 1) - 1), Math.max(0, (Number(this.bsTitleD().files) || 3) - 1)), activeTool: 'Run' }, () => this.bsTitleMusicStart());"),
    ("    if (this._titlePoll) { clearInterval(this._titlePoll); this._titlePoll = null; }\n    this.setState({ title: false });",
     "    if (this._titlePoll) { clearInterval(this._titlePoll); this._titlePoll = null; }\n    this.bsTitleMusicStop();\n    this.setState({ title: false });"),
    ("  beginSlot(n) {\n    if (this._titlePoll) { clearInterval(this._titlePoll); this._titlePoll = null; }",
     "  beginSlot(n) {\n    if (this._titlePoll) { clearInterval(this._titlePoll); this._titlePoll = null; }\n    this.bsTitleMusicStop();"),
    # Project home: notes + history stay; title / credits now point to the Run designer.
    ("    return [title, credits, notes, history];",
     "    const moved = card('TITLE SCREEN & CREDITS', '#ff75bd', [h('div', { key: 't', style: { fontSize: '12px', color: '#c7cbe0', lineHeight: 1.5, marginBottom: '8px' } }, 'Designed in Tool 09 Run \u2014 the designer sits in the inspector next to the live title screen.'),\n"
     "      btn('\u25b6 OPEN THE TITLE SCREEN DESIGNER', () => this.openTitle(), '#59e391'), ' ', btn('\u25b6 PLAY CREDITS', () => this.bsCreditsShow(true), '#f8d66d')]);\n"
     "    return [notes, history, moved];"),
]

# Replace the old title-screen markup block with the JS element.
def swap_title_markup(app):
    start = app.index('        <sc-if value="{{ showTitle }}" hint-placeholder-val="{{ false }}">')
    end = app.index('        <sc-if value="{{ showRun }}" hint-placeholder-val="{{ true }}">', start)
    return app[:start] + '        <sc-if value="{{ showTitle }}" hint-placeholder-val="{{ false }}">\n          {{ titleScreenEl }}\n        </sc-if>\n' + app[end:]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 161 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)
    app = swap_title_markup(app)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.52'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.52'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 160 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 161 bundle")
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
