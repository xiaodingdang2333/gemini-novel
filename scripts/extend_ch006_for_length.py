#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from pathlib import Path
p=Path('novels/全县等死，我把死县救活了/正文/CH006_一笔不该有的文书费.md')
s=p.read_text(encoding='utf-8-sig')
anchor='陈九章把两张异常账页重新夹好，忽然道：“若仓里对不上，事情就不只是旧契。”'
insert='''开仓也不是推门看一眼。仓锁、封泥、斗斛和历年入廒簿都要当众核验，少一道手续，查出的霉谷也可能被人说成陆沉动过手脚。县衙如今只有这几个人，既要守住契房证据，又要请来能作见证的仓丁和里正。陆沉把所需人名逐一写下，宁可多耗半日，也不肯给旧账留下新的争议。\n\n'''
if insert.strip() not in s:
    if anchor not in s: raise SystemExit('anchor missing')
    s=s.replace(anchor,insert+anchor)
    p.write_text(s,encoding='utf-8')
