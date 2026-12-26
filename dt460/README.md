# DECtalk 5.1 on the DECtalk 4.60 engine

This folder builds a `dectalk.dll` with DECtalk 5.1's own phoneme tables and target/transition rules, run by the
DECtalk 4.60 engine with the classic sound:

- 4.60 text parser, 4.0 intonation and timing, Digital phoneme entry (the Fonix phoneme restrictions are gone);
- voice definitions from the DECtalk user guide;
- singing at exactly A = 440 Hz with smooth glides, and the correct pitch offset;
- classic Klatt synthesizer (no HLsyn), classic tilt; BF, BR and LA all work;
- head size that changes smoothly from 65 to 145: each voice keeps its own loudness at every head size, without
  clipping or squawks, and the default voices sound exactly as before;
- a speaking rate from 20 to 960 words a minute: the phonetics work between 75 and 180 and faster or slower speech
  plays the same frames shorter or longer, so fast speech no longer slurs and slow speech adds no extra phrase breaks;
  sung notes keep their length at any rate;
- US English, UK English, Castilian Spanish, Latin American Spanish and German; 11 or 10 kHz;
- no licence check.

5.1's own wrapper is the FonixTalk multi-language design (each language a separate module) and cannot drive the
4.60 engine, so the build uses the 4.60 engine's own API. The rest of this repository is untouched.

## Building

On Linux x86_64 (or WSL, or Docker), from this folder:

```
./build_dt460.sh            # all five languages, 11 kHz
./build_dt460.sh us --rate 10
```

The script downloads llvm-mingw 20241119 once (checksum checked) and writes `out_dt460/<lang>/<rate> kHz/dectalk.dll`
with the dictionary next to it. The same tree and toolchain give the same DLL, byte for byte.
`dic_dt460/dtalk_us.dic` is an expanded American dictionary; replace any `.dic` with your own 4.60-format one.

## How 5.1's tables were converted

`tools/regenerate.sh` rebuilds `PH/p_xx_rom.c` and `PH/ph_setar_xx.c` from `dapicore/PH` and checks nothing else is
needed. Three things in 5.1 had to be handled:

- **No classic amplitude tables.** 5.1 only drives frication and burst amplitudes through HLsyn: its non-HLsyn code
  reads a table pointer that is never set. The obstruent amplitude tables (A2-AB) come from DECtalk 4.62.1, and the
  f0 tables, which 5.1 keeps in its intonation code, from 4.60 (`tools/aug51.py`).
- **Locus index masked to 8 bits.** With 71 phonemes per row, 5.1's `plocu()` index runs past 255, so later rows
  read the wrong locus (for example "on" sounding like "om"). The converted code uses the 4.60 row width, unmasked.
- **HLsyn-only writes.** 5.1 writes the HLsyn tongue-body parameter even with HLsyn off; on the classic engine that
  wrote past the parameter array and cut speech short. Those writes are dropped. 5.1's Spanish non-HLsyn code also
  used a variable it never declared; it is declared in the converted file.

## NVDA add-on

```
nvda_dt460/make_addon.sh dectalk51 "DECtalk 5.1 (4.60 engine)" 1.0 "$PWD/out_dt460/us/11 kHz/dectalk.dll" $PWD/dic_dt460/dtalk_us.dic $PWD/dectalk51.nvda-addon
```

The DLL runs in `dthost.exe`, a small 32-bit helper, so the add-on works with 64-bit NVDA 2026.1 and later.
