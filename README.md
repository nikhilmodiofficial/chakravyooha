# चक्रव्यूह — Rewriting the Epic

Day 13, Kurukshetra. Arjuna is away. Only sixteen-year-old Abhimanyu can breach Drona's Chakravyooha — but he was never taught the way out. This time, history changes: a friend enters as Satyaki.

A zero-install browser game. Vanilla JS + WebGL2 (three.js, vendored), no build step, no backend, no accounts, no tracking. Music, sound and voice are generated in the browser (Web Audio + SpeechSynthesis).

**Play:** https://nikhilmodiofficial.github.io/chakravyooha/

## How it plays
- 7 rings, each a distinct boss fight (Dushasana → Shalya → Lakshmana → Karna → Brihadbala → Kripa & Ashwatthama → the six-maharathi siege). 30–40 min for a full run; progress checkpoints after every ring.
- Sword / bow / mace always in hand (J / K / L), each with a job: shields only break to the mace, Karna cuts arrows out of the air, incoming arrows can be cut with the sword, a maharathi's guard breaks to the mace. Arrows are limited (30; quivers drop from fallen archers).
- An astra unlocks only when the boss is at ≤ 50% HP; the astra you win in ring N is the one you fire in ring N+1 (Vayu → Agni → Varun → Naag → Bhoomi → Him).
- Health decays slowly (fatigue). Under 20%: विपत्ति.
- Ring 7 cannot be won alone. **मित्र स्मरण** generates a link; a friend opens it and drops in as Satyaki (WebRTC peer-to-peer, no server) — arrow-trap, healing mantra-chakra, the duel with Durmasena, then both shatter the core together. Hot-seat / solo-Satyaki fallbacks exist so nobody is ever stuck.

## Run locally
Any static server, e.g. `python3 -m http.server 8080` then open `http://localhost:8080/`.

## Graphics
Rigged 3D characters with real anatomy, PBR materials, an instanced army, planar reflections in wet ground, ray-marched volumetric light, emissive bloom and per-ring color grading. Settings > Graphics: Auto / High / Medium / Low / Classic 2D. Auto picks a tier from the device and lowers it if frames run slow. `?gfx=high|medium|low|classic` forces one. Without WebGL2, or if the 3D files fail to load, the game falls back to the original Canvas 2D renderer.

- `js/render3d.js` draws the world; `g3core.js` characters, `g3env.js` battlefield and light, `g3fx.js` effects and astras, `g3post.js` volumetrics, bloom, grade
- `assets/3d/` packed meshes, animation, textures. After changing them, bump `V_ASSETS` in `js/g3core.js`
- `tools/characters/` the offline pipeline that generates them: bodies, faces, costume, weapons, textures, clips, packing
- `tools/dev/` character viewer and portrait renderer

## Structure
`index.html` · `css/style.css` · `js/` (config, entities, bosses, world, render, render3d, g3*, art, cinematic, ring7, coop, audio, voice, ui, save, share, main) · `vendor/peerjs.min.js` (PeerJS 1.5.4, vendored) · `vendor/three.min.js` (three.js r188, tree-shaken) · `docs/GDD.md`

## Lore notes
Boss order follows the Drona Parva encounters as closely as a boss-rush allows. Jayadratha stays outside the formation (where he was). Satyaki's entry and healing are the one deliberate liberty, given a single source (a siddhi from Agastya) so the rewrite stays internally consistent. Drona is never fought.

## Credits
- Body base mesh, morph targets and rig weights: MakeHuman / MPFB community assets, CC0
- Run and walk motion: the data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
- three.js (MIT), PeerJS (MIT)
