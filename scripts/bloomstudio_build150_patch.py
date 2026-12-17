"""Patch the spiralside.com BloomStudio bundle from build 149 to build 150: the Logic lists
(WHEN triggers, REQUIRES checks, THEN actions) catch up with everything added since they were
written - cards, quests, pets, weapons, power-ups, gear, the pause menu, music and screen FX.

  * WHEN: 19 new triggers (pickups of every kind, cards, all cards, quests accepted / completed,
    locked doors, pause / resume, low health, pet heals, switching to / from the pet).
    Card, weapon, power-up and quest triggers get a second picker: ANY, or one exact thing.
  * THEN: 24 new actions (give / take / equip weapons, power-ups, gear, cards, max hearts, full
    heal, invincibility, start / complete / reset quests, defeat every enemy, save the game,
    open the pause menu, shake / flash the screen, start / stop music, switch to the pet).
  * REQUIRES: cards, every card, a given card, max hearts, enemies defeated, quest active /
    done / not started, has a gear piece, playing as the pet or the hero.
  * Both drop-downs are grouped (ITEMS, WORLD, COMBAT, QUESTS, ...) so the long lists stay findable.
  * "the dog" wording in Logic becomes "the pet" (pets can be anything since build 141).
  * Self-test checks for the new lists, picks and actions.

Usage (Git Bash):
  python scripts/bloomstudio_build150_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.41", "2.10.42"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "149", "150"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# The new WHEN list. Same ids as before (saved rules keep working), grouped with g:, plus the
# new triggers. pick: names the list a trigger can be narrowed to (ANY or one exact thing).
# ---------------------------------------------------------------------------------------------
LOGIC_EVENTS = r"""  LOGIC_EVENTS = [
    { id:'game_start',  label:'Game starts', g:'GAME' },
    { id:'enter_room',  label:'Enter a room', g:'GAME' },
    { id:'timer',       label:'Every second', g:'GAME' },
    { id:'timer_done',  label:'A timer finishes', g:'GAME' },
    { id:'var_changed', label:'A variable changes', g:'GAME' },
    { id:'game_paused', label:'The game is paused (menu opens)', g:'GAME' },
    { id:'game_resumed',label:'The game is resumed (menu closes)', g:'GAME' },
    { id:'collect_coin',label:'Collect a coin', g:'ITEMS' },
    { id:'all_coins',   label:'All coins collected', g:'ITEMS' },
    { id:'collect_key', label:'Collect a key', g:'ITEMS' },
    { id:'collect_card',label:'Collect a card', g:'ITEMS', pick:'cards' },
    { id:'all_cards',   label:'Every card collected', g:'ITEMS' },
    { id:'collect_weapon', label:'Pick up a weapon', g:'ITEMS', pick:'weapons' },
    { id:'collect_item',label:'Pick up a gear / item pickup', g:'ITEMS' },
    { id:'collect_powerup', label:'Pick up a power-up', g:'ITEMS', pick:'powers' },
    { id:'collect_heart', label:'Pick up a heart container', g:'ITEMS' },
    { id:'collect_potion', label:'Drink a potion', g:'ITEMS' },
    { id:'collect_ammo', label:'Pick up ammo', g:'ITEMS' },
    { id:'collect_bombs', label:'Pick up bombs', g:'ITEMS' },
    { id:'collect_missiles', label:'Pick up a missile pack', g:'ITEMS' },
    { id:'collect_questitem', label:'Pick up a quest item', g:'ITEMS' },
    { id:'open_chest',  label:'Open a chest', g:'ITEMS' },
    { id:'dig_spot',    label:'Dig up a dig spot', g:'ITEMS' },
    { id:'open_door',   label:'Unlock a locked door', g:'WORLD' },
    { id:'break_barricade', label:'A barricade breaks', g:'WORLD' },
    { id:'open_missiledoor', label:'A missile door opens', g:'WORLD' },
    { id:'flip_switch', label:'A gate switch is flipped', g:'WORLD' },
    { id:'use_teleport',label:'Use a teleport pad', g:'WORLD' },
    { id:'use_save',    label:'Use a save station', g:'WORLD' },
    { id:'talk',        label:'Read a sign', g:'WORLD' },
    { id:'touch_entity',label:'Someone touches a thing \u25b8 pick it', g:'WORLD' },
    { id:'touch_tile',  label:'Someone steps on a tile \u25b8 pick it', g:'WORLD' },
    { id:'ball_vent',   label:'Someone rolls through a ball vent', g:'WORLD' },
    { id:'defeat_slime',label:'Defeat a slime', g:'COMBAT' },
    { id:'all_slimes',  label:'All enemies defeated', g:'COMBAT' },
    { id:'defeat_boss', label:'Defeat the boss', g:'COMBAT' },
    { id:'player_hurt', label:'Player is hurt', g:'COMBAT' },
    { id:'low_health',  label:'Player drops to 1 heart or less', g:'COMBAT' },
    { id:'quest_offer', label:'A quest is accepted', g:'QUESTS', pick:'quests' },
    { id:'quest_done',  label:'A quest is completed', g:'QUESTS', pick:'quests' },
    { id:'hero_ball_on',label:'The hero curls into ball form', g:'HERO' },
    { id:'hero_ball_off',label:'The hero leaves ball form', g:'HERO' },
    { id:'play_as_pet', label:'The player switches to the pet', g:'HERO' },
    { id:'play_as_hero',label:'The player switches back to the hero', g:'HERO' },
    { id:'pet_dig',     label:'The pet digs something up', g:'PET' },
    { id:'pet_pounce',  label:'The pet pounces on an enemy', g:'PET' },
    { id:'pet_heal',    label:'The pet heals the hero', g:'PET' },
    { id:'pet_recalled',label:'P2 is recalled to the hero', g:'PET' },
    { id:'pet_door',    label:'The pet slips through a pet door', g:'PET' },
    { id:'pet_far',     label:'P2 and the hero get separated', g:'PET' },
    { id:'pet_near',    label:'P2 and the hero reunite', g:'PET' }
  ];
"""

# The new THEN list. Old ids unchanged. arg:'pick' shows one drop-down filled from pick:.
LOGIC_ACTIONS = r"""  LOGIC_ACTIONS = [
    { id:'add_coins',  label:'Give coins',      arg:'num', g:'GIVE' },
    { id:'add_hearts', label:'Give hearts',     arg:'num', g:'GIVE' },
    { id:'add_max_hearts', label:'Give heart containers (max hearts)', arg:'num', g:'GIVE' },
    { id:'heal_full',  label:'Refill every heart', arg:'none', g:'GIVE' },
    { id:'add_keys',   label:'Give keys',       arg:'num', g:'GIVE' },
    { id:'add_ammo',   label:'Give ammo',       arg:'num', g:'GIVE' },
    { id:'add_missiles',label:'Give missiles',  arg:'num', g:'GIVE' },
    { id:'add_bombs',  label:'Give bombs',      arg:'num', g:'GIVE' },
    { id:'give_weapon',label:'Give a weapon',   arg:'pick', pick:'weapons', g:'GIVE' },
    { id:'take_weapon',label:'Take a weapon away', arg:'pick', pick:'weapons', g:'GIVE' },
    { id:'equip_weapon',label:'Equip a weapon (gives it too)', arg:'pick', pick:'weapons', g:'GIVE' },
    { id:'give_power', label:'Give a power-up', arg:'pick', pick:'powers', g:'GIVE' },
    { id:'take_power', label:'Take a power-up away', arg:'pick', pick:'powers', g:'GIVE' },
    { id:'give_gear',  label:'Give gear',       arg:'pick', pick:'gear', g:'GIVE' },
    { id:'give_card',  label:'Give a card (shows NEW CARD!)', arg:'pick', pick:'cards', g:'GIVE' },
    { id:'damage',     label:'Deal damage',     arg:'num', g:'GIVE' },
    { id:'invincible', label:'Make the hero invincible (seconds)', arg:'num', g:'GIVE' },
    { id:'message',    label:'Show message',    arg:'text', g:'STORY' },
    { id:'dialogue',   label:'Play dialogue',   arg:'dialogue', g:'STORY' },
    { id:'start_quest',label:'Start a quest',   arg:'pick', pick:'quests', g:'STORY' },
    { id:'complete_quest',label:'Complete a quest (gives its reward)', arg:'pick', pick:'quests', g:'STORY' },
    { id:'reset_quest',label:'Reset a quest',   arg:'pick', pick:'quests', g:'STORY' },
    { id:'win',        label:'Win the game',    arg:'ending', g:'STORY' },
    { id:'lose',       label:'Lose the game',   arg:'none', g:'STORY' },
    { id:'goto_room',  label:'Go to room',      arg:'room', g:'WORLD' },
    { id:'warp_to',    label:'Warp player to a thing', arg:'ent', g:'WORLD' },
    { id:'restart_room', label:'Restart this room', arg:'none', g:'WORLD' },
    { id:'open_gate',  label:'Open gates',       arg:'gatech', g:'WORLD' },
    { id:'close_gate', label:'Close gates',      arg:'gatech', g:'WORLD' },
    { id:'kill_enemies',label:'Defeat every enemy in this room', arg:'none', g:'WORLD' },
    { id:'save_game',  label:'Save the game right here', arg:'none', g:'WORLD' },
    { id:'play_sfx',   label:'Play sound',      arg:'sfx', g:'FX' },
    { id:'music_start',label:'Start the music', arg:'none', g:'FX' },
    { id:'music_stop', label:'Stop the music',  arg:'none', g:'FX' },
    { id:'shake',      label:'Shake the screen (strength)', arg:'num', g:'FX' },
    { id:'flash',      label:'Flash the screen', arg:'none', g:'FX' },
    { id:'open_menu',  label:'Open the pause menu', arg:'none', g:'FX' },
    { id:'wait',       label:'Wait, then continue', arg:'num', g:'FLOW' },
    { id:'start_timer',label:'Start / resume timer', arg:'timer', g:'FLOW' },
    { id:'pause_timer',label:'Pause timer',     arg:'timer', g:'FLOW' },
    { id:'reset_timer',label:'Reset timer',     arg:'timer', g:'FLOW' },
    { id:'add_time',   label:'Add time to timer', arg:'timernum', g:'FLOW' },
    { id:'change_var', label:'Change a variable', arg:'varnum', g:'FLOW' },
    { id:'set_flag',   label:'Set flag',        arg:'flag', g:'FLOW' },
    { id:'clear_flag', label:'Clear flag',      arg:'flagname', g:'FLOW' },
    { id:'log',        label:'Log to console',  arg:'text', g:'FLOW' },
    { id:'hero_ball',  label:'Put the hero in / out of ball form', arg:'onoff', g:'HERO & PET' },
    { id:'spawn_pet',  label:'Summon the pet',    arg:'none', g:'HERO & PET' },
    { id:'dismiss_pet',label:'Send the pet away',  arg:'none', g:'HERO & PET' },
    { id:'recall_pet', label:'Recall P2 to the hero', arg:'none', g:'HERO & PET' },
    { id:'play_as_pet',label:'Switch control to the pet', arg:'none', g:'HERO & PET' },
    { id:'play_as_hero',label:'Switch control back to the hero', arg:'none', g:'HERO & PET' }
  ];
"""

# New built-in readouts for the ADVANCED condition picker.
LOGIC_VARS_ADD = r"""    { id:'seconds',     label:'Seconds elapsed' },
    { id:'cards',       label:'Cards collected' },
    { id:'cards_total', label:'Cards in the game' },
    { id:'cards_left',  label:'Cards still to find' },
    { id:'kills',       label:'Enemies defeated' },
    { id:'hpMax',       label:'Max hearts' }"""

# Runtime + editor helpers for the new picks and actions (inserted before execAction).
HELPERS = r"""  // ---- Logic lists (build 150): picks, grouped options, and the new actions ----
  BS_GEAR_LIST = [['boots', 'Boots'], ['fins', 'Fins'], ['gauntlet', 'Gauntlet'], ['shield', 'Shield'], ['tunic', 'Tunic (+1 armour)']];
  bsLogicEvtPick(evt) { const d = this.LOGIC_EVENTS.find(e => e.id === evt); return (d && d.pick) || ''; }
  bsLogicPickOpts(kind) {
    // The things a pick drop-down can name. Generated from the game, so it never names a thing that's gone.
    let out = [];
    if (kind === 'weapons') out = Object.keys(this.WEAPONS || {}).map(k => ({ value: k, label: this.WEAPONS[k].name || k }));
    else if (kind === 'powers') out = this.REWARD_POWERS.map(p => ({ value: p[0], label: p[1] }));
    else if (kind === 'gear') out = this.BS_GEAR_LIST.map(p => ({ value: p[0], label: p[1] }));
    else if (kind === 'cards') out = (this.bsCards() || []).map(c => ({ value: c.id, label: c.name || 'Card' }));
    else if (kind === 'quests') out = this.bsQuestList().map(e => ({ value: e.q.id, label: this.bsQuestTitle(e.q) + ' \u00b7 ' + e.giver }));
    if (!out.length) out = [{ value: '', label: kind === 'cards' ? '(make a card in Sheets first)' : kind === 'quests' ? '(give an NPC a quest first)' : '(none yet)' }];
    return out;
  }
  bsLogicPickName(kind, v) {
    const o = this.bsLogicPickOpts(kind).find(x => x.value === v);
    return o && o.value ? o.label.split(' \u00b7 ')[0] : (v || '?');
  }
  bsLogicOpts(list) {
    // Drop-down entries labelled by group (GAME, ITEMS, WORLD ...) so a long list stays scannable.
    return list.map(x => ({ value: x.id, label: (x.g ? x.g + ' \u25b8 ' : '') + x.label }));
  }
  bsLateEvent(evt, ctx) {
    // Fire after the pickup code finishes, so a rule sees the new weapon / power / count.
    queueMicrotask(() => { if (this._playing) this.fireEvent(evt, ctx || undefined); });
  }
  bsEventChain(evt) {
    // Triggers that follow from other triggers.
    if (!this._playing) return;
    if (evt === 'player_hurt' && (this.hp || 0) > 0 && (this.hp || 0) <= 1) this.fireEvent('low_health');
    if (evt === 'collect_card') {
      const tot = this.bsCardsTotal();
      if (tot > 0 && Number(this.getVar('cards_left')) === 0 && !this._bsAllCardsFired) { this._bsAllCardsFired = true; this.fireEvent('all_cards'); }
    }
  }
  bsLogicQuest(id, mode) {
    // start / done / reset a quest by id - the same steps talking to its giver takes.
    const e = this.bsQuestList().find(x => x.q.id === id);
    if (!e) { this.log('\u26a0 Logic: no quest "' + (id || '?') + '" in this game.', '#ff9d5c'); return; }
    const q = e.q, title = this.bsQuestTitle(q), ph = this.questPhase(q);
    if (mode === 'start') {
      if (ph !== 0) return;
      this.setVar(this.qv(q), 1, 'set');
      this.setVar(this.qv(q, '_base'), Number(this.getVar((q.need || {}).bind)) || 0, 'set');
      this.log('Quest started: ' + title, '#f8d66d');
      this.fireEvent('quest_offer', { questId: q.id });
    } else if (mode === 'done') {
      if (ph === 2) return;
      this.giveQuestReward(q.reward);
      this.setVar(this.qv(q, '_done'), 1, 'add');
      this.setVar(this.qv(q), q.repeatable ? 0 : 2, 'set');
      this.sfx('win');
      this.log('Quest complete: ' + title + ' \u2714', '#59e391');
      this.fireEvent('quest_done', { questId: q.id });
    } else {
      this.setVar(this.qv(q), 0, 'set'); this.setVar(this.qv(q, '_done'), 0, 'set');
      this.log('Quest reset: ' + title, '#8a8fac');
    }
    this.updateHud(); this.forceUpdate();
  }
  bsLogicCard(id) {
    // Hand the player a card (placed on a map or not) and show the NEW CARD! reveal.
    const card = this.bsCardById(id);
    if (!card) { this.log('\u26a0 Logic: no card "' + (id || '?') + '" in this game.', '#ff9d5c'); return; }
    if (this.bsCardsGotIds().has(id)) return;
    this._collected = this._collected || {};
    this._collected['card.' + id] = true;
    (this.runCards || []).forEach((cd, i) => { if (cd.cardId === id && !cd.got) { cd.got = true; const el = this.cardEls && this.cardEls[i]; if (el) el.style.display = 'none'; } });
    this.sfx('chest');
    this.log('New card: ' + (card.name || 'card') + ' \u2756 ' + this.bsCardsGotIds().size + ' / ' + this.bsCardsTotal(), '#e7c6ff');
    this.keys && this.keys.clear && this.keys.clear();
    this._bsRevealAt = performance.now();
    this.setState({ bsCardReveal: card.id, bsCardFlip: false });
    if (this._bsRevealKh) window.removeEventListener('keydown', this._bsRevealKh, true);
    this._bsRevealKh = ev => { if (performance.now() < (this._bsRevealAt || 0) + 350) return; ev.preventDefault(); ev.stopPropagation(); this.bsCardRevealClose(); };
    window.addEventListener('keydown', this._bsRevealKh, true);
    this.updateHud && this.updateHud();
    this.fireEvent('collect_card', { pick: id });
  }
  bsLogicFx(kind, n) {
    // Screen shake / flash on the play viewport (Web Animations, so nothing has to re-render).
    const el = this._bsShakeEl;
    if (!el || !el.animate) return false;
    if (kind === 'flash') { el.animate([{ filter: 'brightness(2.6)' }, { filter: 'brightness(1)' }], { duration: 380, easing: 'ease-out' }); return true; }
    const a = Math.max(1, Math.min(20, Number(n) || 4)) * 1.6, f = [];
    for (let i = 0; i < 9; i++) f.push({ transform: i === 8 ? 'translate(0,0)' : 'translate(' + ((Math.random() * 2 - 1) * a).toFixed(1) + 'px,' + ((Math.random() * 2 - 1) * a).toFixed(1) + 'px)' });
    el.animate(f, { duration: 420, easing: 'linear' });
    return true;
  }
  bsLogicAction(a) {
    // The build 150 actions. Returns false when the action is not one of these.
    const v = a.val;
    switch (a.do) {
      case 'add_max_hearts': this._maxHp = Math.max(1, (this._maxHp || 3) + (Number(v) || 0)); this.hp = Math.min(this._maxHp, Math.max(this.hp || 0, (this.hp || 0) + Math.max(0, Number(v) || 0))); this.updateHud(); return true;
      case 'heal_full': this.hp = this._maxHp || 3; this.updateHud(); return true;
      case 'invincible': this._invulnUntil = performance.now() + Math.max(0, Number(v) || 0) * 1000; return true;
      case 'give_weapon': case 'equip_weapon': {
        if (!v || !this.WEAPONS[v]) return true;
        this.runWeapons = this.runWeapons || [this.state.weaponId || 'sword'];
        if (this.runWeapons.indexOf(v) < 0) this.runWeapons.push(v);
        if (a.do === 'equip_weapon') this.setState({ weaponId: v }, () => this.updateHud());
        this.log((a.do === 'equip_weapon' ? 'Weapon \u2192 ' : 'Got the ') + (this.WEAPONS[v].name || v) + ' \u2694', this.WEAPONS[v].accent || '#cfe3ff');
        this.updateHud(); return true;
      }
      case 'take_weapon': {
        this.runWeapons = (this.runWeapons || []).filter(w => w !== v);
        if (!this.runWeapons.length) this.runWeapons = ['fists'];
        if (this.state.weaponId === v) this.setState({ weaponId: this.runWeapons[0] }, () => this.updateHud());
        this.updateHud(); return true;
      }
      case 'give_power': if (v) { this._runAbilities = Object.assign({}, this._runAbilities, { [v]: true }); this.updateHud(); } return true;
      case 'take_power': { const ab = Object.assign({}, this._runAbilities); delete ab[v]; this._runAbilities = ab; if (v === 'morph' && this._morph && this.player && !this.collides(this.player.px, this.player.py, true)) this._morph = false; this.updateHud(); return true; }
      case 'give_gear': if (v) this.giveQuestReward({ kind: 'gear', value: v, amount: 1 }); return true;
      case 'give_card': this.bsLogicCard(v); return true;
      case 'start_quest': this.bsLogicQuest(v, 'start'); return true;
      case 'complete_quest': this.bsLogicQuest(v, 'done'); return true;
      case 'reset_quest': this.bsLogicQuest(v, 'reset'); return true;
      case 'kill_enemies': { const now = performance.now(); (this.runEnemies || []).forEach((en, i) => { if (en && !en.dead && !en.boss) this.damageEnemy(i, 9999, now, null); }); return true; }
      case 'save_game': {
        if (!this.player) return true;
        const st = { cx: Math.round(this.player.px / 32), cy: Math.round(this.player.py / 32) };
        this._checkpoint = st; this.writeGameSave(st); this.sfx('win');
        this.log('\u271a GAME SAVED by a rule.', '#59e391'); return true;
      }
      case 'music_start': {
        const song = this.state.musSong || [], bank = this.state.musBank || [];
        if (song.some(x => x != null && bank[x])) this.songPlay(); else if (this._musHasAny()) this.musicPlay();
        return true;
      }
      case 'music_stop': this.musicStop(); return true;
      case 'shake': this.bsLogicFx('shake', v); return true;
      case 'flash': this.bsLogicFx('flash'); return true;
      case 'open_menu': if (this.state.running && !this.state.paused) this.togglePause(); return true;
      case 'play_as_pet': if (!this._bsDog) this.bsToggleDog(); return true;
      case 'play_as_hero': if (this._bsDog) this.bsToggleDog(); return true;
      default: return false;
    }
  }
  execAction(a, ruleName) {"""

# REQUIRES menu additions (inserted after the ball-form entries).
REQ_ADD = r"""    add('hero.ball', '<', 0, 'the hero is NOT in ball form');
    add('pet.control', '==', 0, 'playing as the pet');
    add('pet.control', '<', 0, 'playing as the hero');
    add('cards', '>=', 1, 'Cards collected \u2265 \u2026');
    add('cards_left', '==', 0, 'every card is collected');
    add('hpMax', '>=', 1, 'Max hearts \u2265 \u2026');
    add('kills', '>=', 1, 'Enemies defeated \u2265 \u2026');
    (this.bsCards() || []).forEach(c => { add('card.' + c.id, '==', 0, 'has the card ' + (c.name || 'Card')); add('card.' + c.id, '<', 0, 'missing the card ' + (c.name || 'Card')); });
    this.bsQuestList().forEach(e => { const t = this.bsQuestTitle(e.q);
      add('qactive.' + e.q.id, '==', 0, 'quest "' + t + '" is active');
      add('qdone.' + e.q.id, '==', 0, 'quest "' + t + '" is done');
      add('qnew.' + e.q.id, '==', 0, 'quest "' + t + '" not started yet'); });
    this.BS_GEAR_LIST.forEach(g => add('gear.' + g[0], '>=', 0, 'has the ' + g[1].split(' (')[0]));"""

# getVar namespaces for the new checks.
GETVAR_ADD = r"""    if (name === 'hero.ball') return this._morph ? 1 : 0;
    if (name === 'pet.control') return this._bsDog ? 1 : 0;
    if (name.indexOf('card.') === 0) return this.bsCardsGotIds().has(name.slice(5)) ? 1 : 0;
    if (name.indexOf('gear.') === 0) { const g = ((this.state || {}).gear || {})[name.slice(5)]; return g === true ? 1 : (Number(g) || 0); }
    if (/^q(active|done|new)\./.test(name)) {
      const id = name.slice(name.indexOf('.') + 1), e = this.bsQuestList().find(x => x.q.id === id);
      if (!e) return 0;
      if (name[1] === 'a') return this.questPhase(e.q) === 1 ? 1 : 0;
      if (name[1] === 'd') return (this.questDone(e.q) > 0 || this.questPhase(e.q) === 2) ? 1 : 0;
      return (this.questPhase(e.q) === 0 && !this.questDone(e.q)) ? 1 : 0;
    }"""

# varLabel for the new namespaces.
VARLABEL_ADD = r"""    if (name === 'hero.ball') return 'hero in ball form';
    if (name === 'pet.control') return 'playing as the pet';
    if (name.indexOf('card.') === 0) return 'has card ' + this.bsLogicPickName('cards', name.slice(5));
    if (name.indexOf('gear.') === 0) return 'has ' + name.slice(5);
    if (/^q(active|done|new)\./.test(name)) { const id = name.slice(name.indexOf('.') + 1); return 'quest ' + this.bsLogicPickName('quests', id) + (name[1] === 'a' ? ' active' : name[1] === 'd' ? ' done' : ' not started'); }"""

# WHEN second picker (ANY or one exact card / weapon / power-up / quest).
EVT_PICK_MARKUP = """<sc-if value="{{ showEvtPick }}" hint-placeholder-val="{{ false }}">
                          <div style="margin-top:7px">
                            <div title="Leave it on ANY and the rule fires for every one. Pick one and it only fires for that exact one." style="font-size:8px;letter-spacing:1px;color:#7a7f9c;margin-bottom:5px">{{ evtPickLabel }}</div>
                            <sc-raw-select value="{{ curEvtPickVal }}" onchange="{{ onSetEvtPick }}" style="width:100%;padding:7px 9px;border:1px solid #23492e;border-radius:4px;background:#151a30;color:#e7c6ff;font-size:10px;font-family:inherit;cursor:pointer">
                              <sc-for list="{{ evtPickOptions }}" as="o" hint-placeholder-count="3"><option value="{{ o.value }}" style="background:#151a30">{{ o.label }}</option></sc-for>
                            </sc-raw-select>
                          </div>
                        </sc-if>
                        <sc-if value="{{ showWhoBox }}\""""

# THEN pick drop-down (one per action row).
ACT_PICK_MARKUP = """<sc-if value="{{ a.isPick }}" hint-placeholder-val="{{ false }}">
                              <sc-raw-select value="{{ a.pickVal }}" onchange="{{ a.onPick }}" style="flex:1;min-width:0;padding:6px 5px;border:1px solid #4a2f63;border-radius:3px;background:#151a30;color:#e7c6ff;font-size:10px;font-family:inherit;cursor:pointer">
                                <sc-for list="{{ a.pickOpts }}" as="o" hint-placeholder-count="3"><option value="{{ o.value }}" style="background:#151a30">{{ o.label }}</option></sc-for>
                              </sc-raw-select>
                            </sc-if>
                            <sc-if value="{{ a.isEnt }}\""""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    # --- event hooks: every pickup, doors, pause, pet switching ---
    ("p.got = true; this.sfx('chest'); this.markCollected('pickup', p.cx, p.cy);",
     "p.got = true; this.sfx('chest'); this.markCollected('pickup', p.cx, p.cy); this.bsLateEvent(p.kind === 'weapon' ? 'collect_weapon' : 'collect_item', p.kind === 'weapon' ? { pick: p.weapon } : null);"),
    ("this.markCollected('bomb', b.cx, b.cy);", "this.markCollected('bomb', b.cx, b.cy); this.bsLateEvent('collect_bombs');"),
    ("this.markCollected('ammo', a.cx, a.cy);", "this.markCollected('ammo', a.cx, a.cy); this.bsLateEvent('collect_ammo');"),
    ("this.markCollected('missilepack', mp.cx, mp.cy);", "this.markCollected('missilepack', mp.cx, mp.cy); this.bsLateEvent('collect_missiles');"),
    ("pu.got = true; this.markCollected('powerup', pu.cx, pu.cy);", "pu.got = true; this.markCollected('powerup', pu.cx, pu.cy); this.bsLateEvent('collect_powerup', { pick: pu.power });"),
    ("this.markCollected('heart', h.cx, h.cy);", "this.markCollected('heart', h.cx, h.cy); this.bsLateEvent('collect_heart');"),
    ("this.markCollected('potion', p.cx, p.cy);", "this.markCollected('potion', p.cx, p.cy); this.bsLateEvent('collect_potion');"),
    ("this.markCollected('questitem', qi.cx, qi.cy);", "this.markCollected('questitem', qi.cx, qi.cy); this.bsLateEvent('collect_questitem');"),
    ("          this.markCollected('door', dr.cx, dr.cy);", "          this.markCollected('door', dr.cx, dr.cy); this.bsLateEvent('open_door');"),
    ("      this.fireEvent('collect_card');", "      this.fireEvent('collect_card', { pick: cd.cardId });"),
    ("    this.setState({ paused: p, menuIndex: 0 });", "    this.setState({ paused: p, menuIndex: 0 });\n    this.bsLateEvent(p ? 'game_paused' : 'game_resumed');"),
    ("      this._bsDog = false;\n      this.log('Back to the hero', '#a9713f');",
     "      this._bsDog = false;\n      this.log('Back to the hero', '#a9713f');\n      this.bsLateEvent('play_as_hero');"),
    ("    this._bsDog = true;\n", "    this._bsDog = true;\n    this.bsLateEvent('play_as_pet');\n"),
    ("    try { this.fireEventInner(evt, ctx); } finally { this._evtDepth--; }\n  }",
     "    try { this.fireEventInner(evt, ctx); } finally { this._evtDepth--; }\n    this.bsEventChain(evt);\n  }"),
    # --- WHEN pick filter, label, and reset on trigger change ---
    ("      if (evt === 'var_changed') { if (r.varName && (!ctx || ctx.varName !== r.varName)) continue; }",
     "      if (evt === 'var_changed') { if (r.varName && (!ctx || ctx.varName !== r.varName)) continue; }\n"
     "      if (r.pick && this.bsLogicEvtPick(evt)) { const pv = ctx && (ctx.pick != null ? ctx.pick : ctx.questId); if (pv !== r.pick) continue; }"),
    ("    const need = this.reqLabel(r);\n    const reqCond = this.reqOf(r);",
     "    if (r.pick && this.bsLogicEvtPick(r.when)) when += ' (' + this.bsLogicPickName(this.bsLogicEvtPick(r.when), r.pick) + ')';\n"
     "    const need = this.reqLabel(r);\n    const reqCond = this.reqOf(r);"),
    ("      c.when = ev;\n", "      c.when = ev;\n      delete c.pick;\n"),
    # --- cards handed out by Logic count as collected ---
    ("    const keys = Object.keys(C).filter(k => C[k] && /:card$/.test(k));",
     "    Object.keys(C).forEach(k => { if (C[k] && k.indexOf('card.') === 0) out.add(k.slice(5)); });\n"
     "    const keys = Object.keys(C).filter(k => C[k] && /:card$/.test(k));"),
    # --- new readouts ---
    ("      case 'cards': return this.bsCardsGotIds().size;",
     "      case 'cards': return this.bsCardsGotIds().size;\n"
     "      case 'cards_total': return this.bsCardsTotal();\n"
     "      case 'cards_left': { const got = this.bsCardsGotIds(); return [...new Set(this.bsCardsPlaced().map(p => p.cardId).filter(Boolean))].filter(id => !got.has(id)).length; }"),
    ("    if (name === 'hero.ball') return this._morph ? 1 : 0;\n    if (name.indexOf('timer.') === 0)", GETVAR_ADD + "\n    if (name.indexOf('timer.') === 0)"),
    ("    if (name === 'hero.ball') return 'hero in ball form';", VARLABEL_ADD),
    ("    { id:'seconds',     label:'Seconds elapsed' }", LOGIC_VARS_ADD),
    ("    add('hero.ball', '<', 0, 'the hero is NOT in ball form');", REQ_ADD),
    # --- actions: run the new ones, describe pick actions, default pick values ---
    ("  execAction(a, ruleName) {\n      switch (a.do) {", HELPERS + "\n      if (this.bsLogicAction(a)) return;\n      switch (a.do) {"),
    ("    if (a.do === 'lose') return def.label;",
     "    if (a.do === 'lose') return def.label;\n"
     "    if (def.arg === 'pick') return def.label + ' \\u00b7 ' + this.bsLogicPickName(def.pick, a.val);\n"
     "    if (def.arg === 'none') return def.label;"),
    ("        else if (def.arg === 'onoff') next.val = '1';",
     "        else if (def.arg === 'onoff') next.val = '1';\n"
     "        else if (def.arg === 'pick') next.val = (this.bsLogicPickOpts(def.pick)[0] || {}).value || '';"),
    ("          isVarNum: def.arg === 'varnum', isGate: def.arg === 'gatech', isEnt: def.arg === 'ent', isOnOff: def.arg === 'onoff', isEnding: def.arg === 'ending',",
     "          isVarNum: def.arg === 'varnum', isGate: def.arg === 'gatech', isEnt: def.arg === 'ent', isOnOff: def.arg === 'onoff', isEnding: def.arg === 'ending',\n"
     "          isPick: def.arg === 'pick', pickOpts: def.arg === 'pick' ? this.bsLogicPickOpts(def.pick) : [], pickVal: a.val == null ? '' : String(a.val), onPick: (e) => this.updateAct(i, 'val', e.target.value),"),
    # --- grouped drop-downs ---
    ("    const whenOptions = this.LOGIC_EVENTS.map(e => ({ value: e.id, label: e.label }));",
     "    const whenOptions = this.bsLogicOpts(this.LOGIC_EVENTS);"),
    ("    const actOptions = this.LOGIC_ACTIONS.map(a => ({ value: a.id, label: a.label }));",
     "    const actOptions = this.bsLogicOpts(this.LOGIC_ACTIONS);"),
    # --- WHEN pick props ---
    ("      showBossPick: !!curRule && curRule.when === 'defeat_boss',",
     "      showEvtPick: !!curRule && !!this.bsLogicEvtPick(curRule.when),\n"
     "      evtPickLabel: ({ cards: 'WHICH CARD', weapons: 'WHICH WEAPON', powers: 'WHICH POWER-UP', quests: 'WHICH QUEST' })[curRule ? this.bsLogicEvtPick(curRule.when) : ''] || 'WHICH ONE',\n"
     "      evtPickOptions: curRule && this.bsLogicEvtPick(curRule.when) ? [{ value: '', label: 'ANY' }].concat(this.bsLogicPickOpts(this.bsLogicEvtPick(curRule.when)).filter(o => o.value)) : [],\n"
     "      curEvtPickVal: (curRule && curRule.pick) || '',\n"
     "      onSetEvtPick: (e) => this.setRuleField('pick', e.target.value),\n"
     "      showBossPick: !!curRule && curRule.when === 'defeat_boss',"),
    # --- play viewport ref for shake / flash (static board and the following camera) ---
    ("      const outer = React.createElement('div', { style: { position: 'relative', lineHeight: 0, width: (bw * scale) + 'px'",
     "      const outer = React.createElement('div', { ref: (el) => { if (el) this._bsShakeEl = el; }, style: { position: 'relative', lineHeight: 0, width: (bw * scale) + 'px'"),
    ("    const outerF = React.createElement('div', { style: { position: 'relative', overflow: 'hidden',",
     "    const outerF = React.createElement('div', { ref: (el) => { if (el) this._bsShakeEl = el; }, style: { position: 'relative', overflow: 'hidden',"),
    # --- the "every card" trigger fires once per run ---
    ("    this._kills = 0;\n", "    this._kills = 0;\n    this._bsAllCardsFired = false;\n"),
    # --- pet wording in the old summon / dismiss logs ---
    ("this.log('The dog is summoned', '#a9713f');", "this.log((this.state.petName || 'The pet') + ' is summoned', '#a9713f');"),
    ("this.log('The dog heads off', '#a9713f');", "this.log((this.state.petName || 'The pet') + ' heads off', '#a9713f');"),
    # --- markup: the two new pickers ---
    ('<sc-if value="{{ showWhoBox }}"', EVT_PICK_MARKUP),
    ('<sc-if value="{{ a.isEnt }}"', ACT_PICK_MARKUP),
]

# Self-test checks (window.bloomHudTest()).
SELF_TEST = r"""      // Logic lists (2.10.42): grouped lists, every action handled, picks, new checks.
      {
        const evIds = this.LOGIC_EVENTS.map(e => e.id), acIds = this.LOGIC_ACTIONS.map(a => a.id);
        ok('logic lists: new triggers and actions are listed, ids unique, every entry grouped',
          ['collect_card', 'all_cards', 'collect_weapon', 'collect_powerup', 'quest_offer', 'quest_done', 'open_door', 'low_health', 'pet_heal', 'game_paused', 'play_as_pet'].every(x => evIds.indexOf(x) >= 0)
          && ['give_weapon', 'take_weapon', 'give_power', 'give_card', 'start_quest', 'complete_quest', 'shake', 'flash', 'open_menu', 'save_game', 'kill_enemies', 'music_stop', 'play_as_pet'].every(x => acIds.indexOf(x) >= 0)
          && new Set(evIds).size === evIds.length && new Set(acIds).size === acIds.length
          && this.LOGIC_EVENTS.every(e => e.g) && this.LOGIC_ACTIONS.every(a => a.g)
          && this.bsLogicOpts(this.LOGIC_EVENTS)[0].label === 'GAME \u25b8 Game starts', [evIds.length, acIds.length]);
        const keep = { rw: this.runWeapons, ab: this._runAbilities, hp: this.hp, mx: this._maxHp, inv: this._invulnUntil, hud: this.updateHud, log: this.log };
        this.updateHud = () => {}; this.log = () => {};
        this.runWeapons = ['sword']; this._runAbilities = {}; this.hp = 1; this._maxHp = 3;
        this.bsLogicAction({ do: 'give_weapon', val: 'bow' }); this.bsLogicAction({ do: 'give_power', val: 'morph' });
        this.bsLogicAction({ do: 'add_max_hearts', val: 2 }); this.bsLogicAction({ do: 'heal_full' });
        const gave = this.runWeapons.indexOf('bow') >= 0 && this.getVar('weapon.bow') === 1 && this.getVar('power.morph') === 1 && this._maxHp === 5 && this.hp === 5;
        this.bsLogicAction({ do: 'take_weapon', val: 'bow' }); this.bsLogicAction({ do: 'take_power', val: 'morph' });
        const took = this.getVar('weapon.bow') === 0 && this.getVar('power.morph') === 0;
        const handled = this.LOGIC_ACTIONS.filter(a => ['shake', 'flash', 'open_menu', 'save_game', 'kill_enemies', 'music_start', 'music_stop', 'play_as_pet', 'play_as_hero', 'invincible', 'give_gear', 'give_card', 'start_quest', 'complete_quest', 'reset_quest', 'equip_weapon', 'add_max_hearts', 'heal_full', 'give_weapon', 'take_weapon', 'give_power', 'take_power'].indexOf(a.id) >= 0).length === 22;
        ok('logic actions: give / take weapon + power-up, max hearts, full heal', gave && took && handled, [gave, took, handled, this.runWeapons, this._maxHp, this.hp]);
        Object.assign(this, { runWeapons: keep.rw, _runAbilities: keep.ab, hp: keep.hp, _maxHp: keep.mx, _invulnUntil: keep.inv, updateHud: keep.hud, log: keep.log });
        const r = { when: 'collect_weapon', pick: 'bow', ifs: [], then: [{ do: 'give_weapon', val: 'spear' }, { do: 'shake', val: 5 }] };
        const reqVals = this.reqOptions().map(o => o.value);
        ok('logic picks: weapon pick shows in the sentence, pick lists fill, new REQUIRES entries',
          /Pick up a weapon \(Bow\)/.test(this.describeRule(r)) && /Give a weapon \u00b7 Spear/.test(this.describeRule(r))
          && this.bsLogicEvtPick('quest_done') === 'quests' && this.bsLogicPickOpts('weapons').length >= 8 && this.bsLogicPickOpts('powers').length === 4
          && reqVals.indexOf('cards_left|==|0') >= 0 && reqVals.indexOf('pet.control|==|0') >= 0 && reqVals.indexOf('gear.boots|>=|0') >= 0, [this.describeRule(r)]);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.42', color: '#f8d66d', rows: [
          ['Logic: new WHEN triggers', 'Pick up a weapon / power-up / heart / potion / ammo / bombs / missiles / quest item / gear, collect a card, every card collected, unlock a door, quest accepted / completed, pause / resume, drop to 1 heart, the pet heals you, switch to / from the pet.'],
          ['Logic: WHICH ONE', 'Card, weapon, power-up and quest triggers have a second picker: ANY, or one exact thing.'],
          ['Logic: new THEN actions', 'Give / take / equip weapons, give / take power-ups, give gear, give a card, max hearts, full heal, invincible, start / complete / reset a quest, defeat every enemy, save the game, open the pause menu, shake or flash the screen, start / stop music, switch control to the pet or hero.'],
          ['Logic: new REQUIRES', 'Cards collected, every card, has / missing a card, max hearts, enemies defeated, quest active / done / not started, has a gear piece, playing as the pet or the hero.'],
          ['Grouped lists', 'Both drop-downs are grouped (GAME, ITEMS, WORLD, COMBAT, QUESTS, HERO, PET / GIVE, STORY, WORLD, FX, FLOW) so the long lists stay findable.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def replace_block(text, start_marker, new_block):
    """Swap a whole '  NAME = [ ... ];' list (start marker up to its closing '  ];' line) for a new one."""
    start = text.index(start_marker)            # where the old list begins
    end = text.index("\n  ];\n", start) + len("\n  ];\n")  # just past its closing line
    if text.count(start_marker) != 1:
        raise ValueError("list marker not unique: " + start_marker)
    return text[:start] + new_block + text[end:]


def patch_app(app):
    """All build 150 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # The two lists are rewritten whole (grouped, with the new entries).
    app = replace_block(app, "  LOGIC_EVENTS = [\n", LOGIC_EVENTS)
    app = replace_block(app, "  LOGIC_ACTIONS = [\n", LOGIC_ACTIONS)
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.41'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.41'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 149 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 150 bundle")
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
