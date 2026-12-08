# usage: python3 -I validate.py chunks/chunkK.json out/chunkK.json
import json,re,sys
src=json.load(open(sys.argv[1])); out=json.load(open(sys.argv[2]))
ALLOWED=set("АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯабвгґдеєжзиіїйклмнопрстуфхцчшщьюя")
bad=0
def toks(s): return sorted(re.findall(r'\{[^{}]*\}|</>|<[a-z]>|\r\n|\n|\t',s))
for it in src:
    k=str(it['id']); e=it['en']
    if k not in out: print('MISSING',k,repr(e[:60])); bad+=1; continue
    t=out[k]
    if not isinstance(t,str) or not t.strip() and e.strip(): print('EMPTY',k); bad+=1; continue
    if toks(e)!=toks(t): print('TOKENS',k,toks(e),'!=',toks(t)); bad+=1
    for c in t:
        if ord(c)>127 and c not in ALLOWED: print('CHAR',k,repr(c)); bad+=1; break
    if re.search('[ыэъёЫЭЪЁ]',t): print('RUSSIAN LETTER',k); bad+=1
extra=set(out)-{str(i['id']) for i in src}
if extra: print('EXTRA ids',list(extra)[:10]); bad+=1
print('problems:',bad,'of',len(src))
