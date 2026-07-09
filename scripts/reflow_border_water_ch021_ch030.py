from __future__ import annotations
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FORMAL=ROOT/'novels'/'六零边疆：我把荒漠修成粮仓'/'formal'
time_starts=('第二天','第三天','第四天','第五天','第六天','第十天','第十五天','第十九天','第二十天','第二十三天','当天','上午','中午','下午','傍晚','晚上','夜里','凌晨','第二次','第三次','第四次','十分钟后','十五分钟后','半小时后','一个小时后','过了','走出','离开','回到','这时','就在这时','早上','天亮前','第一周','第二周')
def sent_count(s): return len(re.findall(r'[。！？!?]',s))
def charlen(s): return len(re.sub(r'\s+','',s))
def is_transition(s): return s.strip().startswith(time_starts)
def is_emphasis(s):
 s=s.strip(); return charlen(s)<=7 and sent_count(s)<=1 and not any(ch.isdigit() for ch in s) and not s.startswith(('“','「','『'))
def repair_fragmentation(paras):
 out=[]; i=0
 while i<len(paras):
  if charlen(paras[i])>20:
   out.append(paras[i]); i+=1; continue
  j=i
  while j<len(paras) and charlen(paras[j])<=20: j+=1
  run=paras[i:j]
  if len(run)<12:
   out.extend(run); i=j; continue
  buf=''; pc=0
  for p in run:
   if buf and (charlen(buf)+charlen(p)>220 or pc>=8):
    out.append(buf); buf=''; pc=0
   buf+=p; pc+=1
  if buf: out.append(buf)
  i=j
 return out
def reflow(text):
 lines=text.replace('\r\n','\n').split('\n'); title=lines[0]; paras=[p.strip() for p in '\n'.join(lines[1:]).strip().split('\n\n') if p.strip()]; out=[]; buf=None; pc=0
 def flush():
  nonlocal buf,pc
  if buf is not None: out.append(buf)
  buf=None; pc=0
 for p in paras:
  if is_emphasis(p): flush(); out.append(p); continue
  if is_transition(p): flush(); buf=p; pc=1; continue
  if buf is None: buf=p; pc=1; continue
  if charlen(buf)+charlen(p)<=360 and sent_count(buf)<10 and pc<8: buf+=p; pc+=1
  else: flush(); buf=p; pc=1
 flush(); out=repair_fragmentation(out); return title+'\n\n'+'\n\n'.join(out)+'\n'
for n in range(21,31):
 files=sorted(FORMAL.glob(f'CH{n:03d}_*.md'))
 if len(files)!=1: raise SystemExit(f'chapter file count error CH{n:03d}: {len(files)}')
 p=files[0]; before=p.read_text(encoding='utf-8'); bc=len(re.sub(r'\s+','','\n'.join(before.splitlines()[1:]))); after=reflow(before); ac=len(re.sub(r'\s+','','\n'.join(after.splitlines()[1:])))
 if bc!=ac: raise SystemExit(f'content changed {p.name}: {bc}->{ac}')
 p.write_text(after,encoding='utf-8')
