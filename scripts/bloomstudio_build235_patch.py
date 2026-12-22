"""Patch the spiralside.com BloomStudio bundle from build 234 to build 235: better HUD badge styling.

  Badge inspector (HUD tool / EDIT HUD):
  * SIZE: S / M / L / XL presets plus a SCALE slider (40% - 500%) for any size. Presets no longer stretch
    a badge to fill its zone (old L = width:fill + 34px tall); they only change the size. Bars get a
    BAR WIDTH slider (60 - 900 px) and their track grows with the size.
  * ICON: type any emoji, symbol or WORD (up to 16 characters), pick from 92 more emoji, or use one
    of your SPRITES as the icon (pips, counts, labels...). Pips draw each icon at its own width and
    fill partial hearts with a clip, so wide icons and words work.
  * COLOUR: the 6 theme colours + a 24-colour palette + your project's pen colours + any colour
    (colour picker or hex). Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build235_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.16.1", "2.16.2"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "234", "235"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

EMOJI_JS = '["\\u2764", "\\ud83e\\udde1", "\\ud83d\\udc9b", "\\ud83d\\udc9a", "\\ud83d\\udc99", "\\ud83d\\udc9c", "\\ud83d\\udda4", "\\ud83e\\udd0d", "\\ud83d\\udc96", "\\ud83d\\udc94", "\\u2b50", "\\ud83c\\udf1f", "\\u2728", "\\ud83d\\udcab", "\\ud83d\\udd25", "\\ud83d\\udca7", "\\u26a1", "\\u2744", "\\ud83c\\udf19", "\\u2600", "\\ud83c\\udf08", "\\ud83c\\udf00", "\\ud83d\\udc80", "\\ud83d\\udc7b", "\\ud83d\\udc7e", "\\ud83e\\udd16", "\\ud83d\\udde1", "\\u2694", "\\ud83d\\udee1", "\\ud83c\\udff9", "\\ud83d\\udd2b", "\\ud83d\\udca3", "\\ud83e\\udde8", "\\ud83e\\ude84", "\\ud83d\\udd11", "\\ud83d\\udddd", "\\ud83d\\udc8e", "\\ud83d\\udcb0", "\\ud83e\\ude99", "\\ud83d\\udc51", "\\ud83c\\udfc6", "\\ud83c\\udfc5", "\\ud83c\\udf4e", "\\ud83c\\udf44", "\\ud83c\\udf52", "\\ud83e\\udd55", "\\ud83c\\udf57", "\\ud83e\\uddea", "\\u2697", "\\ud83d\\udc8a", "\\u23f0", "\\u231b", "\\ud83c\\udfaf", "\\ud83c\\udfb2", "\\ud83c\\udccf", "\\ud83c\\udfb5", "\\ud83d\\udc31", "\\ud83d\\udc38", "\\ud83e\\udd8a", "\\ud83d\\udc1d", "\\ud83e\\udd8b", "\\ud83d\\udc1f", "\\ud83d\\ude80", "\\ud83d\\udef8", "\\ud83c\\udf38", "\\ud83c\\udf40", "\\ud83c\\udf3f", "\\ud83e\\udeb6", "\\ud83e\\udded", "\\ud83d\\uddfa", "\\ud83d\\udcdc", "\\ud83d\\udce6", "\\ud83c\\udf81", "\\ud83d\\udd12", "\\ud83d\\udd13", "\\ud83d\\udeaa", "\\ud83d\\udd6f", "\\ud83d\\udca1", "\\u2705", "\\u274c", "\\u2757", "\\u2753", "\\u2795", "\\u2796", "\\ud83d\\udfe5", "\\ud83d\\udfe7", "\\ud83d\\udfe8", "\\ud83d\\udfe9", "\\ud83d\\udfe6", "\\ud83d\\udfea", "\\u2b1b", "\\u2b1c"]'      # 92 emoji, \\u-escaped (ASCII file)
PAL_JS = '["#ff3b5c", "#ff6f91", "#ff4bcb", "#d85cff", "#a46bff", "#7b5fff", "#4da3ff", "#37d0ff", "#00f6d6", "#59e391", "#9be564", "#d4f06b", "#ffd93d", "#f8a13d", "#ff7a3a", "#e0503a", "#ffffff", "#cfe3ff", "#a0a8c0", "#6b7194", "#3a3f5c", "#101014", "#8a5a33", "#c96a2b"]'          # 24-colour HUD palette

CODE = r"""  // ---- HUD badge styling (build 235) ----
  HUD_EMOJI = """ + EMOJI_JS + r""";
  HUD_PALETTE = """ + PAL_JS + r""";
  bsHudScale(b) {
    // Badge size as a multiplier: the SIZE slider (b.scale, %) wins, else the S/M/L preset.
    if (b && b.scale != null && !isNaN(Number(b.scale))) return Math.max(0.4, Math.min(5, Number(b.scale) / 100));
    return this.HUD_SIZE[b && b.size] || 1;
  }
  bsHudIconHtml(icon) {
    // An icon as HTML: 'spr:<id>' = one of the project's sprites, anything else = escaped text.
    const t = String(icon == null ? '' : icon);
    if (t.indexOf('spr:') === 0) {
      const i = this.bsSprById(t.slice(4));
      if (this.bsOkSpr(i) && this.spriteHasArt(i)) return '<img alt="" src="' + this.spriteDataURL(i, 0) + '" style="width:1em;height:1em;image-rendering:pixelated;vertical-align:-0.1em;display:inline-block">';
      return '?';
    }
    return t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }
  bsHudSetScale(id, pct) {
    // SIZE slider: set the scale (null = back to the preset); the text follows it.
    this.hudMutate(cfg => { const b = this.bsHudFind(cfg, id); if (!b) return;
      if (pct == null) delete b.scale; else b.scale = Math.round(pct);
      if (b.style && b.style.text) { delete b.style.text.size; if (!Object.keys(b.style.text).length) delete b.style.text; } });
  }
  bsHudSetBarW(id, px) {
    this.hudMutate(cfg => { const b = this.bsHudFind(cfg, id); if (!b) return;
      b.style = b.style || {}; b.style.box = Object.assign({}, b.style.box || {});
      if (px == null) { delete b.style.box.wMode; delete b.style.box.w; } else { b.style.box.wMode = 'px'; b.style.box.w = Math.round(px); } });
  }
  bsHudSizeUI(b) {
    // SIZE slider (+ BAR WIDTH for bars) under the S / M / L / XL presets.
    if (!b) return null;
    const h = React.createElement, pct = Math.round(this.bsHudScale(b) * 100), st = this.hudStyle(b);
    const row = (label, min, max, step, val, fmt, on, onReset, own, tip) => h('div', { key: label, title: tip, style: { display: 'flex', alignItems: 'center', gap: '7px', padding: '2px 0 5px' } },
      h('span', { style: { fontSize: '10px', color: '#8f93af', flex: '0 0 64px' } }, label),
      h('input', { type: 'range', min: min, max: max, step: step, value: val, onChange: e => on(Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#00F6D6' } }),
      h('span', { style: { fontSize: '10px', color: own ? '#00F6D6' : '#8f93af', flex: '0 0 44px', textAlign: 'right' } }, fmt(val)),
      h('button', { type: 'button', onClick: onReset, title: 'Back to the preset', style: { border: 0, background: 'transparent', color: own ? '#f8d66d' : '#3a3f5c', cursor: 'pointer', fontSize: '11px', padding: '0 2px' } }, '\u21ba'));
    const out = [row('Scale', 40, 500, 5, pct, v => v + '%', v => this.bsHudSetScale(b.id, v), () => this.bsHudSetScale(b.id, null), b.scale != null, 'Any size from 40% to 500% of the theme\u2019s text')];
    if (b.kind === 'bar') {
      const w = st.boxWMode === 'px' && st.boxW ? st.boxW : Math.round(220 * this.bsHudScale(b));
      out.push(row('Bar width', 60, 900, 10, w, v => v + 'px', v => this.bsHudSetBarW(b.id, v), () => this.bsHudSetBarW(b.id, null), st.boxWMode === 'px', 'How wide the bar is'));
    }
    return h('div', { 'data-hud-size': '1' }, out);
  }
  bsHudIconMoreUI(b) {
    // MORE ICONS: emoji grid + use a sprite as the icon.
    if (!b) return null;
    const h = React.createElement, open = !!this.state.hudIconMore, cur = String(b.icon || '');
    const head = h('button', { type: 'button', onClick: () => this.setState({ hudIconMore: !open }),
      style: { width: '100%', marginTop: '6px', padding: '5px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#b6b0ca', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, (open ? '\u25be' : '\u25b8') + ' MORE ICONS \u00b7 EMOJI \u00b7 SPRITES');
    if (!open) return h('div', null, head);
    const grid = h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(8,1fr)', gap: '3px', marginTop: '6px', maxHeight: '170px', overflowY: 'auto' } },
      this.HUD_EMOJI.map(g => h('button', { key: g, type: 'button', onClick: () => this.hudSetField(b.id, 'icon', g),
        style: { padding: '4px 0', borderRadius: '3px', border: '1px solid ' + (cur === g ? '#00F6D6' : '#2b3150'), background: cur === g ? 'rgba(0,246,214,0.1)' : '#141829', fontSize: '14px', cursor: 'pointer', lineHeight: 1.2 } }, g)));
    const sprs = this.state.sprites.map((sp, i) => ({ sp, i })).filter(x => x.sp && this.spriteHasArt(x.i));
    const curSpr = cur.indexOf('spr:') === 0 ? this.bsSprById(cur.slice(4)) : -1;
    const spSel = h('select', { value: this.bsOkSpr(curSpr) ? String(curSpr) : '', onKeyDown: e => e.stopPropagation(),
      onChange: e => { if (e.target.value === '') return; const id = this.bsSprEnsureId(Number(e.target.value)); if (id) this.hudSetField(b.id, 'icon', 'spr:' + id); },
      style: { flex: 1, minWidth: 0, padding: '5px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#e7e2f5', fontSize: '10px', fontFamily: 'inherit' } },
      [h('option', { key: '_', value: '' }, '\u2014 use a sprite as the icon \u2014')].concat(sprs.map(x => h('option', { key: x.i, value: String(x.i) }, x.sp.name || ('sprite ' + x.i)))));
    const thumb = this.bsOkSpr(curSpr) ? h('div', { style: { width: '26px', height: '26px', flex: '0 0 26px', background: 'url(' + this.spriteDataURL(curSpr, 0) + ') center/contain no-repeat', imageRendering: 'pixelated', border: '1px solid #2b3150', borderRadius: '3px' } }) : null;
    return h('div', null, head, grid, h('div', { style: { display: 'flex', gap: '6px', alignItems: 'center', marginTop: '6px' } }, thumb, spSel));
  }
  bsHudColorUI(b) {
    // COLOUR: theme colours, a 24-colour palette, the project's pen colours, any colour.
    if (!b) return null;
    const h = React.createElement, cur = String(this.hudColor(b.color) || '').toLowerCase();
    const sw = (key, hex, tip) => h('button', { key: key, type: 'button', title: tip || hex, onClick: () => this.hudSetField(b.id, 'color', key),
      style: { width: '100%', aspectRatio: '1', minHeight: '18px', borderRadius: '3px', cursor: 'pointer', background: hex, border: '2px solid ' + (String(hex).toLowerCase() === cur ? '#F3F7FF' : 'rgba(255,255,255,0.08)'), padding: 0 } });
    const grid = (items) => h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(8,1fr)', gap: '4px', marginBottom: '6px' } }, items);
    const lab = (t) => h('div', { style: { fontSize: '8px', letterSpacing: '1px', color: '#5b6079', margin: '4px 0 4px' } }, t);
    const theme = this.HUD_SWATCH_ORDER.map(k => sw(k, this.HUD_SWATCH[k], k));
    const pal = this.HUD_PALETTE.map(c => sw(c, c));
    const seen = new Set(this.HUD_PALETTE.concat(this.HUD_SWATCH_ORDER.map(k => this.HUD_SWATCH[k].toLowerCase())));
    const pens = (this.state.penColors || this.PEN_COLORS).slice(1).filter(c => c && /^#[0-9a-f]{6}$/i.test(c) && !seen.has(c.toLowerCase()) && (seen.add(c.toLowerCase()), true)).map(c => sw(c, c, 'pen colour ' + c));
    const hex = /^#[0-9a-f]{6}$/i.test(cur) ? cur : '#cfe3ff';
    return h('div', { 'data-hud-colour': '1' },
      lab('THEME'), grid(theme), lab('PALETTE'), grid(pal), pens.length ? lab('YOUR PEN COLOURS') : null, pens.length ? grid(pens) : null,
      h('div', { style: { display: 'flex', gap: '6px', alignItems: 'center', marginTop: '2px' } },
        h('input', { type: 'color', value: hex, onChange: e => this.hudSetField(b.id, 'color', e.target.value), title: 'Any colour', style: { width: '34px', height: '26px', padding: 0, border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', cursor: 'pointer' } }),
        h('input', { key: 'hx' + cur, defaultValue: cur, placeholder: '#rrggbb', onKeyDown: e => e.stopPropagation(),
          onBlur: e => { const v = String(e.target.value || '').trim(); if (/^#?[0-9a-f]{6}$/i.test(v)) this.hudSetField(b.id, 'color', v[0] === '#' ? v : '#' + v); },
          style: { flex: 1, minWidth: 0, padding: '5px 7px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#e7e2f5', fontSize: '10px', fontFamily: 'inherit' } })));
  }
"""
CODE = CODE.replace('__EMOJI_UNUSED__', '')

SELF_TEST = r"""      // Build 235: badge scale, icon html, presets don't stretch.
      {
        const r = [Math.abs(this.bsHudScale({ scale: 250 }) - 2.5) < 1e-9, this.bsHudScale({ size: 'lg' }) === this.HUD_SIZE.lg, this.bsHudScale({ scale: 9999 }) === 5,
          this.bsHudIconHtml('<b>') === '&lt;b&gt;', this.bsHudIconHtml('LIFE') === 'LIFE', !(this.HUD_BOX_PRESETS.lg.box && this.HUD_BOX_PRESETS.lg.box.wMode === 'fill'),
          this.HUD_EMOJI.length >= 80, this.HUD_PALETTE.length === 24];
        ok('HUD badges: size slider, any icon, palette', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.16.2', color: '#00F6D6', rows: [
          ['Badge size', 'HUD badges get a SCALE slider (40% \u2013 500%) next to S / M / L / XL, and bars a BAR WIDTH slider. L no longer stretches a badge across the whole screen.'],
          ['Any icon', 'Type any emoji, symbol or word as a badge icon (pips too), pick from a big emoji grid, or use one of your sprites.'],
          ['Colour palette', 'Badge colour now has the theme colours, a 24-colour palette, your pen colours and a picker for any colour.']
        ] },
"""

SIZE_OLD = "      hudSizePresets: [['sm', 'S', 'Small \u2014 short, shrink-wrapped'], ['md', 'M', 'Medium \u2014 the default, auto width and height'], ['lg', 'L', 'Large \u2014 fills its zone, 34px tall (boss bars)']].map(p => ({\n        label: p[1], title: p[2],\n        onClick: () => this.hudApplyBoxPreset(s.hudSel, p[0]),\n        style: 'width:28px;padding:5px 0;border-radius:3px;cursor:pointer;font-family:inherit;font-size:10px;border:1px solid '\n          + (b && (b.size || 'md') === p[0] ? '#00F6D6' : '#2b3150') + ';background:' + (b && (b.size || 'md') === p[0] ? 'rgba(0,246,214,0.12)' : '#141829')\n          + ';color:' + (b && (b.size || 'md') === p[0] ? '#00F6D6' : '#b6b0ca')\n      })),\n"
SIZE_NEW = """      hudSizePresets: [['sm', 'S', 85, 'Small (85%)'], ['md', 'M', 100, 'Medium (100%)'], ['lg', 'L', 135, 'Large (135%)'], ['xl', 'XL', 200, 'Extra large (200%)']].map(p => {
        const on = !!b && Math.round(this.bsHudScale(b) * 100) === p[2];
        return { label: p[1], title: p[3],
          onClick: () => this.hudApplyBoxPreset(s.hudSel, p[0]),
          style: 'min-width:28px;padding:5px 3px;border-radius:3px;cursor:pointer;font-family:inherit;font-size:10px;border:1px solid '
            + (on ? '#00F6D6' : '#2b3150') + ';background:' + (on ? 'rgba(0,246,214,0.12)' : '#141829') + ';color:' + (on ? '#00F6D6' : '#b6b0ca') };
      }),
      hudSizeSliderEl: this.bsHudSizeUI(b),
      hudIconMoreEl: this.bsHudIconMoreUI(b),
      hudColorPaletteEl: this.bsHudColorUI(b),
"""

PIPS_OLD = '        const ic = b.icon || \'\u2665\', col = this.hudTextCss(this.hudStyle(b));\n        let html = \'\';\n        for (let i = 0; i < max; i++) {\n          const fill = Math.max(0, Math.min(1, cur - i));\n          html += \'<span style="position:relative;display:inline-block;width:1em;height:1em;line-height:1;vertical-align:top">\'\n            + \'<span style="position:absolute;left:0;top:0;opacity:0.28">\' + ic + \'</span>\'\n            + (fill > 0 ? \'<span style="position:absolute;left:0;top:0;width:\' + (fill * 100) + \'%;overflow:hidden"><span style="display:block;width:1em;color:\' + col + \'">\' + ic + \'</span></span>\' : \'\')\n            + \'</span>\';\n        }\n        rec.valEl.innerHTML = html;\n        rec.valEl.style.letterSpacing = \'2px\';\n'
PIPS_NEW = """        // build 235: any icon (emoji, word, sprite) at its own width; a partial pip is clipped, not squeezed.
        const ic = this.bsHudIconHtml(b.icon || '\\u2665'), col = this.hudTextCss(this.hudStyle(b));
        let html = '';
        for (let i = 0; i < max; i++) {
          const fill = Math.max(0, Math.min(1, cur - i));
          html += '<span style="position:relative;display:inline-block;line-height:1;vertical-align:top;white-space:nowrap">'
            + '<span style="opacity:0.28">' + ic + '</span>'
            + (fill > 0 ? '<span style="position:absolute;left:0;top:0;white-space:nowrap;color:' + col + ';clip-path:inset(0 ' + ((1 - fill) * 100) + '% 0 0)">' + ic + '</span>' : '')
            + '</span>';
        }
        rec.valEl.innerHTML = html;
        rec.valEl.style.letterSpacing = '2px';
        rec.valEl.style.display = 'inline-flex'; rec.valEl.style.gap = Math.max(1, Math.round(2 * this.bsHudScale(b))) + 'px';
"""

PATCHES = [
    ("  hudOffsetOf(b) {", CODE + "  hudOffsetOf(b) {"),
    ("    const th = this.hudTheme(), acc = this.hudColor(b.color), sc = this.HUD_SIZE[b.size] || 1;",
     "    const th = this.hudTheme(), acc = this.hudColor(b.color), sc = this.bsHudScale(b);"),
    ("      if (bst.boxWMode === 'auto') el.style.minWidth = (b.size === 'lg' ? 'min(420px,86vw)' : b.size === 'sm' ? '120px' : '220px');",
     "      if (bst.boxWMode === 'auto') el.style.minWidth = b.scale != null ? 'min(' + Math.round(220 * this.bsHudScale(b)) + 'px,92vw)' : (b.size === 'lg' ? 'min(420px,86vw)' : b.size === 'sm' ? '120px' : '220px');"),
    ("      track.style.cssText = 'height:9px;border-radius:2px;background:rgba(0,0,0,0.45);overflow:hidden';",
     "      track.style.cssText = 'height:' + Math.max(4, Math.round(9 * this.bsHudScale(b))) + 'px;border-radius:2px;background:rgba(0,0,0,0.45);overflow:hidden';"),
    ("    if (b.icon && b.kind !== 'pips' && b.kind !== 'list') {\n      const ic = document.createElement('span');\n      ic.textContent = b.icon;\n",
     "    if (b.icon && b.kind !== 'pips' && b.kind !== 'list') {\n      const ic = document.createElement('span');\n      ic.innerHTML = this.bsHudIconHtml(b.icon);   // build 235: emoji, words or a sprite\n"),
    ("onHudIconText: (e) => this.hudSetField(s.hudSel, 'icon', String(e.target.value || '').slice(0, 2)),",
     "onHudIconText: (e) => this.hudSetField(s.hudSel, 'icon', Array.from(String(e.target.value || '')).slice(0, 16).join('')),"),
    ("    lg: { size: 'lg', box: { wMode: 'fill', hMode: 'px', h: 34 } }\n", "    lg: { size: 'lg', box: null },\n    xl: { size: 'lg', scale: 200, box: null }\n"),
    ("    sm: { size: 'sm', box: { wMode: 'auto', hMode: 'px', h: 22 } },\n", "    sm: { size: 'sm', box: null },\n"),
    ("        b.size = p.size;\n        if (!p.box) { if (b.style) { delete b.style.box; if (!Object.keys(b.style).length) delete b.style; } return; }\n",
     "        b.size = p.size;\n        if (p.scale) b.scale = p.scale; else delete b.scale;   // build 235\n"
     "        if (b.style && b.style.text) { delete b.style.text.size; if (!Object.keys(b.style.text).length) delete b.style.text; }\n"
     "        if (!p.box) { if (b.style && b.style.box) { ['wMode', 'w', 'hMode', 'h'].forEach(k => delete b.style.box[k]); if (!Object.keys(b.style.box).length) delete b.style.box; if (!Object.keys(b.style).length) delete b.style; } return; }   // keep corner / glow\n"),
    (SIZE_OLD, SIZE_NEW),
    (PIPS_OLD, PIPS_NEW),
    ('<input value="{{ hudSelIcon }}" sc-camel-max-length="2" sc-camel-on-change="{{ onHudIconText }}" placeholder="or any character" style="margin-top:6px;width:100%;padding:5px 7px;border:1px solid #2b3150;border-radius:3px;background:#141829;color:#e7e2f5;font-size:10px;font-family:inherit">\n',
     '<input value="{{ hudSelIcon }}" sc-camel-max-length="16" sc-camel-on-change="{{ onHudIconText }}" placeholder="or type any emoji, symbol or word" style="margin-top:6px;width:100%;padding:5px 7px;border:1px solid #2b3150;border-radius:3px;background:#141829;color:#e7e2f5;font-size:10px;font-family:inherit">\n                    {{ hudIconMoreEl }}\n'),
    ('                  <div style="display:flex;gap:5px;flex-wrap:wrap">\n                    <sc-for list="{{ hudColorPicks }}" as="cp" hint-placeholder-count="6">\n                      <button onclick="{{ cp.onClick }}" title="{{ cp.name }}" style="{{ cp.style }}"></button>\n                    </sc-for>\n                  </div>\n',
     '                  {{ hudColorPaletteEl }}\n'),
    ('                  <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:5px 0">\n                    <span style="font-size:10px;color:#8f93af">Zone</span>',
     '                  {{ hudSizeSliderEl }}\n                  <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:5px 0">\n                    <span style="font-size:10px;color:#8f93af">Zone</span>'),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 235 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.16.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.16.1'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 234 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 235 bundle")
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
