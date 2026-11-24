# Jaleco MegaSystem 32 core for MiSTer

MiSTer FPGA core for Jaleco's MegaSystem 32 arcade hardware — MAME's `jaleco/ms32.cpp` — built with
Quartus Prime 17.0.2 Lite for the DE10-nano.

## Contents

- [History](#history)
- [Games](#games)
  - [Game Notes](#game-notes)
  - [Supported](#supported)
- [Out of scope for now](#out-of-scope-for-now)
- [Hardware](#hardware)
  - [Floorplan](#floorplan)
- [Installation](#installation)
- [Status](#status)
  - [Todo](#todo)
  - [Resource usage](#resource-usage)
- [AI Attestation](#ai-attestation)
- [Verification](#verification)
- [Acknowledgements](#acknowledgements)
- [Layout](#layout)
- [License](#license)

## History

* **`Arcade-JalecoMS32_20261027.rbf`**, **`Arcade-JalecoMS32F1_20261027.rbf`**
  * Mixer and ROZ layer follow MAME PR 16243: shadows and the two brightness banks as the PR has
    them, and the ROZ layer no longer wraps where the game's registers turn wrapping off (Best Bout
    Boxing, Mahjong Angel Kiss, The Game Paradise)
  * F-1 Super Battle: the Communication Mode and Car ID DIPs start at Master and 1, as in MAME

* **`Arcade-JalecoMS32F1_20260926.rbf`** — F-1 Super Battle
  * F-1 Super Battle specific build
  * Based on the recent work of Andrea Bogazzi (@asturu) in MAME
    * Two FPU coprocessors, road plane, ROZ line plane, the priority-RAM mixer, analogue controls.
  * Runs on a 32 MB SDRAM module: the road and sprite graphics are read from DDR3

* **`Arcade-JalecoMS32_20260919.rbf`**
  * P-47 Aces' slowdown and pitch-bending resolved
  * Gratia slowdown fixed
  * The Game Paradise: Graphical glitches from the ROZ layer fixed
  * CRT adjust: H-Size, H-Position, V-Shift
  * Pause button; OSD Reset works; Stereo Mix option; keyboard 5 and 6 insert coins
  * Core name on the device is `JalecoMS32` (see Installation)

* **`Arcade-JalecoMS32_20260913.rbf`** **Alpha**
  * First release
  * Sound: Good in Desert War and Tetris Plus 2
  * Sound commands no longer lost: the V70 waits 40 us after each one, as MAME does. Before this
    Hayaoshi Quiz Grand Champion Taikai was silent and The Game Paradise made only occasional sounds
  * Games appear playable
  * Keyboard controls map to Mahjong keys
  * NVRAM, DIP menus, HDMI rotation/flip 180

## Games

The goal is the MegaSystem 32 sets in MAME's `ms32.cpp` that fit a 32 MB SDRAM module (`docs/ROADMAP.md`, "Game scope"),
and F-1 Super Battle, which has a core file of its own.

### Game Notes

F-1 Super Battle has analogue inputs - left stick x-axis is bound to steering, and both the left and right sticks y-axis is the accelerator when pushed up. Brake is digital. Shifter is a toggle.

| | |
|-|-|
| ![F-1 Super Battle title](docs/screenshots/f1superb/20260926_212526-screen.png) | ![F-1 Super Battle attract](docs/screenshots/f1superb/20260926_212608-screen.png) |
| ![F-1 Super Battle race](docs/screenshots/f1superb/20260926_212618-screen.png) | ![F-1 Super Battle ranking](docs/screenshots/f1superb/20260926_212640-screen.png) |

The mahjong sets support keyboard with MAME's default keys:
* A-N for the tiles
* Left Ctrl - Kan
* Left Alt - Pon
* Space - Chi
* Left Shift - Reach
* Z - Ron
* 1 - Start (joystick Start works too). 
* 5 - Coin 1, 6 - Coin 2

### Supported

| Name | Year | Manufacturer | Key | Notes |
|-|-|-|-|-|
| Tetris Plus (ver 1.0) | 1995 | Jaleco / BPS | SS92046-01 | Playable |
| P-47 Aces (ver 1.1) | 1995 | Jaleco | SS92048-01 | Attract mode runs on the board |
| The Game Paradise - Master of Shooting! (ver 1.0) | 1995 | Jaleco | SS91022-10 | ROT270. Attract mode runs on the board |
| Hayaoshi Quiz Grand Champion Taikai | 1994 | Jaleco | SS92046-01 | Attract mode runs on the board |
| Tetris Plus 2 (ver 1.0, MegaSystem 32 Version) | 1997 | Jaleco | SS91022-10 | Swapped vblank/field interrupts. Attract mode runs on the board; sound good |
| Hayaoshi Quiz Nettou Namahousou (ver 1.5) | 1994 | Jaleco | SS92046-01 | |
| Best Bout Boxing (ver 1.3) | 1994 | Jaleco | SS92046-01 | 17 MB of sprites: mod byte selects a 25-bit sprite mask |
| Desert War - Wangan Sensou (ver 1.0) | 1995 | Jaleco | SS91022-10 | ROT270. Sound good |
| Gratia - Second Earth (ver 1.0) | 1996 | Jaleco | SS92047-01 | |
| World PK Soccer V2 (ver 1.1) | 1996 | Jaleco | SS92046-01 | Swapped vblank/field interrupts |
| Idol Janshi Suchie-Pai II (ver 1.1) | 1994 | Jaleco | SS92048-01 | Mahjong keys from a keyboard, checked on the board |
| Mahjong Angel Kiss (ver 1.0) | 1995 | Jaleco | SS92047-01 | Mahjong keys from a keyboard |
| Ryuusei Janshi Kirara Star (ver 1.0) | 1996 | Jaleco | SS92047-01 | Mahjong keys from a keyboard |
| Vs. Janshi Brandnew Stars (Ver 1.1, MegaSystem 32 Version) | 1997 | Jaleco | SS92046-01 | Mahjong keys from a keyboard |
| F-1 Super Battle | 1994 | Jaleco | SS92046-01 | Core file `JalecoMS32F1`. Wheel on the left stick (or the d-pad); accelerator on either stick pushed up, or button for full throttle |

### Out of scope for now

| MAME description | Why |
|-|-|
| Vs. Janshi Brandnew Stars (dual screen) | Different driver (`bnstars.cpp`) |

## Hardware

| Chip | Function | Status |
|-|-|-|
| NEC V70 | Main CPU, 20 MHz | Vendored `s32_v60` with a 32-bit bus adapter; runs `tetrisp` on the board |
| System controller | CRTC, interrupts, timer | Written |
| Tilemaps, ROZ, sprites, mixer | Video | Written, pixel-exact against MAME
| Cartridge decryption chip | Tile ROM encryption | Decrypted in the download path |
| Jaleco FPU (x2) | F-1 Super Battle's maths coprocessors | Written from MAME's `jalfpu` |
| Z80 | Sound CPU, 8 MHz | Vendored |
| YMF271 | FM + PCM sound | Vendored Seibu SPI core. Spectrum correlates with MAME, RMS within 2% |

### Floorplan

Where the logic sits on the Cyclone V, read from the compiled design with `scripts/floorplan.py` (blocks defined in `scripts/floorplan.json`). One cell per LAB, M10K or DSP site, coloured by the block owning most of it, brighter when fuller. The thin columns are M10K and DSP; the empty area at the top right is the HPS; grey is the MiSTer framework. LUT counts are combinational cells, two per ALM.

Revision `MS32`:

![Floorplan of MS32](docs/floorplan/MS32.png)

Revision `MS32F1`:

![Floorplan of MS32F1](docs/floorplan/MS32F1.png)

## Installation

* Take the latest `*.rbf` and put it in `_Arcade/cores`, renamed without the `Arcade-` prefix:
  `Arcade-JalecoMS32_20260919.rbf` becomes `JalecoMS32_20260919.rbf`. The `.mra` files look for
  `JalecoMS32`
* Take the `*.mra` files from `releases/` and `releases/_alternatives/` and put them in `_Arcade`
* `releases/unsupported/` holds sets with a known game-breaking fault (World PK Soccer V2, see Status)
* Put the MAME ROMs in `games/mame`

## Status

Initial release. Much untested.

* World PK Soccer V2 has an issue with the kick/ball interface and errors in-game
* The games' Flip Screen DIP is not implemented and is commented out of the `.mra` files. Flip 180
  in the OSD turns the HDMI output only
* Now and then the core leaves the MiSTer in a state where a reboot is required
* F-1 Super Battle:
  * The link board (several cabinets racing each other) is not emulated
* The Game Paradise: against footage of the real board
  ([PCB #7 The Game Paradise! (Game Tengoku)](https://www.youtube.com/watch?v=GCWV1hdBEBc)), the
  graphics are not authentic in places, the shadows especially. The ship standing still in the
  attract's gameplay section is authentic: the board does the same.

### Todo

- [ ] Hiscore
- [ ] DIP Flipscreen
- [ ] F-1 Super Battle: a Gear option, Toggle or Hold for Low, as jtoutrun has
- [ ] F-1 Super Battle: an optional on-screen HI/LO gear indicator, drawn over the output as the
      Seta core draws its crosshairs

### Resource usage

`MS32` as released in `Arcade-JalecoMS32_20261027.rbf`, on the DE10-nano's Cyclone V 5CSEBA6,
speed grade 7; clk_sys setup slack +0.877 ns:

| resource | used | available |
| --- | --- | --- |
| Logic (ALMs) | 35,469 (85%) | 41,910 |
| Block memory bits | 4,151,961 (73%) | 5,662,720 |
| RAM blocks | 531 (96%) | 553 |
| DSP blocks | 58 (52%) | 112 |
| PLLs | 3 | 6 |

`MS32F1` (F-1 Super Battle) as released in `Arcade-JalecoMS32F1_20261027.rbf`: 39,272 ALMs (94%),
549 of 553 RAM blocks; every clock meets timing, the HDMI output registers held in a placement region (`MS32F1.qsf`).

Block count, not bits, is the limit: an M10K holds 1024 words of up to 10 bits (256 of up to 40),
and each inferred RAM takes whole blocks, so a 48-entry register file costs the same block as a
1,024-word table. Per RAM, from the Fitter RAM Summary of commit `02fc1b1`, less the object RAM that
`78760b1` moved to SDRAM, with the ROZ cache as `102bffd` builds it (the `02fc1b1` rows summed to 564
against that fitter's device total of 553):

| RAM | words × width | M10K |
|---|---|---|
| Work RAM | 32,768 × 32 | 128 |
| Palette, RG words | 32,768 × 16 | 64 |
| Palette, B words | 32,768 × 16 | 64 |
| ROZ VRAM | 32,768 × 16 | 64 |
| Framework scaler (`ascal`) | various | 41 |
| YMF271 (22 small RAMs and ROMs, one block or more each) | various | 25 |
| TX VRAM | 8,192 × 16 | 16 |
| BG VRAM | 8,192 × 16 | 16 |
| Z80 RAM | 16,384 × 8 | 16 |
| Line buffers (TX, BG, ROZ, sprite line), DDR3 mux FIFO | various | 14 |
| NVRAM | 8,192 × 8 | 8 |
| Program ROM cache | 1,024 × 72 | 8 |
| Priority RAM | 8,192 × 8 | 8 |
| Framework OSD (HDMI, VGA), shadow mask | various | 9 |
| Object copy staging and window | various | 7 |
| Register readback | 1,024 × 32 | 4 |
| ROZ line RAM | 2,048 × 16 | 4 |
| ROZ ROM cache | 2,048 × 169 | 34 |

## AI Attestation

This core is being developed with heavy use of a frontier coding assistant.

## Verification

Not PCB-validated other than videos. MAME is the accuracy reference, with its own acknowledged uncertainties noted
where they matter: [`docs/MAME_KLUDGES.md`](docs/MAME_KLUDGES.md) lists MAME's guesses and hacks and
what the core does with each. Where Charles MacDonald measured the hardware (the notes at the top of
`ms32.cpp`), [`docs/HARDWARE_NOTES.md`](docs/HARDWARE_NOTES.md) checks the core against every point.

* Hardware facts come from the MAME driver and are verified against it.
  * The tile ROM decryption is checked byte for byte against MAME's decrypted regions
  * The CPU is diffed against a MAME bus trace of `tetrisp`'s boot, access by access
  * The video path is diffed against MAME's own screenshots of captured frames, in simulation and
    on the board
  * The whole board is diffed against MAME's frame 1200 of `tetrisp`, and its video RAMs against
    MAME's at frame 1200 of `tp2m32`
  * The sound CPU's bus is diffed against a timestamped MAME trace of `tetrisp`
  * The `.mra` files are generated from `ROM_START`

## Acknowledgements

- **Sorgelig** and the **MiSTer-devel team** for
  - the [Template_MiSTer](https://github.com/MiSTer-devel/Template_MiSTer) framework this project
    is seeded from
  - the SDRAM controller (`sdram.sv`, vendored via
    [Arcade-Jackal_MiSTer](https://github.com/MiSTer-devel/Arcade-Jackal_MiSTer), with burst-4
    reads added)
- **Charles MacDonald** for the hardware notes at the top of MAME's `ms32.cpp`: the memory map,
  mirroring, sound latches, sound reset, I/O ports and V70 details measured on a Desert War board
- **Zakk** ([zakk4223](https://github.com/zakk4223)) for the YMF271 (OPX) sound chip implementation from [Arcade-SeibuSPI_MiSTer](https://github.com/zakk4223/Arcade-SeibuSPI_MiSTer)
- **Meathax** for the V60/V70 CPU core from the Sega System 32 core,
  [meathax/s32](https://github.com/meathax/s32), and its verification suite which are derived from MAME.
- The **MAMEdev team** — in particular **David Haywood**, **Paul Priest**, **Luca Elia**, **Andrea Bogazzi** — for
  [MAME](https://github.com/mamedev/mame)'s `jaleco/ms32.cpp`, `ms32_v.cpp`, `ms32_sprite.cpp`,
  `jaleco_ms32_sysctrl.cpp` and `jalcrpt.cpp`, and **Farfetch'd** and **R. Belmont** for the V60
  core.

## Layout

Standard [Template_MiSTer](https://github.com/MiSTer-devel/Template_MiSTer) structure:

| path | contents |
| - | - |
| `sys` | MiSTer framework, vendored from the template |
| `rtl` | core source |
| `releases` | `.mra` files, and the current `.rbf` |
| `docs` | design notes and hard-won debugging lessons |
| `sim` | ModelSim and Verilator testbenches |
| `scripts` | build, capture and verification tooling |
| `debug` | reference captures from MAME used as ground truth (gitignored) |
| `roms` | your own MAME sets (gitignored, never committed) |

## License

GPL v3 or later (see `LICENSE` and `THIRD-PARTY.md`). The vendored V60/V70 core is GPL-3, and the
MiSTer framework in `sys/` is GPL-2-or-later, whose or-later clause makes the combination lawful.
The SDR SDRAM controller is Sorgelig's, GPL-3.0-or-later.

Game ROMs contain copyrighted material and are not included. Obtaining them is your
responsibility.
