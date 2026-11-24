#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate the .mra files: every set in build_rom_image.SETS, laid out to ms32_sdram_top's map.

    python scripts/build_mra.py            -> releases/<Description>.mra
    python scripts/build_mra.py --with-capture tetrisp-title
        -> releases/_dev/<Description> + capture tetrisp-title.mra: the ROMs plus the
           capture blob as rom index 2, so the board renders that frame from the real ROMs

    python scripts/build_mra.py --dev      -> releases/<Description>.mra, and a
        releases/_dev/<Description> (RAM dump).mra twin whose <nvram> is 1,179,648
        bytes: with a DEBUG_ISSP build, scripts/dump_ram.py trigger has the core write
        the NVRAM and the video RAMs into that file (MS32.sv)

releases/_dev/ is gitignored: development .mra files stay local.

The map is ms32_sdram_top.sv's (this file repeats its bases and sizes and
checks them against that file). Each region is filled by REPEATING its ROM
data to the region size, so tile numbers past the ROM wrap the way MAME's
`% elements` does; the CPU regions are exact. Interleaves follow ms32.cpp: ROM_LOAD32_BYTE x4 for the
program (map 0001/0010/0100/1000), ROM_LOAD32_WORD x2 for sprites
(0021/2100). Rom index 1 is the mod byte: [1:0] the decryption key, bit 2
ms32_invert_lines, bit 3 ROT270, bit 4 the 25-bit sprite mask (a sprite ROM over 16 MB),
bit 5 mahjong inputs (the set's INPUT_PORTS include ms32_mahjong), bit 7 holds the V70 (capture playback). The DIP switches are
extracted from ms32.cpp's INPUT_PORTS by scripts/extract_dips.py (Seta's parser).
"""
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from build_rom_image import SETS, SET_KEY, PARENT, INVERT_LINES, ROT270, GAMES, CRCS, F1  # noqa: E402
import extract_dips  # noqa: E402
import extract_romstart  # noqa: E402


_MAME_VERSION = None


def mame_version():
    """<mameversion> of the MAME the ROM definitions are checked against, from
    `mame -version` ("0.289 (mame0289)" -> "0289"). MAME_DIR / MAME_EXE come from the
    environment, then mister.env, then ~/.mister-core.env; never typed by hand."""
    global _MAME_VERSION
    if _MAME_VERSION:
        return _MAME_VERSION
    import os
    import subprocess
    here = Path(__file__).resolve().parent.parent
    env = {}
    for f in (Path(os.environ.get("MISTER_CORE_ENV") or Path.home() / ".mister-core.env"),
              here / "mister.env"):
        if f.exists():
            for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if ln and not ln.startswith("#") and "=" in ln:
                    k, v = ln.split("=", 1)
                    env[k.strip()] = v.strip().strip('"').strip("'")
    exe = Path(os.environ.get("MAME_DIR") or env.get("MAME_DIR") or ".") / (
        os.environ.get("MAME_EXE") or env.get("MAME_EXE") or "mame.exe")
    try:
        out = subprocess.run([str(exe), "-version"], capture_output=True, text=True,
                             timeout=30).stdout
    except OSError:
        out = ""
    m = re.match(r"\s*0\.(\d+)", out)
    if not m:
        sys.exit("cannot read the MAME version from %s: set MAME_DIR / MAME_EXE. The .mra "
                 "<mameversion> is the MAME the ROM definitions are checked against." % exe)
    _MAME_VERSION = "%04d" % int(m.group(1))
    return _MAME_VERSION

# (set, region) -> bytes the ROM_LOADs actually fill; ROM_REGION can declare more (akiss's roztiles
# is a 4 MB region holding one 2 MB ROM), and MAME's region is zero past the data
_ROMS = extract_romstart.roms(extract_romstart.load())
DATA_END = {(s, r): max(o + n * {"L": 1, "B": 4, "W": 2}[k] - (o & 3 if k != "L" else 0) for _, o, k, n in parts)
            for s, regs in _ROMS.items() for r, _, parts in regs if parts}

KEY_INDEX = {"ss91022_10": 0, "ss92046_01": 1, "ss92047_01": 2, "ss92048_01": 3}
# The core's name on the device. The released .rbf keeps the repository's
# Arcade-JalecoMS32_<date>.rbf; it is renamed without "Arcade-" on install
# (README, "Installation"), and scripts/deploy.py copies it under that name.
RBF = "JalecoMS32"
# f1superb has its own Quartus revision: the road plane and the two FPUs do not fit
# beside the other sets (ROADMAP, "F-1 Super Battle")
RBF_F1 = "JalecoMS32F1"
# The .mra name is MAME's description with " / " as " - " (a file name cannot hold a
# slash); gametngk's is shortened to the name its first .mra shipped under.
NAMES = {s: g["name"].replace(" / ", " - ") for s, g in GAMES.items()}
NAMES["gametngk"] = "The Game Paradise - Master of Shooting! (ver 1.0)"
# the INPUT_PORTS block each set uses, from its GAME() line
INPUTS = {s: g["inputs"] for s, g in GAMES.items()}
# region order in the SDRAM map, with the sizes ms32_sdram_top.sv reserves. Two maps,
# as the core has: the 32 MB one every in-scope set uses, and f1superb's 64 MB one
# (8 MB of ROZ tiles, the 8 MB gfx5 road textures, a 32 MB sprite region). The
# f1superb image is 64 MB in DDR3; its SDRAM copy leaves out gfx5 and sprite.
MAP = [("maincpu", 0x000_0000, 0x200000), ("txtiles", 0x020_0000, 0x080000), ("bgtiles", 0x028_0000, 0x400000),
       ("roztiles", 0x068_0000, 0x400000), ("sprite", 0x0A8_0000, 0x1100000), ("audiocpu", 0x1B8_0000, 0x040000),
       ("ymf", 0x1BC_0000, 0x400000)]
MAP_F1 = [("maincpu", 0x000_0000, 0x200000), ("txtiles", 0x020_0000, 0x080000), ("bgtiles", 0x028_0000, 0x400000),
          ("roztiles", 0x068_0000, 0x800000), ("gfx5", 0x0E8_0000, 0x800000), ("audiocpu", 0x168_0000, 0x040000),
          ("ymf", 0x16C_0000, 0x400000), ("sprite", 0x1AC_0000, 0x2000000)]


def map_for(game):
    return MAP_F1 if game == F1 else MAP


def check_map():
    """Both maps, against the bases in ms32_sdram_top.sv: a plain wire is the same in
    both, `bigmap ? B : A` is the f1superb one and the standard one in that order."""
    src = (REPO / "rtl/memory/ms32_sdram_top.sv").read_text(encoding="utf-8")
    for m, which in ((MAP, 1), (MAP_F1, 0)):
        for name, base, _ in m:
            r = re.search(rf"BASE_{name.upper()}\s*=\s*(bigmap \? )?26'h([0-9A-Fa-f_]+)(\s*:\s*26'h([0-9A-Fa-f_]+))?", src)
            assert r, name
            got = r.group(4) if (r.group(1) and which) else r.group(2)
            assert int(got.replace("_", ""), 16) == base, (name, base, got)


def region_xml(region, size, parts, crc):
    """<part>/<interleave> elements for one region as the download stream expects it.
    Every part carries its CRC from ROM_START: MiSTer finds a file by it when the name is not
    at the zip's top level -- a merged parent zip keeps a clone's files under <clone>/, and
    drops the ones equal to the parent's (tp2m32 in tetrisp2.zip)."""
    kinds = {k for _, _, k in parts}
    def c(fn):
        return f' crc="{crc[fn]:08x}"' if fn in crc else ""
    if kinds == {"L"}:
        parts_sorted = sorted(parts, key=lambda p: p[1])
        rom_len = sum(1 for _ in parts_sorted)   # not the length; repeat count derived below
        one = "".join(f'      <part name="{fn}"{c(fn)}/>\n' for fn, off, _ in parts_sorted)
        return one
    if kinds == {"B"}:
        by_off = sorted(parts, key=lambda p: p[1])
        maps = {0: "0001", 1: "0010", 2: "0100", 3: "1000"}
        return '      <interleave output="32">\n' + "".join(
            f'        <part name="{fn}"{c(fn)} map="{maps[off & 3]}"/>\n' for fn, off, _ in by_off) + "      </interleave>\n"
    if kinds == {"W"}:
        # pairs at offsets (4k, 4k+2): each pair one interleave group
        groups = {}
        for fn, off, _ in parts:
            groups.setdefault(off & ~3, []).append((off & 3, fn))
        out = ""
        for base in sorted(groups):
            g = dict(groups[base])
            out += '      <interleave output="32">\n'
            out += f'        <part name="{g[0]}"{c(g[0])} map="0021"/>\n'
            out += f'        <part name="{g[2]}"{c(g[2])} map="2100"/>\n'
            out += "      </interleave>\n"
        return out
    raise ValueError(f"{region}: mixed part kinds {kinds}")


def esc(s):
    return escape(str(s), {'"': "&quot;"})


def uses_mahjong(game):
    """True when the set's INPUT_PORTS reach ms32_mahjong through PORT_INCLUDEs."""
    blocks = extract_dips.load()
    seen, todo = set(), [INPUTS[game]]
    while todo:
        name = todo.pop()
        if name == "ms32_mahjong":
            return True
        if name in seen or name not in blocks:
            continue
        seen.add(name)
        todo += re.findall(r"PORT_INCLUDE\(\s*(\w+)\s*\)", blocks[name])
    return False


# MiSTer's OSD draws a DIP as " name:" padded to 28 columns with the value
# right-aligned (Main_MiSTer menu.cpp, MENU_ARCADE_DIP1):
#     l = 28 - strlen(value) - strlen(" name:"); while (l--) strcat(s, " ");
# l is a signed char, so a line that does not fit pads until it wraps and the
# value is pushed off the screen -- it still cycles, invisibly. Found on the
# Seta core (Arcade-Seta_MiSTer scripts/build_mra.py, osd_fit). Every line
# must satisfy 2 + len(name) + len(setting) <= 28; the tables below shorten
# MAME's wording where it does not, and anything still too long stops the build.
OSD_COLS = 28
OSD_NAME = {
    "Time (Race Mode)": "Race Time",
    "Computer's AI (VS Mode)": "CPU AI (VS)",
    "Winning Rounds (Player VS Player)": "VS Rounds",
    "After VS Mode": "After VS",
    "Endless Difficulty": "Endless Level",
}
OSD_ID = {
    "200k and every 1000k": "200k/every 1000k",
    "Normal and Puzzle Modes": "Normal & Puzzle",
}


def osd_fit(game, name, ids):
    # bbbxing: "Grute's Attacking Power" and six more like it
    name = OSD_NAME.get(name, re.sub(r"^(\w+)'s Attacking Power$", r"\1 Attack", name))
    short = [OSD_ID.get(i, i) for i in ids]
    # MAME repeats a setting now and then (f1superb's Region lists Europe
    # twice); only a clash the shortening made is an error
    if len(set(short)) < len(set(ids)):
        sys.exit(f"{game}: dip {name!r}: settings are not distinct after shortening")
    ids = short
    bad = [i for i in ids if 2 + len(name) + len(i) > OSD_COLS]
    if bad:
        sys.exit(f"{game}: dip {name!r} = {bad} is wider than the OSD's {OSD_COLS} columns "
                 f"(2 + name + setting) -- add a shorter form to OSD_NAME or OSD_ID")
    return name, ids


def switches_xml(game):
    """<switches> for the DSW word at 0xFCC00010: MS32.sv takes index 254 as four
    bytes, low first, so bit b of the word is dip bit b. A bit no switch covers
    reads 1 (every DIP line is pulled up, all ports IP_ACTIVE_LOW).

    f1superb has a second bank as well, DSW2 on the MB-93159 board, read at
    0xFD0D0000. Its low byte goes in byte 3, which MAME's DSW leaves unused:
    Main_MiSTer applies defaults only to bits 0-31 (byte 3 sign-extends over
    32-63, bytes 4+ are dropped), so a bank at bit 32 would start at 1s."""
    blocks = extract_dips.load()
    missing = set()
    ports = extract_dips.parse_ports(blocks[INPUTS[game]], blocks, missing)
    if missing:
        sys.exit(f"{game}: DEF_STR missing from extract_dips: {sorted(missing)}")
    banks = [("DSW", 0)] + ([("DSW2", 24)] if game == "f1superb" else [])
    default = 0xFFFFFFFF
    if game == "f1superb":
        # DSW2 declares bits 0-3 (DIPs, default 0); MAME reads the undeclared
        # bits 4-7 as 0. Its unused bits 8-31 are the core's constant 1s.
        default &= ~(0xF0 << 24)
    dips = []
    for port, shift in banks:
        for name, mask, dflt, settings in sorted(ports[port], key=lambda d: (d[1] & -d[1])):   # OSD in bit order
            default = (default & ~(mask << shift)) | ((dflt & mask) << shift)
            if settings is None:
                continue
            bits = [b for b in range(32) if mask & (1 << b)]
            pos = [b + shift for b in bits]
            if max(pos) > 31:
                sys.exit(f"{game}: dip {name!r} lands on bit {max(pos)}; Main_MiSTer applies defaults to bits 0-31 only")
            ids = []
            for idx in range(1 << len(bits)):
                value = sum(1 << bp for j, bp in enumerate(bits) if idx & (1 << j))
                ids.append(settings.get(value, "-"))
            if any("," in i for i in ids):
                sys.exit(f"{game}: dip {name!r} has a comma in a label")
            mame_name = name
            name, ids = osd_fit(game, name, ids)
            line = f'<dip name="{esc(name)}" bits="{",".join(map(str, pos))}" ids="{esc(",".join(ids))}"/>'
            # a switch MAME does not know stays in the file, commented out, for
            # anyone who finds out what it does
            if mame_name == "Unknown":
                dips.append(f"    <!-- MAME: unknown. {line} -->")
            elif mame_name == "Flip Screen":
                # the board flip (sysctrl control bit 1) is not implemented;
                # OSD Flip 180 rotates the HDMI output only
                dips.append(f"    <!-- not implemented. {line} -->")
            else:
                dips.append(f"    {line}")
    dflt_bytes = ",".join(f"{(default >> (8 * i)) & 0xFF:02X}" for i in range(4))
    return [f'  <switches default="{dflt_bytes}" base="0">'] + dips + ["  </switches>"]


# Button names for the .mra's <buttons>, per set, FOR THE OWNER TO FILL IN from
# the manuals: the game's own names ("Shot", "Bomb"), never researched here.
# A clone without an entry takes its parent's; every set must resolve to an
# entry, so every .mra carries <buttons>. Names are POSITIONAL: entry i is pad
# button i+1 (joystick bit 4+i), which MS32.sv sends to MAME's BUTTON(i+1),
# except on f1superb (accelerator, brake, shift toggle). "-" is a button the
# game does not use: on the mahjong sets the pad buttons do nothing, the panel
# is on the keyboard. A name nobody has found stays "Button N", which
# scripts/validate_mra.py reports, so it stays visible as an open item.
# MAME's -listxml gives every joystick set here 5 buttons (the ms32 base port
# declares them all), so the count is not evidence of what a game uses.
GENERIC = ["Button 1", "Button 2", "Button 3", "Button 4", "Button 5"]
MAHJONG = ["-", "-", "-", "-", "-"]
BUTTONS = {
    # joystick sets
    "bbbxing":  ["Jab", "Body Punch", "Power Punch", "-", "-"],    # Best Bout Boxing
    "desertwr": ["Attach (Rescue)", "Take Off/Landing", "-", "-", "-"],    # Desert War
    "gametngk": ["Shot", "Bomb", "-", "-", "-"],    # The Game Paradise
    "gratia":   ["Air Shot", "Ground Bomb", "Ultimate Shot", "-", "-"],    # Gratia (and gratiaa)
    "p47aces":  ["Fire", "Bomb", "-", "-", "-"],    # P-47 Aces (and p47acesa)
    "tetrisp":  ["Rotate CCW", "Rotate CW", "-", "-", "-"],    # Tetris Plus
    "tp2m32":   ["Rotate CCW", "Rotate CW", "Bomb", "-", "-"],    # Tetris Plus 2
    "wpksocv2": ["Button 1", "Button 2", "Button 3", "Button 4", "Button 5"],    # World PK Soccer V2 (unsupported)
    # quiz sets: answer buttons
    "hayaosi2": ["Button 1", "Button 2", "Button 3", "Button 4", "Button 5"],    # Hayaoshi Quiz Grand Champion Taikai
    "hayaosi3": ["Button 1", "Button 2", "Button 3", "Button 4", "Button 5"],    # Hayaoshi Quiz Nettou Namahousou (and hayaosi3a)
    # mahjong sets: keyboard
    "suchie2":  MAHJONG,    # Idol Janshi Suchie-Pai II (and suchie2o)
    "kirarast": MAHJONG,    # Ryuusei Janshi Kirara Star (and kirarasta)
    "akiss":    MAHJONG,    # Mahjong Angel Kiss (and akissa)
    "bnstars":  MAHJONG,    # Vs. Janshi Brandnew Stars
    # driving
    "f1superb": ["Accelerator", "Brake", "Shifter"],   # F-1 Super Battle
}
# the rest of the list stays where CONF_STR's J1 line has it: the core reads
# fixed bits, so these may not move
BUTTONS_TAIL = ["Start", "Coin", "Pause", "Service", "Test"]
BUTTONS_DEFAULT = "A,B,X,Y,R,Start,Select,L"      # CONF_STR's jn line


def buttons_xml(game):
    names = BUTTONS.get(game, BUTTONS.get(PARENT.get(game)))
    if names is None:
        sys.exit(f"{game}: no BUTTONS entry for the set or its parent -- add one")
    if not 1 <= len(names) <= 5:
        sys.exit(f"{game}: BUTTONS has {len(names)} names; the core has 5 buttons")
    if any("," in n or not n.strip() for n in names):
        sys.exit(f"{game}: a BUTTONS name is empty or has a comma, which splits the list")
    # Main_MiSTer (joymapping.cpp map_joystick) takes default entries only for
    # names other than "-", so the list skips the unused button slots.
    names = list(names) + ["-"] * (5 - len(names)) + BUTTONS_TAIL
    pad = BUTTONS_DEFAULT.split(",")
    default = [d for n, d in zip(names, pad) if n != "-"]
    return [f'  <buttons names="{esc(",".join(names))}" default="{",".join(default)}"/>']


# sets kept out of the main list: a known game-breaking fault (README, Status)
UNSUPPORTED = {"wpksocv2"}


def main():
    """Writes the .mra files; returns their paths."""
    written = []
    check_map()
    caps = [a for a in sys.argv[2:]] if len(sys.argv) > 2 and sys.argv[1] == "--with-capture" else []
    dev = "--dev" in sys.argv[1:]

    for game, regions in SETS.items():
        cap = next((c for c in caps if c.split("-")[0] == game), None)
        if caps and not cap:
            continue
        by_name = {r: (size, parts) for r, size, parts in regions}
        # parents at the top of releases/, clones of an MS32 parent under
        # _alternatives/_<parent> (WORKFLOW §10); a parent in another driver
        # (tp2m32, bnstars) leaves the set a parent here
        parent = PARENT.get(game)
        if cap:
            out_dir = REPO / "releases" / "_dev"
        elif game in UNSUPPORTED:
            out_dir = REPO / "releases" / "unsupported"
        elif parent in SETS:
            out_dir = REPO / "releases" / "_alternatives" / f"_{NAMES[parent]}"
        else:
            out_dir = REPO / "releases"
        out_dir.mkdir(parents=True, exist_ok=True)
        xml = [f"<!-- Generated by scripts/build_mra.py from build_rom_image.SETS; the layout is",
               f"     {'DEVELOPMENT: the ROMs plus a capture blob on rom index 2. ' if cap else ''}",
               f"     rtl/memory/ms32_sdram_top.sv's map. Regions are filled by repeating the",
               f"     ROM data to the region size (MAME's tile-number wrap). -->",
               "<misterromdescription>",
               f"  <name>{esc(NAMES.get(game, game))}</name>",
               f"  <setname>{game}</setname>",
               f"  <year>{GAMES[game]['year']}</year>",
               f"  <manufacturer>{esc(GAMES[game]['maker'])}</manufacturer>",
               f"  <rbf>{RBF_F1 if game == F1 else RBF}</rbf>",
               f"  <mameversion>{mame_version()}</mameversion>"]
        xml.append(f"  <rotation>{'vertical (ccw)' if game in ROT270 else 'horizontal'}</rotation>")
        xml += buttons_xml(game)
        xml += switches_xml(game)
        # The mod byte always goes first (docs/LESSONS_LEARNED.md): the HPS sends roms in file order.
        key = KEY_INDEX[SET_KEY[game]]
        spr_size = by_name["sprite"][0]
        mod = (key | (0x04 if game in INVERT_LINES else 0) | (0x08 if game in ROT270 else 0)
               | (0x10 if spr_size > 0x1000000 else 0) | (0x20 if uses_mahjong(game) else 0)
               | (0x40 if game == F1 else 0) | (0x80 if cap else 0))
        xml.append(f'  <rom index="1"><part>{mod:02X}</part></rom>   <!-- mod byte: key {SET_KEY[game]}'
                   f'{", vblank/field swapped" if game in INVERT_LINES else ""}{", ROT270" if game in ROT270 else ""}{", mahjong keys" if uses_mahjong(game) else ""}{", F1 map" if game == F1 else ""}{", CPU held" if cap else ""} -->')
        zips = f"{game}.zip" + (f"|{PARENT[game]}.zip" if game in PARENT else "")
        # address: the HPS writes the image into DDR3 and ms32_rom_loader copies it to SDRAM
        # (MS32.sv, "FAST ROM LOAD"). Not for capture playback: the copy holds the video
        # path in reset, which would clear the capture's registers.
        addr = '' if cap else ' address="0x30000000"'
        xml.append(f'  <rom index="0" zip="{zips}" md5="none"{addr}>')
        pos = 0
        for region, base, rsize in map_for(game):
            if region not in by_name:
                sys.exit(f"{game}: no {region} region in SETS")
            size, parts = by_name[region]
            if pos != base:
                sys.exit(f"{game}: region {region} would start at {pos:#x}, map says {base:#x}")
            body = region_xml(region, size, parts, CRCS.get(game, {}))
            short = size - DATA_END[(game, region)]
            if short > 0:
                body += f'      <part repeat="{short:#x}">00</part>\n'
            reps, rem = divmod(rsize, size)
            note = (f", then {rem:#x} bytes of zeros (a partial repeat cannot be expressed; "
                    f"tiles past the ROM read as pen 0 here where MAME wraps)") if rem else ""
            xml.append(f"    <!-- {region}: {size:#x} bytes at {base:#x}, repeated {reps}x{note} -->")
            for _ in range(reps):
                xml.append(body.rstrip("\n"))
            if rem:
                xml.append(f'      <part repeat="{rem:#x}">00</part>')
            pos = base + rsize
        xml.append("  </rom>")
        if cap:
            blob = REPO / "debug" / cap / "capture.bin"
            data = blob.read_bytes()
            xml.append(f'  <rom index="2">   <!-- capture blob {cap}, {len(data)} bytes -->')
            xml.append("    <part>")
            xml.append("\n".join(data[i:i + 64].hex() for i in range(0, len(data), 64)))
            xml.append("    </part>")
            xml.append("  </rom>")
        if not cap:
            # NVRAM, 0x2000 bytes at 0xC0000000: downloaded after the ROM on index 4,
            # read back by the HPS when the core asks (MS32.sv, "NVRAM SAVE")
            xml.append('  <nvram index="4" size="8192"/>')
        xml.append("</misterromdescription>")
        if dev and not cap:
            dump = [l.replace('size="8192"', 'size="1179648"') for l in xml]
            dump_dir = REPO / "releases" / "_dev"
            dump_dir.mkdir(parents=True, exist_ok=True)
            dump_path = dump_dir / f"{NAMES.get(game, game)} (RAM dump).mra"
            dump_path.write_text("\n".join(dump) + "\n", encoding="utf-8", newline="\n")
            written.append(dump_path)
        text = "\n".join(xml)
        assert text.index('<rom index="1">') < text.index('<rom index="0"'), "mod byte must precede rom index 0"
        path = out_dir / (f"{NAMES.get(game, game)} + capture {cap}.mra" if cap else f"{NAMES.get(game, game)}.mra")
        path.write_text("\n".join(xml) + "\n", encoding="utf-8", newline="\n")
        print(f"{path.name}: {pos:#x} bytes streamed, key {key}")
        written.append(path)
    return written


if __name__ == "__main__":
    # scripts/validate_mra.py over what was written: generic button names are
    # reported there until BUTTONS is filled in
    import subprocess
    files = [str(f) for f in main()]
    subprocess.run([sys.executable, str(REPO / "scripts" / "validate_mra.py")] + files)
