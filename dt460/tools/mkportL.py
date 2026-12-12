"""mkportL.py LANG(us|uk|sp|la|gr) PREPROCESSED_ph_setar.c OUT.c [VERSION]   (VERSION 4.62.1, 4.63 or 5.1)
Translates the 4.62.1 or 4.63 (multi-language) target/transition code of one language onto the DECtalk 4.60 phoneme
numbering and ROM table layout, so the 4.60 engine runs that version's own phsettar() for that language.
PREPROCESSED = the version's PH/ph_setar.c run through the C preprocessor with that language's build defines."""
import re,sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from fsplit import split
L,SRC,OUT=sys.argv[1:4]; VER=sys.argv[4] if len(sys.argv)>4 else '4.62.1'; ROMDIR=sys.argv[5] if len(sys.argv)>5 else None
if VER=='4.62.1':
    PFX={'us':0x1E,'uk':0x1D,'gr':0x1C,'sp':0x1B,'la':0x1A,'fr':0x19}
    W={'us':59,'uk':57,'gr':61,'sp':39,'la':39}[L]      # row width in the version's tables
elif VER=='4.63':
    PFX={'us':0x01,'uk':0x02,'gr':0x03,'sp':0x04,'la':0x05,'fr':0x06,'it':0x08}
    W={'us':59,'uk':57,'gr':62,'sp':39,'la':39}[L]
else:   # 5.1
    PFX={'us':0x01,'uk':0x02,'gr':0x03,'sp':0x04,'la':0x05,'fr':0x06,'it':0x08,'jp':0x09,'ch':0x0A,'kr':0x0B,'he':0x0C}
    W={'us':71,'uk':57,'gr':62,'sp':39,'la':39}[L]
N={'us':57,'uk':57,'gr':56,'sp':39,'la':39}[L]          # phonemes per row in the 4.60 layout
NAME={'us':'US English','uk':'UK English','gr':'German','sp':'Castilian Spanish','la':'Latin American Spanish'}[L]
P=PFX[L]; OTHER=[k for k in PFX if k!=L]
F=split(SRC)
want=[L+'_gettar',L+'_special_coartic',L+'_spec_coart',L+'_forw_smooth_rules',L+'_back_smooth_rules',L+'_special_rules',
      'setloc','vv_coartic_across_c','shrdur','phsettar','getbegtar','getendtar','make_dip','init_variables']
want=[w for w in want if w in F]
# helper functions of this language that the code calls (e.g. span_spec_coart)
while True:
    body='\n'.join(F[w] for w in want)
    extra=[f for f in F if f not in want and re.search(r'\b%s\s*\('%f,body) and not re.match(r'(%s)_'%'|'.join(OTHER),f)
           and f not in ('phsettar','place','begtyp','endtyp','ptram','burdr','plocu')]
    if not extra: break
    print('helpers',extra); want+=extra
s='\n\n'.join(F[w] for w in want)
def block_end(s,j):
    d=0;k=j
    while True:
        if s[k]=='{': d+=1
        elif s[k]=='}':
            d-=1
            if d==0: return k
        k+=1
# 5.1: a branch for several languages at once, if((tmp == 0x0A<<8)||(tmp == 0x0B<<8)): one code, ours if it is there
def _multi(m):
    codes=[int(c,16) for c in re.findall(r'0x([0-9A-Fa-f]{1,2})\s*<<\s*8',m.group(0))]
    return 'if(tmp == 0x%02X<<8)'%(P if P in codes else codes[0])
s=re.sub(r'if\s*\(\s*\(\s*tmp\s*==\s*0x[0-9A-Fa-f]{1,2}\s*<<\s*8\s*\)(?:\s*\|\|\s*\(\s*tmp\s*==\s*0x[0-9A-Fa-f]{1,2}\s*<<\s*8\s*\))+\s*\)',_multi,s)
# language branch chains: if(tmp == 0xNN<<8){..} else if(tmp == 0xMM<<8){..} ... -> keep only this language's block
cond=re.compile(r'if\s*\(\s*tmp\s*==\s*\(?\s*0x([0-9A-Fa-f]{1,2})\s*<<\s*8\s*\)?\s*\)\s*')
out='';i=0;nch=0
while True:
    m=cond.search(s,i)
    if not m: out+=s[i:]; break
    out+=s[i:m.start()]; blocks={}; j=m.end(); lang=int(m.group(1),16)
    while True:
        assert s[j]=='{',s[j-80:j+20]
        k=block_end(s,j); blocks[lang]=s[j:k+1]; j=k+1
        m2=re.compile(r'\s*else\s+'+cond.pattern).match(s,j)
        if not m2:
            m3=re.compile(r'\s*else\s*\{').match(s,j)
            if m3:
                j2=m3.end()-1; k=block_end(s,j2); blocks['else']=s[j2:k+1]; j=k+1
            break
        lang=int(m2.group(1),16); j=m2.end()
    out+='if(tmp == 0)\n'+blocks.get(P,blocks.get('else','{ }')); i=j; nch+=1
s=out
# phone codes: drop this language's prefix (other languages no longer occur)
s=re.sub(r'\(\(\s*0x0*%X<<8\)\s*\|\s*(\d+)\s*\)'%P,r'\1',s)
s=s.replace('0x01E00','0') if VER=='4.62.1' else s.replace('0x00100','0')   # the silence phone (US prefix) -> 0
# another language's phone code can never occur in this language's allophone stream (4.62.1 compared with it anyway)
s=re.sub(r'\(\(\s*0x([0-9A-Fa-f]{1,2})<<8\)\s*\|\s*(\d+)\s*\)',lambda m:'(-1 /* phone 0x%s00|%s: another language\'s phone, never matched */)'%(m.group(1),m.group(2)),s)
s=re.sub(r'all_featb\[\((.+?)\)>>8\]\[\(.+?\)&0x00ff\]',r'featb[(\1)&0xff]',s)
# 5.1 reads the tables through the speaker's ROM set: pDph_t->cur_speaker[lang]->table[i] -> table[i]
def _bal(s,i,o,c):
    d=0
    for k in range(i,len(s)):
        if s[k]==o: d+=1
        elif s[k]==c:
            d-=1
            if d==0: return k
while 'pDph_t->cur_speaker[' in s:
    i=s.index('pDph_t->cur_speaker['); j=_bal(s,i+len('pDph_t->cur_speaker'),'[',']')
    m=re.match(r'\s*->\s*(\w+)',s[j+1:]); name=m.group(1); k=j+1+m.end()
    if s[k:k+1]=='[':
        e=_bal(s,k,'[',']'); s=s[:i]+'%s[%s]'%(name,s[k+1:e])+s[e+1:]
    else: s=s[:i]+name+s[k:]
s=re.sub(r'\b%s_(place|begtyp|endtyp|burdr|ptram|plocu)\b'%L,r'\1',s)
s=re.sub(r'\b(begtyp|endtyp|place|burdr|ptram|plocu)\s*\(',r'TAB_\1(',s)
s=re.sub(r'\b(begtyp|endtyp|place|burdr|ptram|plocu)\s*\[',r'TAB_\1(',s) if False else s
s=s.replace('inh_timing(phTTS, pDphsettar->phcur)','inhdr[pDphsettar->phcur]')
s=re.sub(r'\s*extern\s+(const\s+)?short\s+(place|begtyp|endtyp|burdr|ptram|plocu|featb)\s*\[\]\s*;','',s)
# 4.63 keeps "cite it" (citation mode, or slow speech) in pDph_t; the 4.60 engine works it out in ph_aloph.c the same way
s=s.replace('pDph_t->Cite_It','CITE_IT(phTTS)')
s=s.replace('phTTS->bInTypingMode','IN_TYPING_MODE(phTTS)')
if W!=N:
    s=re.sub(r'(pphotr\s*=\s*\(npar(?:\s*-\s*1)?\)\s*\*\s*)\(?%d\)?\s*;'%W,r'\g<1>%d;'%N,s)
    s=re.sub(r'(TAB_plocu\(\s*\(fonobst\s*\+\s*\(\(?)%d(\)?\s*\*)'%W,r'\g<1>%d\2'%N,s)
# 5.1 masked the locus index to 8 bits (its plocu() macro), but with 71 phonemes per row the index runs past 255,
# so later rows read the wrong locus (e.g. "on" sounding like "om"): use the 4.60 row width, unmasked
s,nLoc=re.subn(r'plocu\[\(\(fonobst \+ \(\(?%d\)? \* \(sontyx - 1\) \) \)\)&0x00FF\]'%W,'plocu[fonobst + %d * (sontyx - 1)]'%N,s)
if VER=='5.1' and W!=N: assert nLoc>=1, 'locus index pattern not found'
s=re.sub(r'\s*pDph_t->param\[1[78]\]\.tspesh\s*=\s*[\w]+\s*;','',s)
# 4.63 writes the HLsyn tongue-body parameter (param[22], PTONGUEBODY) even with HLsyn off. The 4.60 engine's parameter
# array ends at param[18] (classic synthesizer), so those writes landed past its end and corrupted the phoneme data
# (the same fault as the 4.99 setar ports). The classic synthesizer has no such parameter: drop them.
s,nTB=re.subn(r'pDph_t->param\[(19|2[0-9])\]\.\w+\s*=\s*[^;]+;','/* (HLsyn tongue-body parameter: not in the classic synthesizer) */ ;',s)
s=re.sub(r'if\s*\(pDph_t->malfem == 1\)\s*\{\s*pDph_t->p_locus = \(short \*\)(?:%s_)?maleloc;\s*\}\s*else\s*\{\s*pDph_t->p_locus = \(short \*\)(?:%s_)?femloc;\s*\}'%(L,L),'',s)
# 4.62.1 masked the allophone INDEX (not the phone) to find the language before special_coartic, so no language matched
s=re.sub(r'tmp\s*=\s*(nfone|pDph_t->nphone)\s*&\s*0x1F00;','tmp = 1; /* '+VER+' tested the index, not the phone, here: no language matched */',s)
# the per-language ROM table switch in X_gettar (the engine has selected this language's tables already)
for pat in [r'if\s*\(\s*0x0*%X\s*!=\s*pDph_t->last_lang\s*\)'%P, r'if\s*\(\s*tmp\s*!=\s*pDph_t->last_lang\s*\)']:
    m=re.search(pat,s)
    if m: k=block_end(s,s.index('{',m.end())); s=s[:m.start()]+'/* (%s selected the %s tables here; the engine has selected them already) */'%(VER,NAME)+s[k+1:]
# all_gettar[phone>>8](phTTS, phone) -> X_gettar(phTTS, phone)
while '((all_gettar[' in s:
    i=s.find('((all_gettar['); d=0; k=i
    while True:
        if s[k]=='(': d+=1
        elif s[k]==')':
            d-=1
            if d==0: break
        k+=1
    m=re.search(r'\]\)\(\(phTTS\),\((.*)\)\)\)$',s[i:k+1]); s=s[:i]+'%s_gettar(phTTS,('%L+m.group(1)+'))'+s[k+1:]
# 5.1's Spanish non-HLsyn amplitude code uses begtypnex without declaring it (Fonix only built the HLsyn path)
m=re.search(r'\bint\s+%s_gettar\s*\([^)]*\)\s*\{'%L,s)
if m and 'begtypnex' in s[m.end():] and not re.search(r'\bshort\s+begtypnex\b',s[m.end():block_end(s,m.end()-1)]):
    s=s[:m.end()]+'\n short begtypnex; /* (declared here: '+VER+' used it undeclared on the non-HLsyn path) */'+s[m.end():]
s=re.sub(r'^(short|int|void) (%s_\w+|getbegtar|getendtar|gettar)\b'%L,r'static \1 \2',s,flags=re.M)
for o in OTHER: assert not re.search(r'\b%s_\w+\s*\('%o,s), (o,re.search(r'\b%s_\w+\s*\('%o,s).group(0))
for t in ["all_","last_lang","<<8"]:
    if t in s: i=s.find(t); print("LEFT",repr(s[i-300:i+100])); sys.exit(1)
protos=[]
# another language's ROM table used by this language's code (4.63 Spanish reads la_place): a private copy of it
for o,t in sorted(set(re.findall(r'\b(%s)_(place|featb|begtyp|endtyp|burdr|ptram|inhdr)\b'%'|'.join(OTHER),s))):
    assert ROMDIR, 'needs ROMDIR for %s_%s'%(o,t)
    vals=[l.split()[2:] for l in open('%s/rom_%s.txt'%(ROMDIR,o)) if l.split()[0]==t][0]
    protos.append('static const short %s_%s[] = { %s };\t/* %s %s table (the code reads it) */'%(o,t,', '.join(vals),VER,o.upper()))
for w in want:
    if w=='phsettar': continue
    h=F[w].split('{')[0].strip(); h=re.sub(r'^(?:static\s+)?','static ',h); protos.append(' '.join(h.split())+';')
# file-scope scalars of 4.62.1's ph_setar.c that this language's code uses
src=open(SRC).read()
for m in re.finditer(r'^(?:static\s+)?(short|int|char)\s+(\w+)\s*;\s*$',src,flags=re.M):
    if re.search(r'\b%s\b'%m.group(2),s) and not re.search(r'\b(short|int|char)\s+%s\b'%m.group(2),s):
        protos.insert(0,'static %s %s;\t/* file-scope variable in %s ph_setar.c */'%(m.group(1),m.group(2),VER))
hdr='''/* DECtalk %s %s target/transition code (PH/ph_setar.c, ph_sttr2.c, p_%s_st1.c of this tree), translated onto
 * the DECtalk 4.60 phoneme numbering and ROM table layout (%d phonemes per parameter row) and linked into the 4.60
 * engine in place of its own phsettar(). Generated by tools/dt460/mkportL.py - edit the generator, not this file. */
#include "ph_def.h"
extern short featb[], place[], begtyp[], endtyp[], inhdr[], burdr[], ptram[], plocu[], parini[], divtab[];
extern char partyp[];
#define TAB_begtyp(p) (begtyp[(p)&0xff])
#define TAB_endtyp(p) (endtyp[(p)&0xff])
#define TAB_place(p)  (place[(p)&0xff])
#define TAB_burdr(p)  (burdr[(p)&0xff])
#define TAB_ptram(p)  (ptram[(p)&0xff])
#define TAB_plocu(i)  (plocu[(i)])
#define phone_feature(d,p) (featb[(p)&0xff])
#ifdef TYPING_MODE
#define IN_TYPING_MODE(h) ((h)->bInTypingMode)
#else
#define IN_TYPING_MODE(h) 0
#endif
#define CITE_IT(h) (((((h)->pKernelShareData->modeflag & MODE_CITATION) && ((PDPH_T)(h)->pPHThreadData)->docitation)) || (h)->pKernelShareData->sprate < 100)
'''%(VER,NAME,L,N)+'\n'.join(protos)+'\n\n'
open(OUT,'w').write(hdr+s+'\n')
print(L,'functions',want,'branch chains',nch,'hlsyn param writes dropped',nTB)
