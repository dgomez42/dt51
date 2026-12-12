"""aug51.py DUMP51 DUMP4621 TEMPLATE460 OUT
DECtalk 5.1 has no classic (non-HLsyn) amplitude tables: its p_amp is never set, so without HLsyn the frication and
burst amplitudes A2-AB had no source. Takes ptram/malamp/femamp (the obstruent amplitude blocks) from DECtalk 4.62.1,
and the f0 tables (f0segtars, f0glstp, f0_phrase_position, f0_stress_level), which 5.1 keeps in its intonation code,
from DECtalk 4.60. Everything else stays 5.1's own."""
import sys
def load(f):
  R={}
  for l in open(f):
    p=l.split(); R[p[0]]=[int(x) for x in p[2:]]
  return R
V=load(sys.argv[1]); A=load(sys.argv[2]); T=load(sys.argv[3])
W=len(V['inhdr']); WA=len(A['inhdr']); N=len(T['inhdr'])
pad=lambda a,w: (a+[0]*w)[:w]
V['ptram']=pad(A['ptram'][:min(WA,W)],W); V['malamp']=A['malamp']; V['femamp']=A['femamp']
V['f0segtars']=pad(T['f0segtars'],W)
for k in ['f0glstp','f0_phrase_position','f0_stress_level']: V[k]=T[k]
order=['inhdr','mindur','burdr','f0segtars','begtyp','endtyp','place','featb','maltar','femtar','maldip','femdip','ptram','malamp','femamp','plocu','maleloc','femloc','f0glstp','f0_phrase_position','f0_stress_level']
with open(sys.argv[4],'w') as o:
  for k in order: o.write('%s %d %s\n'%(k,len(V[k]),' '.join(map(str,V[k]))))
