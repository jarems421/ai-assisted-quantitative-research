# NEON DASH

A one-button neon rhythm runner. Jump the spikes, flip the world, fly the ship, roll the ball.
Three hand-authored levels, procedural synthwave, and no build step.

Open `index.html` in a browser, or serve the folder:

```bash
cd game
python -m http.server 8765 --bind 127.0.0.1
# http://127.0.0.1:8765/
```

No dependencies, no network requests, no assets. Canvas 2D, WebAudio and vanilla JavaScript.

## Play

| Input | Action |
| --- | --- |
| Space / W / ↑ / click / tap | Jump, hold to jump again on landing, fly the ship, tap an orb |
| Hold in ball mode | Tap to flip gravity |
| R | Restart the run |
| P | Toggle training checkpoints |
| Esc | Pause / resume |
| M | Mute |

Pick a level, or **TRAIN** to run it with automatic safe checkpoints. Training runs do not
save best percentages or coins.

## What is in it

- **Three levels.** `NEON ASCENT` (cube), `VOLTAGE` (cube + ball + speed gate), `HYPERDRIVE`
  (cube + ship + ball + gravity flip). 37–42 seconds each.
- **Three movement modes.** Cube, ship and ball, with gravity portals and speed gates.
- **Hazards and toys.** Spikes (floor and ceiling), lava, blocks, jump pads, orbs and three
  hidden coins per level.
- **Procedural music.** A WebAudio synthwave engine generates a kick, clap, hats, bass, arp and
  pad at each level's BPM. No audio files, no samples, no licensing.
- **Attract mode.** The menu plays a verified bot run of `NEON ASCENT` behind the cards.
- **Local records.** Best percentage, coins, clears and best time per level in `localStorage`.
- **Presentation.** Parallax synthwave skies, beat-reactive grid, particles, screen shake,
  death slow-flash and a live HUD.

## Every level is verified playable

The physics is deterministic and runs unchanged in Node. `tools/verify_levels.js` is a beam
search over press/hold decisions at a chosen decision rate. It fails if no route reaches the
finish, and a second mask-aware pass fails if any coin cannot be collected.

```bash
node game/tools/verify_levels.js                 # 30 Hz decisions, 700-state beam
node game/tools/verify_levels.js --hz 5          # a deliberately sloppy player
node game/tools/verify_levels.js --emit          # regenerate js/demos.js (attract mode)
```

Current status: all three levels reach the finish at a **5 Hz** decision rate (one input
decision every 200 ms), and every coin is reachable at 30 Hz, so no level needs frame-perfect
timing and every star is attainable.

`--emit` writes `js/demos.js`: the verified input script that drives the menu demo. The file
records the decision rate it was built for (`window.NEON_DEMO_HZ`), and the menu replays it at
exactly that rate. The demo runs the same engine, so it stays honest if the physics changes.
Regenerate it after any level or physics edit and re-run the check.

## Layout

```
game/
  index.html        page shell and overlays
  style.css         neon UI, menu cards, panels, responsive layout
  js/engine.js      physics, collisions, level builder (browser + Node)
  js/levels.js      beat-grid level data and palettes
  js/demos.js       verified attract-mode input script (generated)
  js/audio.js       WebAudio music and sound effects
  js/render.js      canvas scene, effects, level thumbnails
  js/main.js        state, input, HUD, menus, records, game loop
  tools/
    verify_levels.js  headless solver and demo generator
```

### Determinism

Simulation steps at a fixed 1/120 s, independent of frame rate. Levels are authored in beats,
then converted to world units with the level's BPM and speed gates, so every obstacle sits on
the music grid. A run is a pure function of the level and the sequence of held/pressed inputs.

Tuning constants live at the top of `js/engine.js`: jump speed 18.2, gravity 64, arena height
6.4 units, ship lift 52.

## Checks

```bash
node --check game/js/engine.js
node game/tools/verify_levels.js
```

There is no test runner and no build. The verifier is the gate. For automated browser checks,
append `?debug=1` to the page URL to expose the read-only `window.NEON_DASH` test surface.

## Limits

- No level editor, accounts, online leaderboards or cloud saves. Records are local to the browser.
- Portrait phones work but show less of the track ahead; the game asks you to rotate.
- Music was scheduled and the audio graph ran without errors during checks, but no listening
  test on speakers or headphones was possible in this environment.
- Touch input is pointer-based; it was exercised through synthetic events, not on a real phone.

The business side is in [TEN_BILLION_PLAN.md](TEN_BILLION_PLAN.md).
