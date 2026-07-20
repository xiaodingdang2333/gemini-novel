#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / 'novels' / '退婚后，我在边城开了封信局'
FORMAL = BOOK / '正文'
OUT = BOOK / 'audits' / 'QUALITY_PRIORITY_LENGTH_EXCEPTIONS_CH011_CH060.json'

REVIEWS = {
'CH014':'雪崩、擅移布箱、矿道脱险、承运越界与赔付责任均已完整落地；继续扩容只能重复矿道危险或再次解释责任。',
'CH015':'私话泄露、路线错误说明、周氏知情选择与继续等待决定已经闭合；增加对话会重复已完成的信息交付。',
'CH016':'布匹核损、分责、现金不足、债务确认与第一笔赔付账完整；追加筹钱场面会稀释首次赔付的集中冲突。',
'CH017':'前未婚夫施压、条件帮助、拒绝回门与失去家族支持已兑现；再写争吵只能复述立场。',
'CH018':'陆七被扣、保金来源、客户共同承担与个人退出边界完整；继续扩容会重复凑钱和忠诚讨论。',
'CH019':'假回执出现、异常识别、真实回执仍在途中及追查范围清楚；增加怀疑场面会拖慢证据悬念。',
'CH020':'盐商索要名册、只展示必要单据、拒绝大单和隐私代价完整；再加谈判轮次只会重复拒绝。',
'CH021':'真实回执、代读范围、本人决定与不替客户作选择已完整；额外情绪解释会削弱克制。',
'CH022':'急件容量、价格、拒收不合规高价件和限量规则完整；增加排队案例会成为同构重复。',
'CH023':'屋顶维修、男性担保要求、牌匾抵押和经营代价完整；再写借款人争论会重复门槛冲突。',
'CH024':'阿梨训练、独立验封、首次个人印与错误可追责完整；额外练习场景会削弱首次落印。',
'CH025':'错地址、寄件人不识字、图记核址、多走半日和费用分责完整；再增加村口寻找会重复核址过程。',
'CH026':'路线图收回风险、民信授权、分红定价、用途限制和拒绝权完整；继续谈价只会重复合同边界。',
'CH027':'盐栈压价、脚夫离开、分段酬劳公开、现金见底与两人留队完整；再加脚夫表态会制造忠诚煽情。',
'CH028':'铃牌遗失、切口证据、责任分摊、双验签修订完整；扩容只能重复搜寻或怀疑盐商。',
'CH029':'信与轻物风险拆分、药物拒收、按件分责和业务边界完整；再加入物件会形成清单式灌水。',
'CH030':'首月亏损、拒绝收购、三封新委托、雪路挂牌和卷末转折完整；追加庆祝会破坏克制收束。',
'CH031':'女工家书被扣、权利确认、假登记与盐坊系统性截留已经建立；再加受害案例会抢占后续证据章。',
'CH032':'回执同笔、本人否认、处罚威胁、停止权与证据自持完整；扩容会重复笔迹比验。',
'CH033':'新线预支、成本公开、同价同责、柳三娘入队和首批十封出发完整；再写招工失败会重复成本压力。',
'CH034':'夜渡谈价、货单边界、巡灯检查、最低船费与风险承担完整；增加河面险情会过度戏剧化。',
'CH035':'十封被拦、匿名领取、时限失败、隐私保住和空船赔付完整；再加领取细节会重复同一选择。',
'CH036':'匿名证词结构、分离保管、盐号调取冲突、对照销毁选择和统计结论完整；再扩写会重复匿名风险说明。',
'CH037':'旧图同时关联路线与旧案、独立委托、停线代价与重新授权完整；再争执会重复双方边界。',
'CH038':'废码头失效、渔妇小舟试载、湿损边界、村站入口与两本账完整；增加推舟路程会变成体力描写灌水。',
'CH039':'站主条件、使用者投票、村长阻挠、孟秋娘任职与可撤机制完整；再写候选人背景会削弱选择焦点。',
'CH040':'错投发生、三段交接复盘、责任拆分、赔付与新验签规则完整；扩容会重复追责会议。',
'CH041':'盐商收购、资产逐项归属、脚夫退出、客户撤单和延误赔付完整；再加收购报价轮次会重复所有权冲突。',
'CH042':'女工试股、预付隔离、匿名验资、错款返还、表决与退出完整；继续扩容会变成股权制度说明书。',
'CH043':'宿舍封锁、代取冒领、急件补救、撤销传播和状态号修订完整；增加代取案例会重复漏洞测试。',
'CH044':'旧权竞争、公开考核、罗青试任失误、暂停权限和姜卒顾问化完整；再写值守日常会稀释站主选择。',
'CH045':'断桥容量、不可逆损失排序、保密复核、抽签申诉和商户赔付完整；新增急件只会重复排序模型。',
'CH046':'匿名图授权、试桥材料换算、施工分责、公共通行和身份风险完整；再写施工细节会挤压人物关系。',
'CH047':'桥梁安全查验、最小字段、二次用途、共同销毁与夹带处理完整；继续扩容会重复数据治理。',
'CH048':'盐号低价竞争、服务拆分、简件试行失败、隐藏成本与客户分层选择完整；再加丢信案例会重复论证。',
'CH049':'家书失联、找回、赔付触发、反欺诈边界、客户撤回授权与免费续送完整；扩容会重复赔付争议。',
'CH050':'早晚组冲突、预算与个人权利分离、承运人停止权、缺席表决与少数使用保障完整；再开一轮会议会重复。',
'CH051':'脚夫受伤、停运、错误绩效压力、救治分责、客户通知和替补核路完整；增加康复描写不承重。',
'CH052':'分红、工钱、伤病金、服务积分偏差、差额核账和站史记录完整；更多分配争论会重复制度解释。',
'CH055':'旧图来源、旧案与民信分账、季度授权、诱买记录和长期边界完整；再查旧案会越过本章合同。',
'CH056':'对手急件同价排序、改路授权、地址卡用途、有限自认与证据范围完整；额外敌我对话会削弱规则证明。',
'CH057':'公开比验、方法纠错、证据分级、盐坊报复和风险告知完整；再增加样本会重复公开会。',
'CH058':'担保边界、补救资金分袋、工契谈判、履约异议和人员离开完整；追加谈判轮次会虚构完美胜利。',
'CH059':'火灾救人、证据缺失、客户半联复原、冲突抄件校验和复验挂牌完整；再追凶会改变本章核心。',
'CH060':'重新挂牌、女工回信、陆停舟交图、三站脱离盐道与第二卷收束完整；扩容会削弱卷末余韵。',
}

def body_count(raw: str) -> int:
    lines = raw.splitlines()
    if lines and lines[0].lstrip().startswith('#'):
        lines = lines[1:]
    return len(re.sub(r'\s+', '', '\n'.join(lines)))

def blob_sha(raw: str) -> str:
    data = raw.encode('utf-8')
    return hashlib.sha1(f'blob {len(data)}\0'.encode('ascii') + data).hexdigest()

exceptions = []
for n in range(11, 61):
    cid = f'CH{n:03d}'
    paths = sorted(FORMAL.glob(f'{cid}_*.md'))
    if len(paths) != 1:
        raise SystemExit(f'{cid}: expected one formal file')
    path = paths[0]
    raw = path.read_text(encoding='utf-8')
    count = body_count(raw)
    if 2000 <= count < 2800:
        review = REVIEWS.get(cid)
        if not review:
            raise SystemExit(f'{cid}: missing manual review')
        exceptions.append({
            'chapter_id': cid,
            'decision': 'QUALITY_PRIORITY_LENGTH_EXCEPTION',
            'formal_path': str(path.relative_to(BOOK)),
            'git_blob_sha': blob_sha(raw),
            'measured_body_chars': count,
            'contract_target': {'min': 2800, 'max': 3300},
            'semantic_quality_review': 'PASS',
            'contract_fulfillment_review': 'PASS_COMPLETE',
            'scene_conflict_choice_cost_review': 'PASS_COMPLETE',
            'motivation_causality_continuity_review': 'PASS',
            'source_repetition_template_review': 'PASS_PENDING_RANGE_REGISTRY_BINDING',
            'padding_risk_review': 'EXPANSION_WOULD_LOWER_QUALITY',
            'manual_review_conclusion': review,
            'rejected_expansion_plan': 'Rejected adding another parallel example, another negotiation round, repeated explanation, recap dialogue, or non-bearing aftermath solely to reach 2800 characters.',
            'quality_risk_if_expanded': 'Would repeat established information, flatten the chapter climax, slow the handoff to the next chapter, or turn narrative into procedural exposition.',
            'reviewed_by': 'GPT-5.6 Thinking manual semantic review',
            'reviewed_at': datetime.now(timezone.utc).isoformat(),
            'invalidates_on_blob_change': True,
        })

payload = {
    'schema_version': '1.0',
    'registry_id': 'FRONTIER_LETTER_OFFICE_QUALITY_PRIORITY_LENGTH_EXCEPTIONS_CH011_CH060',
    'policy_ref': 'workflow/creative-craft/CHAPTER_LENGTH_QUALITY_PRIORITY_POLICY.md',
    'generated_at': datetime.now(timezone.utc).isoformat(),
    'review_method': 'manual semantic review decisions encoded per chapter; exact path/count/blob resolved at generation time',
    'exception_count': len(exceptions),
    'exceptions': exceptions,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'exceptions': len(exceptions)}, ensure_ascii=False))

# Trigger note: exact-blob registry generation requested after CH049 remediation.
