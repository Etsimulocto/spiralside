"""Patch the spiralside.com BloomStudio bundle from build 187 to build 188: the manual splits into MANUAL and UPDATES.

  Before: one very long page - 72 WHAT'S NEW entries stacked on top of a guide written around v2.4
  that never learned about wands, the Pet Builder, the title screen designer, the pause menu editor,
  door keys, one-way teleports, block switches and more (and still called the dog invincible).

  Now:
  * Two tabs in the manual header: MANUAL (the guide) and UPDATES (every WHAT'S NEW, newest first,
    titled by version). bsManualPick filters the one list, so future builds keep prepending their
    WHAT'S NEW entry exactly as before and it lands on UPDATES.
  * MANUAL has a CONTENTS bar - click a section to jump to it.
  * The guide is rewritten from what the engine does today: 23 sections - getting started, the 13
    tools, controls, sprites, tiles, map & rooms, every entity, hero/weapons/wands, enemies & bosses,
    pet, story, logic, world map, music, skins, title/pause/HUD, first-person, saving & sharing,
    settings, troubleshooting.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build188_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.79", "2.10.80"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "187", "188"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Where the old guide block starts and ends inside manualSections, and the v2.4 entry inside it.
GUIDE_START = "        { title: 'IF SOMETHING GOES WRONG'"
GUIDE_END = "      ]).map(sec => ({ title: sec.title, rows: sec.rows.map(([k, v]) => ({ k: k, v: v })), headStyle:"
V24_START = "        { title: 'WHAT\\u2019S NEW \\u00b7 v2.4'"
GETTING_STARTED = "        { title: 'GETTING STARTED'"

# The rewritten guide (generated from plain text; non-ASCII kept as \u escapes).
NEW_GUIDE = r"""        { title: 'GETTING STARTED', color: '#59e391', rows: [
          ['The 13 tools', 'The rail on the left: PROJECT, SPRITE, TILES, MAP, ACTOR, DIALOGUE, LOGIC, MUSIC, RUN, SETTINGS, ASSETS, EXPORT, MENU. THE TOOLS below says what each one is for.'],
          ['Paint a room', 'MAP tool: pick a tile or entity brush in the inspector on the right, then click or drag across the grid. Right-click erases.'],
          ['Viewport', '\uff0b / \u2212 zoom, \u2725 drag-to-pan, \u2316 RECENTER (top-right). On touch: pinch to zoom, two-finger drag to pan.'],
          ['RUN', 'Play-test instantly. ESC or the \u25a0 button stops. RUN always starts a fresh game at the start room\u2019s Spawn flag; the console says where play started.'],
          ['Rooms', 'MAP inspector \u203a ROOM: \u25c0 \u25b6 switch rooms, + ADD ROOM. Doors and teleports link them; the WORLD MAP tab shows how they connect.'],
          ['Room modes', 'Each room is TOP-DOWN (8-way), SIDESCROLL (gravity + jump) or FIRST-PERSON (Doom-style corridors). Mix them freely \u2014 doors carry you between modes.'],
          ['Keep your work', 'Everything autosaves to this browser. SAVE into a FILE for a named copy, and BACKUP \xb7 .BLOOM.JSON often. See SAVING & SHARING.'],
          ['Hover for help', 'Most inspector sections have a ? badge \u2014 hover it for the full explanation.'],
          ['What changed?', 'The UPDATES tab at the top lists every change to BloomStudio, newest first.']
        ] },
        { title: 'THE TOOLS', color: '#d85cff', rows: [
          ['Project', 'Your game\u2019s home: GAME IDENTITY (name, author, genre, description, cover, icon, store-card preview), HOW THE GAME STARTS (start room, difficulty, hearts, weapon, gear, abilities, ammo, sidekick, variables), a RELEASE CHECKLIST, notes, to-do, version history, and the FILES.'],
          ['Sprite', 'Pixel-art editor: frames, poses, the Sprite Builder, and the sprite library shelves. See SPRITES & ANIMATION.'],
          ['Tiles', 'Paint the art and base colour of every tile and decor piece. See TILES.'],
          ['Map', 'Paint tiles, place entities, and set each room\u2019s mode, speed, camera, background and overlay. The WORLD MAP tab links rooms.'],
          ['Actor', 'The Player (stats, weapons, Wand Builder), enemies, NPCs, bosses and your pet (Pet Builder). CHARACTER SHEETS & CARDS live here too.'],
          ['Dialogue', 'What signs and NPCs say: portraits, backdrops, typing, voice blips and box styles. E advances lines.'],
          ['Logic', 'Rules: WHEN something happens \u2192 REQUIRES (optional checks) \u2192 THEN do something. See LOGIC.'],
          ['Music', 'Chiptune sequencer, tune bank, song arranger, SFX designer and FX rack. See MUSIC & SFX.'],
          ['Run', 'Play-test the game. Its inspector holds the TITLE SCREEN DESIGNER and END CREDITS.'],
          ['Settings', 'Side tabs: DISPLAY, TOUCH, GAMEPLAY, AUDIO, BINDINGS, SAVE \xb7 DATA. See SETTINGS.'],
          ['Assets', 'Everything your game uses \u2014 click any asset to jump to its editor.'],
          ['Export', 'Export / import .bloom.json, and the GAME REPORT: file size, every room with its doors and keys, and CHECKS for broken links, unreachable rooms, dead ends, missing keys and no ending.'],
          ['Menu', 'Design the pause menu: buttons, panels (map, equipment, stats, quests, cards), layout, size and style, with a live preview.']
        ] },
        { title: 'CONTROLS \xb7 KEYBOARD', color: '#78a9ff', rows: [
          ['Move', 'WASD or Arrow keys'],
          ['Sprint', 'Shift'],
          ['Attack', 'Space / F / J \u2014 or LEFT CLICK: a \u2295 crosshair follows the mouse and shots aim straight at it (360\xb0, all modes). When the pet is out, J belongs to the pet, so attack with Space, F or the mouse.'],
          ['Switch weapon', '1\u20139 pick a collected weapon or wand slot. On touch, tap the \u2694 chip in the HUD.'],
          ['Bomb', 'B'],
          ['Interact', 'E \u2014 talk, open chests, open doors, go through doors. An \u24d4 prompt pops up when something\u2019s in reach; clicking or tapping the prompt works too. Attack never opens anything.'],
          ['Side-scroll', 'Space / Z jump (again mid-air = Space Jump) \xb7 C morph ball \xb7 G missile \xb7 Up / Down on a ladder to climb'],
          ['Pet \xb7 2nd player', 'The pet plays on the same keyboard: I J K L move \xb7 O jump \xb7 U attack & dig \xb7 ; sprint \xb7 . call it back to the hero.'],
          ['Pause', 'Esc or P \u2014 the pause menu (map, equipment, RESUME, RESPAWN\u2026). Quit & Restart ask you to press again, so a stray Esc can never throw away a run.'],
          ['Typing', 'Keys typed into any inspector text box go to the text, never to the game.']
        ] },
        { title: 'CONTROLS \xb7 GAMEPAD', color: '#f8d66d', rows: [
          ['Player slots', 'Pads are auto-detected & numbered as they connect \u2014 Gamepad 1 = PLAYER, Gamepad 2 = SIDEKICK (watch the console).'],
          ['Move', 'Left stick / D-pad'],
          ['Attack', 'A / R2'],
          ['Interact', 'X \u2014 talk, open chests, open doors (watch for the \u24d4 prompt)'],
          ['Aim', 'Right stick = free 360\xb0 aim in every mode \u2014 shots and the hookshot follow it'],
          ['Switch weapon', 'L1 / R1 cycle collected weapons and wands'],
          ['Hookshot', 'R2 fires it directly \u2014 the chain flies along the right stick, or your facing if the stick is centered'],
          ['Sprint', 'L2 / L3'],
          ['Bomb', 'B'],
          ['Pause / Start', 'Start'],
          ['Player 2 (pet)', 'Plug in a 2nd pad \u2014 the sidekick auto-joins. SELECT on pad 2 calls it back to the hero.']
        ] },
        { title: 'CONTROLS \xb7 TOUCH', color: '#59e391', rows: [
          ['Two thumbs', 'Left thumb moves (d-pad, stick or floating sticks) \xb7 right thumb acts.'],
          ['Auto-run', 'Touch movement always runs at sprint speed \u2014 no sprint button needed.'],
          ['ATK', 'Tap = fire in your facing direction \xb7 hold & DRAG = aim the shot in any direction. Works with every weapon, hookshot included.'],
          ['ITEM', 'One button for tools \u2014 \u2738 bomb, \u25c8 missile, \u25cf morph ball. The \u21c4 chip above it switches tools; tools you don\u2019t own never appear.'],
          ['JUMP', 'Side-scroll rooms get a dedicated JUMP button \u2014 ATK stays attack.'],
          ['Interact', 'The \u24d4 prompt pops up over anything in reach \u2014 the prompt IS the button, just tap it.'],
          ['Weapons', 'Tap the \u2694 chip in the HUD to cycle collected weapons.'],
          ['Layout', 'Unlock in Settings \u203a TOUCH to drag every pad & button where you want them.']
        ] },
        { title: 'GAMEPAD IN THE EDITOR', color: '#c37bff', rows: [
          ['Cursor', 'Right stick moves a pointer that snaps onto nearby buttons. Pad 2 gets its own green P2 cursor \u2014 build together.'],
          ['Click / paint', 'R2 = click & drag-paint \xb7 L2 = right-click (erase).'],
          ['Scroll & pan', 'Left stick scrolls the panel under the cursor; over the Map viewport it pans the map. It also scrolls this manual.'],
          ['Resize rails', 'Hold R1 + left stick over the tool rail, inspector or console to resize it.'],
          ['Sliders & knobs', 'R2-hold on a slider or knob, then move the stick to drag it \u2014 the cursor slows down so you can fine-tune.'],
          ['Type', 'Renaming anything opens an on-screen keyboard \u2014 letters, SHIFT, emoji page, OK / CANCEL.']
        ] },
        { title: 'SPRITES & ANIMATION', color: '#ff75bd', rows: [
          ['Canvas', '16, 32 or 64 pixels square (CANVAS buttons \u2014 art converts both ways). The big LIVE PREVIEW plays your animation at game size.'],
          ['Frames', 'FRAMES strip under the canvas. \uff0b copies the current frame; tweak it for a walk cycle. Idle shows frame 1, moving loops all frames. Props with 2+ frames loop forever (torches!).'],
          ['Anim speed', 'ANIM SPEED sets each sprite\u2019s own speed \u2014 0.1\xd7 to 4\xd7.'],
          ['Game size & anchor', 'GAME SIZE (0.25\u20134\xd7) draws the sprite bigger or smaller in the game; collision stays one tile. ANCHOR picks the point it grows from (bottom-center = feet stay planted).'],
          ['Pen opacity', 'The Opacity slider on a colour makes a see-through copy in your palette \u2014 glass, water, shadows.'],
          ['Poses', 'Every actor \u2014 hero, enemies, bosses, NPCs, pet \u2014 has UP, SIDE and PROFILE poses (side-scroll rooms use PROFILE). The POSES panel beside the canvas shows them: click an empty pose to use the sprite you\u2019re editing, click a filled one to edit it, right-click to clear.'],
          ['Hero poses', 'Actor \u203a Player can generate a pose set: walk up, side, jump, hurt & morph ball. The HURT pose only shows when the hero is actually hit.'],
          ['Death poses', 'Give an enemy or boss a DEATH pose and it plays once when defeated.'],
          ['Sprite Builder', 'POSES panel \u203a BUILDER: start from an actor\u2019s poses, stack hair, helmets, capes and weapons back to front, then BAKE \u2014 every pose is drawn and assigned. NUDGE, HIDES and FRONT IN UP VIEW fine-tune it; swap a part and BAKE again.'],
          ['Library shelves', 'The SPRITES list has search and shelves: ALL (by folder), ACTORS, PARTS, LOOSE (unused), ENTITIES (every entity look, bullet and weapon) and WANDS. Hover a sprite to see what uses it.'],
          ['NEW COPY', 'On the ENTITIES and WANDS shelves: copies the current look into a new sprite and switches to it, ready to draw. The original stays pickable under LOOK.'],
          ['Folders, parts & tags', 'FOLDER files a sprite (use / for subfolders), PART marks it as a Body, Hair, Headwear, Cape\u2026 piece, TAGS adds search words.'],
          ['Sheets in & out', 'EXPORT SPRITE SHEET .PNG saves every sprite as one PNG. IMPORT SPRITE SHEET .PNG slices a 16\xd716 grid; IMPORT ANIMATION ROWS slices 16, 32 or 64 px rows of any length.']
        ] },
        { title: 'TILES', color: '#37d0ff', rows: [
          ['Tile art', 'Paint art onto each tile. AUTO EDGES adds bevels. TILE LAYER \u25b2 draws a tile over characters (tree tops, bridges).'],
          ['Base colour', 'TILE ART \u203a BASE COLOUR: any colour, or SEE-THROUGH so the room background shows through. Water stays water and lava still hurts \u2014 only the look changes.'],
          ['Decor', 'Decor tiles sit on top of the floor, with their own FRAMES (up to 4, looping: water, torches, grass), ANIM SPEED, GAME SIZE and ANCHOR.'],
          ['Ramps', 'Triangle tiles in the Ground palette. Click the swatch again (or \u27f3 ROTATE RAMP) to spin \u25e3\u25e2\u25e4\u25e5 \u2014 you run smoothly up the slope.'],
          ['Tap to spin', 'Click a placed ramp or decor cell again to rotate it 90\xb0 in place.']
        ] },
        { title: 'MAP & ROOMS', color: '#78a9ff', rows: [
          ['Room settings', 'MAP SIZE up to 120 \xd7 80 tiles, ROOM MODE, ROOM SPEED (slow-mo to turbo) and CAMERA (fixed full map, close or far follow), per room.'],
          ['Background', 'NONE, a scene preset, a flat COLOUR, your own IMAGE, or \u25c6 RANDOM. BACKGROUND MOTION scrolls it on X and Y, STRETCH or TILE + SCALE \u2014 rolling lava, drifting stars.'],
          ['Overlay', 'An image over everything \u2014 clouds, tree tops, fog, rain. Import a PNG or use a sprite; it moves like the background, with OPACITY, BLEND and HIDE IN EDITOR.'],
          ['Blackout', 'Paint \u2593 fog over secret areas \u2014 hidden until the player walks near, then it stays revealed. BRUSH paints up to 8\xd78 cells; SHOWN / HIDDEN IN EDITOR; CLEAR THIS ROOM or CLEAR ALL ROOMS.'],
          ['Persistence', 'Pick a thing \u203a PERSISTENCE: DEFAULT, RESET (fresh every visit), SAVE STATE (stays how you left it) or GONE ONCE DONE \u2014 for all rooms or just this one.'],
          ['Doors & targets', 'With the door brush, click a placed door to select it, then click a room to send it there. In the editor every door shows where it leads.'],
          ['Room frame', 'In play, everything outside the room is covered by a black frame.']
        ] },
        { title: 'ENTITIES', color: '#37d0ff', rows: [
          ['Coin / Key', 'Coins to collect; keys open chests and locked doors.'],
          ['Door', 'Leads to another room. REQUIRES KEY: ON costs a key once, then stays open; OFF is open from the start. DOOR LABEL sets the pill text and colour (it shows the room name if left empty).'],
          ['Chest / Dig Spot', 'A chest costs a key; a \u2715 Dig Spot is dug with the SHOVEL or the pet. Either can hold coins, hearts, keys, ammo, bombs, missiles, mana, Max HP +, a potion, a weapon or wand, gear, a power, a card or a collectible \u2014 pick WHICH ONE under the list.'],
          ['Gate + switches', 'Gates have 4 colour channels per room. A Gate Switch toggles its channel when stepped on (the pet can flip it too). A Block Switch keeps its gates open while a push block sits on it.'],
          ['Teleport', 'Pads on the same channel link up. WAY: BOTH, ENTRY (sends only, \u25bc) or EXIT (arrive only, \u25b2). Click a placed pad to apply the brush\u2019s channel and way.'],
          ['Ladder', 'Side-scroll: Up / Down to climb, jump to let go. The top rung is a ledge you can stand on.'],
          ['Push Block', 'Shove it one tile at a time \u2014 top-down & side-scroll. Rides conveyors; falls with gravity in side-scroll. Push Stop blocks blocks but not people; Block Reset sends them all home.'],
          ['Hook Block', 'A target for the HOOKSHOT \u2014 you\u2019re reeled straight across gaps and hazards. A pull never leaves you inside a wall.'],
          ['Save Station', 'Stand on it to save progress, refill hearts and set your respawn.'],
          ['Spawn', 'The \u2691 flag where play starts in a room. If a start spot would be off the map or in a wall, the hero starts here instead.'],
          ['Sign / NPC', 'Press E to read or talk. NPCs can give quests.'],
          ['Pickups', 'Heart, Potion (HEAL, MANA or BOTH), Ammo, Bomb, Missiles (+5), Weapon, Power-up, Quest Item, Card.'],
          ['Hazards', 'Spikes hurt on contact \xb7 Kill Tile (invisible) is instant death \xb7 Fire Bar spins a bar of fire (length, speed, direction, damage) \xb7 Turret shoots at the player.'],
          ['Movers', 'Conveyor slides the player and blocks \xb7 Moving Platform rides in top-down & side-scroll \xb7 Jump Pad launches you \xb7 Car \u2014 walk into it to drive (top-down).'],
          ['Breakables', 'Barricade soaks 6 hits, then rebuilds if you stand by it \xb7 Bomb Wall opens with a bomb \xb7 Boulder is smashed with the Gloves \xb7 Missile Door (side-scroll) opens with a missile.'],
          ['Pet Door / Ball Vent', 'Pet Door: solid to everyone except the pet. Ball Vent: only the morph ball (and the pet) fit through.'],
          ['Spawner', 'A portal that spawns its enemy again and again. Pick the enemy, rate and max alive.'],
          ['Timer Pad', 'Starts, pauses or resets a timer on touch.'],
          ['Lamp', 'Darkens the room around its glow: colour, range, flicker, GLOW LAYER, SHAPE (round or SPOTLIGHT) and EFFECT (steady, pulse, rainbow).'],
          ['Sprite', '\u2726 Sprite places any sprite as a prop \u2014 2+ frames loop forever.'],
          ['Big pieces', 'Gates, kill tiles, barricades, bomb walls, boulders, conveyors and doors can be many cells wide \u2014 they act as one piece.']
        ] },
        { title: 'HERO, WEAPONS & WANDS', color: '#ff9d5c', rows: [
          ['Hero stats', 'Actor \u203a Player: hearts, speed, JUMP POWER, HANG TIME and FALL SPEED (60\u2013200%), HOOK RANGE (3\u201312 tiles).'],
          ['Starting loadout', 'Project \u203a HOW THE GAME STARTS sets the starting weapon, gear, abilities and ammo. Anything picked up during RUN is put back when you STOP.'],
          ['Weapon tuning', 'Actor \u203a Player \u203a WEAPON \u203a MORE TUNING: FIRE RATE for every weapon, REACH for melee, SHOT SPEED and RANGE for bows and guns.'],
          ['Throwable melee', 'Any melee weapon can be thrown: THROW (stops at the first foe) or RETURN (a boomerang that comes back), with THROW RANGE and SPEED.'],
          ['Underwater', 'Shots travel through water. Each weapon\u2019s UNDERWATER setting says how far (0 = stops at water).'],
          ['Hookshot & Shovel', 'HOOKSHOT: a chain that reels you to Hook Blocks and stuns enemies. SHOVEL: digs Dig Spots, light melee in a pinch.'],
          ['Wand Builder', 'Actor \u203a Player \u203a WAND BUILDER: make wands from FIRE, EARTH, WATER, AIR or AETHER templates. Tune shape (bolt, spread, burst, homing), effect (burn, slow, push), pierce, damage, mana cost, cooldown, speed, range, size, count, underwater, colours and sprites.'],
          ['Mana', 'Set max mana and regen in the Wand Builder. Each cast costs mana; a mana bar shows while you have a wand. Mana potions, mana drops and Logic can refill it.'],
          ['Wand looks', 'Sprite \u203a WANDS shelf: each wand has a WAND look and a SPELL look.']
        ] },
        { title: 'ENEMIES & BOSSES', color: '#ff6f91', rows: [
          ['Enemies', 'Actor \u203a an enemy: hearts, speed, damage, behaviour (chase, guard, fly, crawl), sprite and poses.'],
          ['Drops', 'ON DEATH: coins, hearts, keys, mana\u2026 or an explosion that hurts you and chains to other enemies.'],
          ['Water', 'AUTO swims if placed in water, SWIM goes in and out, FISH stays in water, LAND stays out.'],
          ['Weaknesses', 'WEAPON DAMAGE: set each weapon or wand to IMMUNE, \xbd, NORMAL or \xd72. Immune hits flash grey, weak hits flash gold.'],
          ['Enemy wands', 'Give an enemy one of your wands and it casts at the hero when in range and in sight.'],
          ['Bosses', 'Their own HP bar, bullet, WAND pick and weapon table. Bosses always chase the hero, never the pet.']
        ] },
        { title: 'PET \xb7 SIDEKICK', color: '#a9713f', rows: [
          ['Pet Builder', 'Actor \u203a your pet: a TYPE (Dog, Cat, Dragon\u2026), a preset, then MOVEMENT (speed, jump, fly, swim, phase, hover, follow), ATTACK (melee, breath, shot, damage, range, auto), HELPERS (fetch, dig, heal) and LOOK.'],
          ['Can use', 'CAN USE: LADDERS, TELEPORTS, SWITCHES and PUSH BLOCKS \u2014 each on or off. A following pet climbs ladders toward you.'],
          ['Health', 'HEALTH \u203a TAKES DAMAGE (off = it can\u2019t be hurt) and HP. At 0 it\u2019s knocked out for 4 seconds, then comes back beside the hero, healed.'],
          ['Join', 'Auto-joins with a 2nd gamepad, or force it on in Settings. Pad 2 or the I J K L keys drive it.'],
          ['Play as the pet', 'Pause \u203a SWITCH TO <TYPE>: your normal controls move the pet while the hero waits. SWITCH TO HERO hands control back.'],
          ['Digs & scouts', 'Its attack digs any Dig Spot it stands near (the prize goes to the hero), and it clears Blackout fog around itself.'],
          ['P2 CAM', 'When the pet leaves the screen, a small radar camera pops up following it.']
        ] },
        { title: 'STORY \xb7 DIALOGUE, QUESTS & CARDS', color: '#c37bff', rows: [
          ['Dialogue', 'Portraits (size, side, fade, entrances, idle motion), backdrops, typing text, voice blips and box styles for every sign and NPC.'],
          ['Story pages', 'World map \u203a SCENE: pages with a title, text and image that show when the player enters a room. Ending pages are story pages too.'],
          ['Quests', 'Actor \u203a NPC \u203a QUEST: TITLE and OBJECTIVE ({n} = how many are left). Quest Items count toward it with no Logic needed. The pause menu\u2019s QUESTS panel shows current and completed quests.'],
          ['Cards', 'Map \u203a \u2756 Card places a card from your Character Sheets. Walk over it to collect; the pause menu\u2019s CARDS panel shows the collection.'],
          ['Character sheets', 'Actor \u203a CHARACTER SHEETS & CARDS: character, weapon and item sheets with art, dialogue, history and card export.']
        ] },
        { title: 'LOGIC', color: '#78a9ff', rows: [
          ['How a rule works', 'WHEN something happens \u2192 REQUIRES (optional checks) \u2192 THEN an action. Both lists are grouped (GAME, ITEMS, WORLD, COMBAT, QUESTS, HERO, PET\u2026).'],
          ['WHEN', 'Pickups of every kind, cards, doors, quests, pause / resume, low health, the pet healing you, switching to or from the pet, and more. Many have WHICH ONE: ANY or one exact thing.'],
          ['THEN', 'Give or take items, weapons, power-ups, gear, cards and mana; heal; start or finish quests; mark the map; save; shake or flash the screen; start or stop music; roll the credits; warp; win.'],
          ['REQUIRES', 'Cards collected, max hearts, enemies defeated, quest state, gear, mana at least / below, playing as the pet or the hero.'],
          ['Size & look', 'The Logic header has SIZE (AUTO or 50\u2013300%) and LOOK (colours and font).']
        ] },
        { title: 'WORLD MAP', color: '#ffd27a', rows: [
          ['Open', 'Map tool \u203a WORLD MAP. Rooms sit on a lettered grid (A\u2013J \xd7 1\u201310) \u2014 drag nodes to rearrange, click one to open it.'],
          ['Links', 'Door & teleport connections draw as edges \u2014 magenta = two-way.'],
          ['Scene \xb7 Transition', 'Pick the world default transition (fade, wipe, iris\u2026) and override it per room.'],
          ['Scene \xb7 Story pages', 'Title / text / image pages that show when the player enters \u2014 first visit or every visit.'],
          ['Scene \xb7 Music & SFX', 'Per room: keep the music, go silent, or play a saved tune or song on enter \u2014 plus an enter SFX.'],
          ['Start room', 'Set in Project \u203a HOW THE GAME STARTS (or the \u25b6 in the room list).']
        ] },
        { title: 'MUSIC & SFX', color: '#ff9d5c', rows: [
          ['Tune bank', '16 slots \u2014 SAVE TO SLOT stores the current 32-step tune; click a slot to load it.'],
          ['Song arranger', 'Stamp bank tunes across 32 bars to build a song. 8 SONG slots save whole arrangements by name.'],
          ['SFX designer', '12 game sounds \u2014 shape voice, pitch sweep, length & volume. \u25cf marks customized ones.'],
          ['SFX bank', '16 keeper slots \u2014 save a sound design, then apply it to any game sound later.'],
          ['FX rack', 'CRUSH, DIST, PHASER, WAH, TREM & ECHO \u2014 per track or per SFX sound.'],
          ['SFX track', 'The piano roll has an SFX row \u2014 keys 1-9, 0, -, = preview the 12 sounds.']
        ] },
        { title: 'SKINS & LOOKS', color: '#d85cff', rows: [
          ['Actor sprites', 'Enemies & NPCs: Actor \u203a SPRITE \u2014 pick any painted sprite as their look.'],
          ['Entity skins', 'Map: pick an entity brush and a SKIN card appears \u2014 every placed coin, door, heart\u2026 wears your sprite. The Sprite tool\u2019s ENTITIES shelf lists them all.'],
          ['Two-state skins', 'Chest, Door & Gate get CLOSED + OPEN; the Switch gets OFF + ON; the Turret gets a BULLET slot. Every weapon, enemy and boss bullet is on the ENTITIES shelf too.'],
          ['Weapon sprites', 'Actor \u203a Player \u203a WEAPON SPRITE \u2014 shows on pickups, in-hand and first-person.'],
          ['Auto-rotate', 'Spike & conveyor skins rotate to match the placed direction.'],
          ['Safe delete', 'Deleting a sprite resets anything wearing it to the default look.']
        ] },
        { title: 'TITLE SCREEN, PAUSE MENU & HUD', color: '#f8d66d', rows: [
          ['Title screen', 'Run \u203a inspector \u203a TITLE SCREEN DESIGNER: TITLE (text or logo, font, size, colour, glow, outline, animation), SUBTITLE, BACKGROUND, OVERLAY LAYER, MENU BOX, MENU ITEMS (1\u20133 save files, your own words) and MUSIC \u2014 live on the title screen.'],
          ['End credits', 'Run \u203a inspector \u203a END CREDITS: # HEADING and Role | Name lines, speed, colours, font. They roll after winning; Logic \u203a Roll the credits plays them any time.'],
          ['Pause menu', 'Menu tool: add, hide, rename and reorder buttons (RESUME, RESPAWN, SWITCH TO PET, FULLSCREEN, GO TO ROOM, RESTART ROOM, QUIT TO TITLE\u2026), arrange panels in FREE layout, and style it with the STYLE tabs.'],
          ['RESPAWN', 'Stuck? Pause \u203a RESPAWN sends you to this room\u2019s Spawn flag (no heal).'],
          ['Pause map', 'ROOM and WORLD tabs with your real art, things, marks (\u2605 ! ? \u2715 \u2665 \u25cf) and zoom. Menu \u203a MAP PANEL picks what it shows.'],
          ['HUD', 'EDIT HUD in the pause menu moves, restyles or deletes HUD badges, including STOP and FULLSCREEN.']
        ] },
        { title: 'FIRST-PERSON ROOMS', color: '#ff9d5c', rows: [
          ['Set it', 'Map \u203a ROOM MODE \u203a \u25c8 FIRST-PERSON. W/S walk \xb7 A/D turn \xb7 Q/E strafe \xb7 Shift sprint \xb7 Space fire.'],
          ['Floor & ceiling', 'Pick their colours in the FPS card; both fade into distance fog.'],
          ['Textures', 'Tile art draws on the walls. Decor BELOW paints the floor, decor ABOVE paints the ceiling.']
        ] },
        { title: 'SAVING & SHARING', color: '#59e391', rows: [
          ['Autosave', 'Saves when you hit RUN and when you edit. Toggle it in Settings.'],
          ['FILES', 'Project \u203a FILES: 10 named copies (free version: 1). They live in the browser\u2019s large storage, so big games fit. A filled locked file still LOADS.'],
          ['Cloud', 'Signed in on Spiralside? The autosave and your FILES back up to your account and restore on any device. SAVE always sends the cloud copy, even if this computer can\u2019t store the file.'],
          ['BACKUP .bloom.json', 'The one save that survives everything \u2014 rooms, sprites, music, logic, settings, all in one file. Do it after each session.'],
          ['Auto-backup', 'Before a template, import or wipe, the project is snapshotted \u2014 \u27f2 RESTORE AUTO-BACKUP flips back.'],
          ['In-game saves', 'Save Stations and the title screen\u2019s FILE 1\u20133 belong to this project only. A new project starts with empty saves.'],
          ['DEMO games', 'Project \u203a FILES starts with gold DEMO rows: published games anyone can LOAD, always the maker\u2019s newest save.'],
          ['Free vs full', 'Free: 3 rooms \xb7 50 sprites \xb7 1 project file \u2014 everything else is the full engine. Unlock ($3, one-time on Spiralside): 100 rooms, unlimited sprites, 10 cloud-backed files.']
        ] },
        { title: 'SETTINGS', color: '#78a9ff', rows: [
          ['Side tabs', 'DISPLAY, TOUCH, GAMEPLAY, AUDIO, BINDINGS, SAVE \xb7 DATA.'],
          ['Colour scheme', 'DISPLAY \u203a NONE / B&W / GAME BOY recolours the studio & play mode. Stack it with CRT scanlines.'],
          ['UI text size', 'DISPLAY \u203a NORMAL / LARGE / XL \u2014 just the text grows.'],
          ['Studio theme & font', 'DISPLAY \u203a BLOOM, EMBER, MOSS, TIDE, ROSE or SLATE, and 8-BIT, Classic or Modern type. Your game art keeps its true colours.'],
          ['Pixel-art entities', 'DISPLAY \u203a built-in looks drawn as chunky pixel art (ON) or smooth vectors (OFF).'],
          ['Viewport size & look', 'Logic, Actor, Dialogue, Music and Settings have SIZE and LOOK controls in their header bars.']
        ] },
        { title: 'IF SOMETHING GOES WRONG', color: '#ff9d5c', rows: [
          ['The hero runs on his own', 'A key-up went missing because the window lost focus mid-press \u2014 click back into the game and he stops. The console names what is moving him.'],
          ['Stuck in a wall', 'Pause \u203a RESPAWN sends you to the room\u2019s Spawn flag.'],
          ['SAVE FAILED / CLOUD ONLY', 'This computer couldn\u2019t store the file. Make a BACKUP \xb7 .BLOOM.JSON right away; the cloud copy was still sent if you\u2019re signed in.'],
          ['NO SAVE FOUND', 'Browser storage was reset. IMPORT your .bloom.json, or LOAD a FILE \u2014 empty files check your cloud backup.'],
          ['Back up your game', 'BACKUP \xb7 .BLOOM.JSON is the only save that survives everything. Do it before trying a template.'],
          ['Tell us', 'Use the feedback button to report a bug \u2014 it sends the engine version with it.']
        ] },
"""

CODE = r"""  // ---- Manual: MANUAL + UPDATES tabs (build 188) ----
  bsManualPick(all) {
    // One list holds both: WHAT'S NEW entries go to UPDATES (titled by version), the rest to MANUAL.
    const upd = this.state.manualTab === 'updates', pre = 'WHAT\u2019S NEW';
    const out = all.filter(sec => (String(sec.title).indexOf(pre) === 0) === upd)
      .map(sec => upd ? Object.assign({}, sec, { title: String(sec.title).replace(/^WHAT\u2019S NEW \u00b7 /, '') }) : sec);
    this._manUpdCount = all.length - (upd ? all.length - out.length : out.length);
    if (!upd) this._manTocTitles = out.map(sec => sec.title);
    return out;
  }
  bsManualTab(tab) {
    // Switch tab and jump back to the top.
    this.setState({ manualTab: tab });
    try { if (this._manualScroll) this._manualScroll.scrollTop = 0; } catch (e) {}
  }
  bsManualJump(i) {
    // CONTENTS: scroll the guide to section i.
    try {
      const box = this._manualScroll, el = box && box.querySelectorAll('[data-mansec]')[i];
      if (el) box.scrollTop = el.offsetTop - box.offsetTop - 12;
    } catch (e) {}
  }
  bsManualUi() {
    // Tab buttons, intro line and the CONTENTS chips for the template.
    const upd = this.state.manualTab === 'updates';
    const tab = on => 'padding:8px 16px;border-radius:5px;border:1px solid ' + (on ? '#d85cff' : '#2b3150') + ';background:' + (on ? 'rgba(216,92,255,0.16)' : 'transparent')
      + ';color:' + (on ? '#f7f3ff' : '#8f93af') + ';font-family:\'Silkscreen\',monospace;font-size:11px;letter-spacing:2px;cursor:pointer';
    return {
      manualTabGuide: () => this.bsManualTab('guide'), manualTabUpdates: () => this.bsManualTab('updates'),
      manualTabGuideStyle: tab(!upd), manualTabUpdStyle: tab(upd),
      manualUpdLabel: 'UPDATES \u00b7 ' + (this._manUpdCount || 0),
      manualIntro: upd ? 'Every change to BloomStudio, newest first. The MANUAL tab explains how everything works today.'
        : 'Make a top-down, side-scrolling or first-person adventure \u2014 paint rooms, place actors & entities, wire up logic, then press RUN. Everything autosaves; FILES and BACKUP keep copies.',
      manualToc: upd ? [] : (this._manTocTitles || []).map((t, i) => ({ label: t, onClick: () => this.bsManualJump(i),
        style: 'padding:5px 9px;border:1px solid #2b3150;border-radius:4px;background:#151a30;color:#b6b0ca;font-size:10px;letter-spacing:1px;cursor:pointer;font-family:inherit' }))
    };
  }
  bsPubSb() {"""

SELF_TEST = r"""      // Build 188: the manual splits into MANUAL and UPDATES.
      {
        const keep = this.state.manualTab;
        const all = [{ title: 'WHAT\u2019S NEW \u00b7 v9.9', rows: [] }, { title: 'GETTING STARTED', rows: [] }, { title: 'WHAT\u2019S NEW \u00b7 v9.8', rows: [] }];
        let g = [], u = [];
        try { this.state.manualTab = 'guide'; g = this.bsManualPick(all); this.state.manualTab = 'updates'; u = this.bsManualPick(all); }
        finally { this.state.manualTab = keep; }
        ok('manual: guide and updates tabs split the sections', g.length === 1 && g[0].title === 'GETTING STARTED' && u.length === 2 && u[0].title === 'v9.9', [g.map(x => x.title), u.map(x => x.title)]);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.80', color: '#d85cff', rows: [
          ['Manual + Updates', 'The manual has two tabs now: MANUAL explains how everything works today, UPDATES lists every change, newest first.'],
          ['New guide', 'The MANUAL is rewritten: 23 sections with a CONTENTS bar \u2014 every tool, every Map item, weapons and wands, enemies, the Pet Builder, story, Logic, the title screen and pause menu, saving and sharing.']
        ] },
"""

PATCHES = [
    ("  bsPubSb() {", CODE),
    ("      manualSections: [\n", "      manualSections: this.bsManualPick([\n"),
    ("      ].map(sec => ({ title: sec.title, rows: sec.rows.map(([k, v]) => ({ k: k, v: v })), headStyle:",
     "      ]).map(sec => ({ title: sec.title, rows: sec.rows.map(([k, v]) => ({ k: k, v: v })), headStyle:"),
    # Tab state, intro and contents come after manualSections (so the pick has run).
    ("      projectStyle: 'position:absolute;left:' + s.projectPos.x",
     "      ...this.bsManualUi(),\n      projectStyle: 'position:absolute;left:' + s.projectPos.x"),
    # Header: tabs next to the title.
    ('<span style="font-family:\'Silkscreen\',monospace;font-size:20px;color:#d85cff;letter-spacing:3px">BLOOMSTUDIO MANUAL</span>\n          </span>',
     '<span style="font-family:\'Silkscreen\',monospace;font-size:20px;color:#d85cff;letter-spacing:3px">BLOOMSTUDIO</span>\n          </span>\n'
     '          <span style="display:inline-flex;gap:8px;margin-left:auto;margin-right:18px">\n'
     '            <button onclick="{{ manualTabGuide }}" style="{{ manualTabGuideStyle }}">MANUAL</button>\n'
     '            <button onclick="{{ manualTabUpdates }}" style="{{ manualTabUpdStyle }}">{{ manualUpdLabel }}</button>\n'
     '          </span>'),
    # Intro line follows the tab, then the CONTENTS chips.
    ('<div style="font-size:16px;color:#c7cbe0;line-height:1.7;margin-bottom:32px">Make a top-down or side-scrolling adventure \u2014 paint rooms, place actors &amp; entities, wire up logic, then press RUN. Everything autosaves to this browser; use Project Files to keep versioned copies.</div>',
     '<div style="font-size:16px;color:#c7cbe0;line-height:1.7;margin-bottom:18px">{{ manualIntro }}</div>\n'
     '            <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:30px">\n'
     '              <sc-for list="{{ manualToc }}" as="tc" hint-placeholder-count="0">\n'
     '                <button onclick="{{ tc.onClick }}" style="{{ tc.style }}">{{ tc.label }}</button>\n'
     '              </sc-for>\n'
     '            </div>'),
    # Each section is a jump target for CONTENTS.
    ('            <sc-for list="{{ manualSections }}" as="sec" hint-placeholder-count="6">\n              <div style="margin-bottom:32px">',
     '            <sc-for list="{{ manualSections }}" as="sec" hint-placeholder-count="6">\n              <div data-mansec="1" style="margin-bottom:32px">'),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 188 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)

    # --- Replace the guide sections (IF SOMETHING GOES WRONG ... SETTINGS) with the rewritten guide. ---
    start = app.index(GUIDE_START)
    end = app.index(GUIDE_END, start)
    old_block = app[start:end]
    v24 = old_block[old_block.index(V24_START):old_block.index(GETTING_STARTED)]
    app = app[:start] + v24 + NEW_GUIDE + app[end:]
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.79'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.79'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 187 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 188 bundle")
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
