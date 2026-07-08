from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORMAL = ROOT / 'novels' / '六零边疆：我把荒漠修成粮仓' / 'formal'

time_starts = ('第二天','当天','上午','中午','下午','傍晚','晚上','夜里','凌晨','第二次','十分钟后','十五分钟后','半小时后','一个小时后','过了','走出','离开','回到','这时','就在这时','早上','五点','六点','七点','八点','九点','十点')


def sent_count(s: str) -> int:
    return len(re.findall(r'[。！？!?]', s))


def charlen(s: str) -> int:
    return len(re.sub(r'\s+', '', s))


def is_dialogue(s: str) -> bool:
    s = s.strip()
    return s.startswith(('“','「','『','【')) and (s.endswith(('”','」','』','】')) or '”' in s)


def is_transition(s: str) -> bool:
    return s.strip().startswith(time_starts)


def is_emphasis(s: str) -> bool:
    return charlen(s) <= 7 and sent_count(s) <= 1 and not any(ch.isdigit() for ch in s)


def joinable(buf: str, p: str, para_count: int, dialogue_count: int) -> bool:
    if is_transition(p) or is_emphasis(p):
        return False
    if charlen(buf) + charlen(p) > 220:
        return False
    if sent_count(buf) >= 6 or para_count >= 4:
        return False
    # Allow short dialogue exchanges to live in one semantic paragraph group,
    # but cap pure dialogue accumulation so speaker changes stay readable.
    if is_dialogue(p) and is_dialogue(buf) and dialogue_count >= 2:
        return False
    return True


def reflow(text: str) -> str:
    lines = text.replace('\r\n','\n').split('\n')
    title = lines[0]
    paras = [p.strip() for p in '\n'.join(lines[1:]).strip().split('\n\n') if p.strip()]
    out: list[str] = []
    buf: str | None = None
    para_count = 0
    dialogue_count = 0

    def flush() -> None:
        nonlocal buf, para_count, dialogue_count
        if buf is not None:
            out.append(buf)
        buf = None
        para_count = 0
        dialogue_count = 0

    for p in paras:
        if is_emphasis(p):
            flush()
            out.append(p)
            continue
        if is_transition(p):
            flush()
            buf = p
            para_count = 1
            dialogue_count = int(is_dialogue(p))
            continue
        if buf is None:
            buf = p
            para_count = 1
            dialogue_count = int(is_dialogue(p))
            continue
        if joinable(buf, p, para_count, dialogue_count):
            buf += p
            para_count += 1
            dialogue_count += int(is_dialogue(p))
        else:
            flush()
            buf = p
            para_count = 1
            dialogue_count = int(is_dialogue(p))
    flush()
    return title + '\n\n' + '\n\n'.join(out) + '\n'


for n in range(1, 11):
    files = sorted(FORMAL.glob(f'CH{n:03d}_*.md'))
    if len(files) != 1:
        raise SystemExit(f'chapter file count error CH{n:03d}: {len(files)}')
    path = files[0]
    before = path.read_text(encoding='utf-8')
    before_count = len(re.sub(r'\s+', '', '\n'.join(before.splitlines()[1:])))
    after = reflow(before)
    after_count = len(re.sub(r'\s+', '', '\n'.join(after.splitlines()[1:])))
    if before_count != after_count:
        raise SystemExit(f'content changed {path.name}: {before_count}->{after_count}')
    path.write_text(after, encoding='utf-8')
