#!/bin/bash
# regenerate.sh : rebuilds dt460/PH/p_xx_rom.c and dt460/PH/ph_setar_xx.c from the DECtalk 5.1 sources in this
# repository (dapicore/PH, shared/include, plat/win32/include, sdk/include), so the conversion can be checked or redone.
#   p_xx_rom.c    <- dapicore/PH/p_xx_rom.h [dump51.py], plus 4.62.1's obstruent amplitude tables and 4.60's f0 tables
#                    [aug51.py; 5.1 has no classic amplitude tables], laid out for the 4.60 engine [mkrom_src.py]
#   ph_setar_xx.c <- dapicore/PH/ph_setar.c + ph_sttr1/2.c + p_xx_st1.c, preprocessed per language with HLsyn off
#                    (neither HLSYN nor INTEGER: the classic Klatt path) [mkportL.py ... 5.1]
# Needs git, python3 and the llvm-mingw clang that build_dt460.sh downloads (for -E).
set -e; cd "$(dirname "$0")"; T=$(pwd); R=$(git rev-parse --show-toplevel); D=$R/dt460
CC_W=${CC:-$D/toolchain/llvm-mingw-20241119-msvcrt-ubuntu-20.04-x86_64/bin/i686-w64-mingw32-clang}
W=$(mktemp -d); trap 'rm -rf $W' EXIT
cd $R; mkdir -p $W/plat/win32inc $W/sdkinc; cp -r dapicore shared $W/; cp -r plat/win32/include/. $W/plat/win32inc/; cp sdk/include/*.h $W/sdkinc/
# the classic Klatt build: neither HLSYN nor INTEGER (coop.h insists on one of them)
cd $W; find . -depth -mindepth 1 | while read p; do b=$(basename "$p"); l=$(echo "$b" | tr A-Z a-z); if [ "$b" != "$l" ]; then mv "$p" "$(dirname "$p")/$l"; fi; done
cp $R/DAPI/*.h dapicore/include/; for f in dapicore/include/*; do l=$(echo $f | tr A-Z a-z); [ "$f" = "$l" ] || mv "$f" "$l"; done
sed -i 's|^#error "ERROR: HLSYN or INTEGER must be defined"|/* (classic Klatt build) */|' dapicore/include/coop.h
find . -type f \( -name '*.c' -o -name '*.h' \) -print0 | xargs -0 perl -pi -e 's{^(\s*#\s*include\s*")([^"]+)(")}{$1.lc($2).$3}e; s{\\}{/}g if /^\s*#\s*include/;'
cd $W/dapicore/ph
INC="-I. -I../include -I../cmd -I../lts -I../lts/chinese -I../kernel -I../vtm -I../../shared/include -I../../plat/win32inc -I../../sdkinc"
for L in "us:-DENGLISH_US -DENGLISH -DACNA" "uk:-DENGLISH_UK -DENGLISH" "sp:-DSPANISH -DSPANISH_SP" "la:-DSPANISH -DSPANISH_LA" "gr:-DGERMAN"; do l=${L%%:*}
  NM=$(case $l in us) echo "US English";; uk) echo "UK English";; sp) echo "Castilian Spanish";; la) echo "Latin American Spanish";; gr) echo "German";; esac)
  python3 $T/dump51.py p_${l}_rom.h $l $W/rom51_$l.txt
  python3 $T/aug51.py $W/rom51_$l.txt $T/rom4621_$l.txt $T/rom460_$l.txt $W/romA_$l.txt
  python3 $T/mkrom_src.py $W/romA_$l.txt $T/rom460_$l.txt $D/PH/p_${l}_rom.c "DECtalk 5.1 $NM ROM tables (dapicore/PH/p_${l}_rom.h), with the obstruent amplitude tables from 4.62.1 and the f0 tables from 4.60 (dt460/tools/aug51.py)"
  $CC_W -E -P -x c -DNDEBUG -DWIN32 -D_WINDOWS -Di386 -DBLD_DECTALK_DLL ${L#*:} $INC ph_setar.c > $W/S_$l.c
  python3 $T/mkportL.py $l $W/S_$l.c $D/PH/ph_setar_$l.c 5.1
done
echo "regenerated; git diff dt460/PH shows any difference from the committed files"
