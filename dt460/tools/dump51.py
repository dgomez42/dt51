"""dump51.py HEADER LANG OUT : reads a DECtalk 5.1 PH/p_xx_rom.h and writes its tables in the dump format
(name count values...), names without the language prefix and _def suffix."""
import re,sys
s=open(sys.argv[1],encoding='latin1').read(); lang=sys.argv[2]
s=re.sub(r'/\*.*?\*/','',s,flags=re.S); s=re.sub(r'//[^\n]*','',s)
defs={m.group(1):m.group(2) for m in re.finditer(r'#define\s+(\w+)\s+(-?\w+)',s)}
def val(x):
  x=x.strip()
  try: return int(x,0)
  except ValueError: return int(eval(x,{},{k:int(v,0) for k,v in defs.items() if re.match(r'-?(0x)?[0-9a-fA-F]+$',v)}))
with open(sys.argv[3],'w') as o:
  for m in re.finditer(r'const\s+(?:short|int)\s+%s_(\w+?)_def\s*\[\]\s*=\s*\{(.*?)\};'%lang,s,re.S):
    v=[val(x) for x in m.group(2).split(',') if x.strip()]
    o.write('%s %d %s\n'%(m.group(1),len(v),' '.join(map(str,v))))
