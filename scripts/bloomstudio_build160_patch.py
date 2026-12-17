"""Patch the spiralside.com BloomStudio bundle from build 159 to build 160: an editable TITLE SCREEN,
rolling END CREDITS, and NOTES / TO-DO + VERSION HISTORY on the Project home.

  * TITLE SCREEN (Project home card, PREVIEW opens it):
      title text or a LOGO image, its colour / size / font / glow; subtitle text, colour, blink;
      background NONE / the COVER / an IMAGE, darkened with DIM, and it can scroll (X / Y speed,
      STRETCH / TILE) like room backgrounds; the menu panel's colour, opacity and border;
      position CENTER or LOW. Saved with the project (titleDesign).
  * END CREDITS (Project home card, PREVIEW rolls them over the studio):
      write them as lines -  "# HEADING",  "Role | Name",  plain text, blank = space;
      roll speed, background / text / heading colours, font, ON / OFF. They roll after the
      ending pages when the game is won (or straight away if there are none); any key or click
      skips. Logic THEN > STORY > "Roll the credits" plays them any time. Saved (credits).
  * NOTES + TO-DO (Project home): a notes pad and a checklist that save with the project.
  * VERSION HISTORY (Project home): log what changed for the current version; newest first;
    COPY ALL for an itch.io devlog.
  * Self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build160_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.51", "2.10.52"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "159", "160"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Title screen + credits + notes/changelog code (inserted before bsProjectHome).
CODE = r"""  // ---- Title screen, credits, notes, version history (build 160) ----
  BS_TITLE_DEF = { name: '', nameColor: '#ff75bd', nameSize: 26, nameFont: '', nameGlow: '#ff75bd', logo: null, sub: '', subColor: '#9a6bd0', subBlink: true,
    bg: 'none', bgImg: null, bgMove: null, dim: 0.35, panel: '#0b0e1a', panelOp: 1, border: '#5b2a7d', pos: 'center' };
  BS_CRED_DEF = { on: true, text: null, speed: 30, bg: '#05070d', color: '#e7e2f5', head: '#f8d66d', font: '' };
  bsTitleD() { return Object.assign({}, this.BS_TITLE_DEF, this.state.titleDesign || {}); }
  bsTitleSet(patch) { this.setState(s => ({ titleDesign: Object.assign({}, s.titleDesign || {}, patch) })); clearTimeout(this._tdSaveT); this._tdSaveT = setTimeout(() => this.saveState(), 400); }
  bsCredD() { return Object.assign({}, this.BS_CRED_DEF, this.state.credits || {}); }
  bsCredSet(patch) { this.setState(s => ({ credits: Object.assign({}, s.credits || {}, patch) })); clearTimeout(this._crSaveT); this._crSaveT = setTimeout(() => this.saveState(), 400); }
  bsCredDefaultText() {
    const p = this.state.project || {};
    return ['# ' + String(p.game_name || 'MY GAME').toUpperCase(), p.subtitle || '', '', 'Game by | ' + (p.author || 'you'), p.company ? 'Studio | ' + p.company : '', '', 'Made with | BloomStudio', '', '', '# THANKS FOR PLAYING'].filter((l, i, a) => !(l === '' && a[i - 1] === '' && a[i - 2] === '')).join('\n');
  }
  bsCredText() { const t = this.bsCredD().text; return (t == null || t === '') ? this.bsCredDefaultText() : t; }
  bsCredLines(text) {
    // "# HEADING", "Role | Name", plain line, blank = gap.
    return String(text || '').split('\n').map(l => {
      const t = l.trim();
      if (!t) return { k: 'gap' };
      if (t.indexOf('# ') === 0) return { k: 'head', a: t.slice(2) };
      if (t.indexOf('|') > 0) { const i = t.indexOf('|'); return { k: 'role', a: t.slice(0, i).trim(), b: t.slice(i + 1).trim() }; }
      return { k: 'line', a: t };
    });
  }
  bsCreditsOn() { return this.bsCredD().on !== false; }
  bsCreditsShow(preview) { this._credAt = performance.now(); this.setState({ bsCredits: preview ? 'preview' : true }); }
  bsCreditsClose() {
    if (this._credKh) { window.removeEventListener('keydown', this._credKh, true); this._credKh = null; }
    this.keys && this.keys.clear && this.keys.clear();
    this.setState({ bsCredits: null });
  }
  bsCreditsEl() {
    // The rolling credits overlay (play or preview). Any key / click skips; it closes at the end.
    if (!this.state.bsCredits) return null;
    const h = React.createElement, C = this.bsCredD(), lines = this.bsCredLines(this.bsCredText());
    const font = C.font || "'Silkscreen',monospace", dur = Math.max(5, Math.min(300, Number(C.speed) || 30));
    if (!this._credKh) {
      this._credKh = ev => { if (performance.now() < (this._credAt || 0) + 400) return; ev.preventDefault(); ev.stopPropagation(); this.bsCreditsClose(); };
      window.addEventListener('keydown', this._credKh, true);
    }
    const rows = lines.map((l, i) => l.k === 'gap' ? h('div', { key: i, style: { height: '1.6em' } })
      : l.k === 'head' ? h('div', { key: i, style: { fontSize: '2em', color: C.head, letterSpacing: '0.12em', margin: '0.4em 0', textShadow: '0 0 14px ' + C.head } }, l.a)
      : l.k === 'role' ? h('div', { key: i, style: { margin: '0.5em 0' } }, h('div', { style: { fontSize: '0.75em', opacity: 0.65, letterSpacing: '0.2em', textTransform: 'uppercase' } }, l.a), h('div', { style: { fontSize: '1.25em' } }, l.b))
      : h('div', { key: i, style: { fontSize: '1em', margin: '0.3em 0' } }, l.a));
    return h('div', { 'data-nozoom': '1', 'data-nosec': '1', 'data-credits': '1', onClick: () => { if (performance.now() > (this._credAt || 0) + 400) this.bsCreditsClose(); },
      style: { position: 'fixed', inset: 0, zIndex: 450, background: C.bg, overflow: 'hidden', cursor: 'pointer', fontFamily: font, color: C.color, fontSize: '20px', textAlign: 'center' } },
      h('style', null, '@keyframes bsCredRoll{from{transform:translateY(0)}to{transform:translateY(calc(-100% - 100vh))}}'),
      h('div', { onAnimationEnd: () => this.bsCreditsClose(), style: { position: 'absolute', left: 0, right: 0, top: '100%', padding: '0 10%', animation: 'bsCredRoll ' + dur + 's linear forwards' } }, rows),
      h('div', { style: { position: 'absolute', right: '16px', bottom: '12px', fontSize: '11px', opacity: 0.5, fontFamily: "'JetBrains Mono',monospace" } }, (this.state.bsCredits === 'preview' ? 'PREVIEW \u00b7 ' : '') + 'any key / click skips'));
  }
  bsTitleVals() {
    // Values for the title-screen template (stage, background, panel, name, subtitle).
    const h = React.createElement, T = this.bsTitleD(), p = this.state.project || {};
    const m = this._bsTitleStage || { w: 1000, h: 640 };
    const url = T.bg === 'cover' ? p.cover : T.bg === 'image' ? T.bgImg : null;
    const hex = (c, a) => { const x = /^#([0-9a-f]{6})$/i.exec(c || ''); if (!x) return c; const n = parseInt(x[1], 16); return 'rgba(' + (n >> 16 & 255) + ',' + (n >> 8 & 255) + ',' + (n & 255) + ',' + a + ')'; };
    const bg = url ? h('div', { key: 'tbg', style: { position: 'absolute', inset: 0, zIndex: 0, pointerEvents: 'none' } },
      this.bsMoveLayer('title', url, Object.assign({ mode: 'stretch' }, T.bgMove || {}), Math.max(10, m.w), Math.max(10, m.h), 0),
      h('div', { style: { position: 'absolute', inset: 0, background: 'rgba(0,0,0,' + Math.max(0, Math.min(0.9, Number(T.dim) || 0)) + ')' } })) : null;
    const nameTxt = (T.name || p.game_name || 'BLOOMQUEST').toUpperCase();
    return {
      titleStageRef: this.bsMenuMeasure('_bsTitleStage'),
      titleStageStyle: 'position:relative;width:calc(100% + 52px);height:calc(100% + 52px);margin:-26px;display:flex;flex-direction:column;align-items:center;justify-content:' + (T.pos === 'low' ? 'flex-end' : 'center') + ';padding-bottom:' + (T.pos === 'low' ? '7%' : '0') + ';overflow:hidden;box-sizing:border-box;background:#05070d',
      titleBgEl: bg,
      titleBoxStyle: 'position:relative;z-index:1;display:flex;flex-direction:column;align-items:center;gap:16px;padding:34px 44px;background:' + hex(T.panel, Math.max(0, Math.min(1, T.panelOp == null ? 1 : Number(T.panelOp)))) + ';border:2px solid ' + T.border + ';box-shadow:0 0 44px ' + hex(T.border, 0.35) + ';min-width:440px;max-width:520px',
      titleNameStyle: "font-family:" + (T.nameFont || "'Silkscreen',monospace") + ";font-size:" + Math.max(10, Math.min(80, Number(T.nameSize) || 26)) + "px;color:" + T.nameColor + ";text-shadow:0 0 18px " + T.nameGlow + ";letter-spacing:3px;text-align:center;line-height:1.2",
      titleNameEl: T.logo ? h('img', { src: T.logo, alt: nameTxt, style: { maxWidth: '420px', maxHeight: '180px', imageRendering: 'pixelated', display: 'block' } }) : nameTxt,
      titleSubStyle: 'font-size:9px;color:' + T.subColor + ';letter-spacing:3px' + (T.subBlink ? ';animation:bmblink 1.6s infinite' : ''),
      titleSubtitle: (T.sub || p.subtitle || 'select a file').toUpperCase()
    };
  }
  bsPickTitleImage(key, max, png) {
    // Title LOGO (PNG, keeps transparency) or BACKGROUND (JPEG) upload.
    const inp = document.createElement('input'); inp.type = 'file'; inp.accept = 'image/*';
    inp.onchange = () => {
      const f = inp.files && inp.files[0]; if (!f) return;
      const rd = new FileReader();
      rd.onload = () => { const img = new Image(); img.onload = () => {
        const sc = Math.min(1, max / Math.max(img.width, img.height)), cv = document.createElement('canvas');
        cv.width = Math.max(1, Math.round(img.width * sc)); cv.height = Math.max(1, Math.round(img.height * sc));
        const g = cv.getContext('2d'); g.imageSmoothingEnabled = sc < 1; g.drawImage(img, 0, 0, cv.width, cv.height);
        const url = png ? cv.toDataURL('image/png') : cv.toDataURL('image/jpeg', 0.86);
        this.bsTitleSet(key === 'logo' ? { logo: url } : { bg: 'image', bgImg: url });
        this.bsSizeNote('Title ' + (key === 'logo' ? 'logo' : 'background') + ' set (' + cv.width + '\u00d7' + cv.height + ', ' + Math.round(url.length / 1024) + ' KB)');
      }; img.onerror = () => this.log('Could not read that image file.', '#ff6f91'); img.src = rd.result; };
      rd.readAsDataURL(f);
    };
    inp.click();
  }
  bsProjHomeExtra(K) {
    // The second row of Project-home cards: TITLE SCREEN, END CREDITS, NOTES + TO-DO, VERSION HISTORY.
    const h = React.createElement, s = this.state, p = s.project || {}, T = this.bsTitleD(), C = this.bsCredD();
    const { card, lab, btn, chip, inSt, stop } = K;
    const colour = (val, fn, label) => h('label', { key: label, style: { display: 'flex', alignItems: 'center', gap: '5px', fontSize: '10px', color: '#b6b0ca', cursor: 'pointer' } },
      h('span', { style: { position: 'relative', width: '22px', height: '16px', borderRadius: '3px', border: '1px solid #2b3150', background: val, overflow: 'hidden' } },
        h('input', { type: 'color', value: /^#[0-9a-f]{6}$/i.test(val || '') ? val : '#ffffff', onChange: e => fn(e.target.value), style: { position: 'absolute', inset: 0, opacity: 0, width: '100%', height: '100%', cursor: 'pointer' } })), label);
    const slider = (label, val, min, max, step, fmt, fn) => h('div', { key: label, style: { display: 'flex', alignItems: 'center', gap: '8px', margin: '4px 0' } },
      h('span', { style: { flex: '0 0 62px', fontSize: '9px', letterSpacing: '1px', color: '#7a7f9c' } }, label),
      h('input', { type: 'range', min: min, max: max, step: step, value: val, onChange: e => fn(Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#d85cff' } }),
      h('span', { style: { flex: '0 0 50px', fontSize: '10px', color: '#e7e2f5', textAlign: 'right' } }, fmt(val)));
    const fontSel = (val, fn) => h('select', { value: val || '', onKeyDown: stop, onChange: e => fn(e.target.value), style: Object.assign({}, inSt, { width: 'auto', minWidth: '140px' }) },
      [h('option', { key: 'd', value: '' }, 'Pixel (default)')].concat(this.HUD_FONTS.map(f => h('option', { key: f.value, value: f.value }, f.label))));
    const mv = T.bgMove || {}, mvSet = q => this.bsTitleSet({ bgMove: Object.assign({}, mv, q) }), spd = v => v === 0 ? 'still' : (v > 0 ? '+' : '') + v + '/s';
    const title = card('TITLE SCREEN', '#ff75bd', [
      h('div', { key: 'pv', style: { display: 'flex', gap: '6px', marginBottom: '6px' } }, btn('\u25b6 PREVIEW', () => this.openTitle(), '#59e391'), btn('RESET LOOK', () => { if (window.confirm('Title screen back to the built-in look?')) this.bsTitleSet(Object.assign({}, this.BS_TITLE_DEF)); }, '#ff6f91')),
      lab('TITLE (blank = game name)'), h('input', { key: 'tn', value: T.name, placeholder: p.game_name || '', onKeyDown: stop, onChange: e => this.bsTitleSet({ name: e.target.value }), style: inSt }),
      h('div', { key: 'tc', style: { display: 'flex', flexWrap: 'wrap', gap: '10px', alignItems: 'center', margin: '6px 0' } }, colour(T.nameColor, v => this.bsTitleSet({ nameColor: v }), 'Colour'), colour(T.nameGlow, v => this.bsTitleSet({ nameGlow: v }), 'Glow'), fontSel(T.nameFont, v => this.bsTitleSet({ nameFont: v }))),
      slider('SIZE', Number(T.nameSize) || 26, 12, 72, 1, v => v + 'px', v => this.bsTitleSet({ nameSize: v })),
      h('div', { key: 'lg', style: { display: 'flex', gap: '6px', margin: '4px 0 6px' } }, btn(T.logo ? 'CHANGE LOGO' : '\u2b06 LOGO IMAGE (instead of text)', () => this.bsPickTitleImage('logo', 640, true), '#78a9ff'), T.logo ? btn('\u2715', () => this.bsTitleSet({ logo: null }), '#ff6f91') : null),
      lab('SUBTITLE (blank = project subtitle)'), h('input', { key: 'ts', value: T.sub, placeholder: p.subtitle || 'select a file', onKeyDown: stop, onChange: e => this.bsTitleSet({ sub: e.target.value }), style: inSt }),
      h('div', { key: 'sc', style: { display: 'flex', gap: '10px', alignItems: 'center', margin: '6px 0' } }, colour(T.subColor, v => this.bsTitleSet({ subColor: v }), 'Colour'), chip('BLINK', !!T.subBlink, () => this.bsTitleSet({ subBlink: !T.subBlink }))),
      lab('BACKGROUND'), h('div', { key: 'bg', style: { display: 'flex', flexWrap: 'wrap', gap: '5px' } },
        chip('NONE', T.bg === 'none', () => this.bsTitleSet({ bg: 'none' })), chip('COVER', T.bg === 'cover', () => p.cover ? this.bsTitleSet({ bg: 'cover' }) : this.log('Set a COVER image in GAME IDENTITY first.', '#ff9d5c')),
        chip(T.bgImg ? 'IMAGE' : 'IMAGE\u2026', T.bg === 'image', () => T.bgImg && T.bg !== 'image' ? this.bsTitleSet({ bg: 'image' }) : this.bsPickTitleImage('bg', 1280, false)),
        T.bgImg ? btn('\u2b06', () => this.bsPickTitleImage('bg', 1280, false), '#78a9ff', { padding: '3px 8px' }) : null),
      T.bg !== 'none' ? h('div', { key: 'bgc' }, slider('DIM', Number(T.dim) || 0, 0, 0.9, 0.05, v => Math.round(v * 100) + '%', v => this.bsTitleSet({ dim: v })),
        slider('X SPEED', Number(mv.x) || 0, -200, 200, 2, spd, v => mvSet({ x: v })), slider('Y SPEED', Number(mv.y) || 0, -200, 200, 2, spd, v => mvSet({ y: v })),
        h('div', { style: { display: 'flex', gap: '5px' } }, chip('STRETCH', mv.mode !== 'tile', () => mvSet({ mode: 'stretch' })), chip('TILE', mv.mode === 'tile', () => mvSet({ mode: 'tile' })))) : null,
      lab('MENU PANEL'), h('div', { key: 'pn', style: { display: 'flex', flexWrap: 'wrap', gap: '10px', alignItems: 'center' } }, colour(T.panel, v => this.bsTitleSet({ panel: v }), 'Panel'), colour(T.border, v => this.bsTitleSet({ border: v }), 'Border'),
        chip('CENTER', T.pos !== 'low', () => this.bsTitleSet({ pos: 'center' })), chip('LOW', T.pos === 'low', () => this.bsTitleSet({ pos: 'low' }))),
      slider('OPACITY', T.panelOp == null ? 1 : Number(T.panelOp), 0, 1, 0.05, v => Math.round(v * 100) + '%', v => this.bsTitleSet({ panelOp: v }))]);
    const credits = card('END CREDITS', '#f8d66d', [
      h('div', { key: 'pv', style: { display: 'flex', gap: '6px', marginBottom: '6px', alignItems: 'center' } }, btn('\u25b6 PREVIEW', () => this.bsCreditsShow(true), '#59e391'),
        chip(C.on !== false ? 'ROLL AFTER WINNING' : 'OFF', C.on !== false, () => this.bsCredSet({ on: C.on === false })),
        btn('RESET TEXT', () => { if (window.confirm('Credits text back to the one made from your project info?')) this.bsCredSet({ text: null }); }, '#ff6f91')),
      h('div', { key: 'hint', style: { fontSize: '10px', color: '#7a7f9c', lineHeight: 1.5, margin: '4px 0' } }, '# HEADING  \u00b7  Role | Name  \u00b7  plain line  \u00b7  blank line = space'),
      h('textarea', { key: 'tx', value: this.bsCredText(), rows: 9, onKeyDown: stop, onChange: e => this.bsCredSet({ text: e.target.value }), style: Object.assign({}, inSt, { resize: 'vertical', lineHeight: 1.45 }) }),
      slider('ROLL', Number(C.speed) || 30, 8, 180, 1, v => v + 's', v => this.bsCredSet({ speed: v })),
      h('div', { key: 'cl', style: { display: 'flex', flexWrap: 'wrap', gap: '10px', alignItems: 'center', marginTop: '4px' } },
        colour(C.bg, v => this.bsCredSet({ bg: v }), 'Back'), colour(C.color, v => this.bsCredSet({ color: v }), 'Text'), colour(C.head, v => this.bsCredSet({ head: v }), 'Headings'), fontSel(C.font, v => this.bsCredSet({ font: v }))),
      h('div', { key: 'nt', style: { fontSize: '10px', color: '#5b6079', marginTop: '6px', lineHeight: 1.5 } }, 'They roll after the ending pages when the game is won. Logic \u203a THEN \u203a STORY \u203a Roll the credits plays them any time.')]);
    // Notes + to-do.
    const todo = p.todo || [], setTodo = t => this.bsProjSet('todo', t);
    const notes = card('NOTES + TO-DO \u00b7 ' + todo.filter(x => !x.done).length + ' open', '#78a9ff', [
      h('textarea', { key: 'nt', value: p.notes || '', rows: 5, placeholder: 'Story, characters, ideas\u2026', onKeyDown: stop, onChange: e => this.bsProjSet('notes', e.target.value), style: Object.assign({}, inSt, { resize: 'vertical', lineHeight: 1.45 }) }),
      lab('TO-DO'),
      ...todo.map((t, i) => h('div', { key: 'td' + i, style: { display: 'flex', alignItems: 'center', gap: '7px', padding: '3px 0', fontSize: '12px' } },
        h('input', { type: 'checkbox', checked: !!t.done, onChange: () => setTodo(todo.map((x, j) => j === i ? Object.assign({}, x, { done: !x.done }) : x)), style: { accentColor: '#59e391' } }),
        h('span', { style: { flex: 1, color: t.done ? '#5b6079' : '#e7e2f5', textDecoration: t.done ? 'line-through' : 'none' } }, t.t),
        h('button', { onClick: () => setTodo(todo.filter((x, j) => j !== i)), title: 'Remove', style: { border: 0, background: 'transparent', color: '#5b6079', cursor: 'pointer', fontSize: '12px' } }, '\u2715'))),
      h('input', { key: 'add', placeholder: '+ add a to-do and press Enter', onKeyDown: e => { e.stopPropagation(); if (e.key === 'Enter' && e.target.value.trim()) { setTodo(todo.concat({ t: e.target.value.trim(), done: false })); e.target.value = ''; } }, style: Object.assign({}, inSt, { marginTop: '4px' }) }),
      todo.some(x => x.done) ? btn('CLEAR DONE', () => setTodo(todo.filter(x => !x.done)), null, { marginTop: '6px' }) : null]);
    // Version history.
    const log = p.changelog || [];
    const addLog = txt => { const t = String(txt || '').trim(); if (!t) return; this.bsProjSet('changelog', [{ v: p.version || '0.0.1', d: Date.now(), t: t }].concat(log)); };
    const history = card('VERSION HISTORY \u00b7 v' + (p.version || '0.0.1'), '#d85cff', [
      h('input', { key: 'in', placeholder: 'What changed in v' + (p.version || '0.0.1') + '? Enter adds it', onKeyDown: e => { e.stopPropagation(); if (e.key === 'Enter') { addLog(e.target.value); e.target.value = ''; } }, style: inSt }),
      h('div', { key: 'bt', style: { display: 'flex', gap: '6px', margin: '6px 0' } },
        btn('+ PATCH', () => this.bumpVersion('patch'), null), btn('+ MINOR', () => this.bumpVersion('minor'), null),
        log.length ? btn('\u29c9 COPY ALL', () => { const txt = log.map(e => 'v' + e.v + ' \u2014 ' + e.t).join('\n'); try { navigator.clipboard.writeText(txt).then(() => this.log('Version history copied.', '#59e391')); } catch (er) {} }, '#59e391') : null),
      log.length ? h('div', { key: 'ls', style: { maxHeight: '220px', overflow: 'auto' } }, log.map((e, i) => h('div', { key: i, style: { display: 'flex', gap: '8px', padding: '4px 0', borderBottom: '1px solid #1b2036', fontSize: '12px' } },
        h('span', { style: { flex: '0 0 54px', color: '#d85cff' } }, 'v' + e.v), h('span', { style: { flex: 1, color: '#e7e2f5' } }, e.t),
        h('span', { style: { color: '#5b6079', fontSize: '10px', whiteSpace: 'nowrap' } }, new Date(e.d).toLocaleDateString()),
        h('button', { onClick: () => this.bsProjSet('changelog', log.filter((x, j) => j !== i)), style: { border: 0, background: 'transparent', color: '#5b6079', cursor: 'pointer' } }, '\u2715')))) : h('div', { key: 'no', style: { fontSize: '11px', color: '#5b6079' } }, 'Nothing logged yet.')]);
    return [title, credits, notes, history];
  }
  bsProjectHome() {"""

# Self-test checks (window.bloomHudTest()).
SELF_TEST = r"""      // Build 160: credits parse + default text; title values; credits overlay; Logic roll_credits listed.
      {
        const L = this.bsCredLines('# THE END\nGame by | quart\n\nthanks');
        const keepT = this.state.titleDesign;
        this.state.titleDesign = { name: 'Zed', nameColor: '#112233', pos: 'low', panelOp: 0.5 };
        const V = this.bsTitleVals();
        this.state.titleDesign = keepT;
        ok('credits + title: lines parse, default text uses the project, title look applies, roll_credits in Logic',
          L.length === 4 && L[0].k === 'head' && L[1].k === 'role' && L[1].b === 'quart' && L[2].k === 'gap' && L[3].k === 'line'
          && /THANKS FOR PLAYING/.test(this.bsCredDefaultText()) && V.titleNameEl === 'ZED' && /#112233/.test(V.titleNameStyle) && /flex-end/.test(V.titleStageStyle) && /rgba\(11,14,26,0\.5\)/.test(V.titleBoxStyle)
          && this.LOGIC_ACTIONS.some(a => a.id === 'roll_credits'), [L.map(x => x.k), V.titleBoxStyle.slice(0, 160)]);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.52', color: '#ff75bd', rows: [
          ['Title screen editor', 'Project home \u203a TITLE SCREEN: title text or a logo image (colour, size, font, glow), subtitle, background (cover or an image, dimmed, and it can scroll), menu panel colours, CENTER / LOW. \u25b6 PREVIEW opens it.'],
          ['End credits', 'Project home \u203a END CREDITS: write them (# HEADING, Role | Name), set speed, colours and font. They roll after the ending when you win; any key skips. Logic \u203a Roll the credits plays them any time.'],
          ['Notes, to-do, version history', 'Project home: a notes pad, a to-do checklist, and a version log with COPY ALL for devlogs \u2014 all saved with the project.']
        ] },
"""

# The title screen's markup: stage + background + styled panel / name / subtitle.
TITLE_OPEN_OLD = ('        <sc-if value="{{ showTitle }}" hint-placeholder-val="{{ false }}">\n'
                  '          <div style="display:flex;flex-direction:column;align-items:center;gap:16px;padding:34px 44px;background:#0b0e1a;border:2px solid #5b2a7d;box-shadow:0 0 44px rgba(216,92,255,0.25);min-width:440px;max-width:520px">')
TITLE_OPEN_NEW = ('        <sc-if value="{{ showTitle }}" hint-placeholder-val="{{ false }}">\n'
                  '          <div ref="{{ titleStageRef }}" data-nosec="1" style="{{ titleStageStyle }}">{{ titleBgEl }}\n'
                  '          <div style="{{ titleBoxStyle }}">')

# (old, new) one-for-one patches in the app document.
PATCHES = [
    ("  bsProjectHome() {", CODE),
    # Project home: the second row of cards.
    ("      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '12px', alignItems: 'start' } }, identity, start, release, saves));",
     "      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '12px', alignItems: 'start' } }, identity, start, release, saves,\n"
     "        ...this.bsProjHomeExtra({ card: card, lab: lab, btn: btn, chip: chip, inSt: inSt, stop: stop })));"),
    # Title screen markup.
    (TITLE_OPEN_OLD, TITLE_OPEN_NEW),
    ("            <div style=\"font-family:'Silkscreen',monospace;font-size:26px;color:#ff75bd;text-shadow:0 0 18px rgba(255,117,189,0.8);letter-spacing:3px;text-align:center;line-height:1.2\">{{ titleGameName }}</div>\n"
     "            <div style=\"font-size:9px;color:#9a6bd0;letter-spacing:3px;animation:bmblink 1.6s infinite\">{{ titleSubtitle }}</div>",
     "            <div style=\"{{ titleNameStyle }}\">{{ titleNameEl }}</div>\n"
     "            <div style=\"{{ titleSubStyle }}\">{{ titleSubtitle }}</div>"),
    ("              <span style=\"font-size:7px;letter-spacing:2px;color:#5b6079\">MADE WITH BLOOMSTUDIO</span>\n            </div>\n          </div>\n        </sc-if>",
     "              <span style=\"font-size:7px;letter-spacing:2px;color:#5b6079\">MADE WITH BLOOMSTUDIO</span>\n            </div>\n          </div>\n          </div>\n        </sc-if>"),
    ("      titleSubtitle: (s.project.subtitle || 'select a file').toUpperCase(),",
     "      ...(t === 'Run' && !s.running && !!s.title ? this.bsTitleVals() : { titleSubtitle: '' }),"),
    # Credits overlay (fixed, above everything) + its props.
    ('\n  <sc-if value="{{ showDemoBanner }}" hint-placeholder-val="{{ false }}">', '\n  {{ bsCreditsEl }}\n  <sc-if value="{{ showDemoBanner }}" hint-placeholder-val="{{ false }}">'),
    ("      won: s.won,", "      won: s.won,\n      bsCreditsEl: s.bsCredits ? this.bsMenuSafe('credits', () => this.bsCreditsEl()) : null,"),
    # Roll after winning: straight away with no ending pages, else after the last page.
    ("    const patch = { won: true };", "    const patch = { won: true };\n    if (!pages.length && this.bsCreditsOn()) setTimeout(() => { if (this.state.won) this.bsCreditsShow(false); }, 1400);"),
    ("      if (s.scenePage.i >= s.scenePage.pages.length - 1) return { scenePage: null };",
     "      if (s.scenePage.i >= s.scenePage.pages.length - 1) { if (s.won && this.bsCreditsOn()) { this._credAt = performance.now(); return { scenePage: null, bsCredits: true }; } return { scenePage: null }; }"),
    # Logic: Roll the credits.
    ("    { id:'lose',       label:'Lose the game',   arg:'none', g:'STORY' },",
     "    { id:'lose',       label:'Lose the game',   arg:'none', g:'STORY' },\n    { id:'roll_credits', label:'Roll the credits', arg:'none', g:'STORY' },"),
    ("      case 'play_as_hero': if (this._bsDog) this.bsToggleDog(); return true;",
     "      case 'play_as_hero': if (this._bsDog) this.bsToggleDog(); return true;\n      case 'roll_credits': this.bsCreditsShow(false); return true;"),
    # Save / load titleDesign + credits with the project.
    ("'persistRules','vpLook',", "'persistRules','vpLook','titleDesign','credits',"),
    ("      vpLook: this.state.vpLook || null,", "      vpLook: this.state.vpLook || null,\n      titleDesign: this.state.titleDesign || null,\n      credits: this.state.credits || null,"),
    ("          if (d.vpLook && typeof d.vpLook === 'object') next.vpLook = d.vpLook;",
     "          if (d.vpLook && typeof d.vpLook === 'object') next.vpLook = d.vpLook;\n"
     "          if (d.titleDesign && typeof d.titleDesign === 'object') next.titleDesign = d.titleDesign;\n"
     "          if (d.credits && typeof d.credits === 'object') next.credits = d.credits;"),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 160 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.51'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.51'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 159 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 160 bundle")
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
