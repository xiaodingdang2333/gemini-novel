# CH011—CH040 EXACT LENGTH RECOUNT CURRENT BLOBS

result: FAIL
scope: CH011-CH040
workflow: v2.2-LTS
count_method: NON_WHITESPACE_BODY_CHARACTERS
check_method: remove first markdown title line; remove all whitespace with regex `\s+`; count remaining Unicode characters
hard_min: 3000
normal_target: 3500—4500

| CH | body_chars | length_gate | blob_sha | path |
|---|---:|---|---|---|
| CH011 | 3874 | PASS_NORMAL_TARGET | `8d8e19e476842a0445a54b310b5fa5a9700e47a2` | `novels/离婚当天我接手了他的烂尾楼/formal/CH011_一页空白付款凭证.md` |
| CH012 | 3725 | PASS_NORMAL_TARGET | `085214c72582d99be595bd2c216f9f1b855b258e` | `novels/离婚当天我接手了他的烂尾楼/formal/CH012_红色停工告知.md` |
| CH013 | 3227 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `994c4e9e1fb9f22bb28e882b4351d61fa09d91ac` | `novels/离婚当天我接手了他的烂尾楼/formal/CH013_不求通融.md` |
| CH014 | 3450 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `42d72421174c72d16093507feea2b4066a7da1eb` | `novels/离婚当天我接手了他的烂尾楼/formal/CH014_九千六百万.md` |
| CH015 | 3760 | PASS_NORMAL_TARGET | `43e1e9f24305abb2ca23fc99f62e2ceff8ce376d` | `novels/离婚当天我接手了他的烂尾楼/formal/CH015_她自己的字.md` |
| CH016 | 4771 | PASS_ABOVE_NORMAL_TARGET | `16fade3610365e2795fab3054c943d2b113591f8` | `novels/离婚当天我接手了他的烂尾楼/formal/CH016_那张图是我拿给你的.md` |
| CH017 | 3378 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `9810aa536687584428c5dedebba2d99671a6d0d6` | `novels/离婚当天我接手了他的烂尾楼/formal/CH017_她先否掉自己的方案.md` |
| CH018 | 3755 | PASS_NORMAL_TARGET | `7022f5d8808bdd3ff7d299e14841ab1fb10961ad` | `novels/离婚当天我接手了他的烂尾楼/formal/CH018_旧厂东门.md` |
| CH019 | 3627 | PASS_NORMAL_TARGET | `940843375aac80fc771be5e7fe4df71e6d9070db` | `novels/离婚当天我接手了他的烂尾楼/formal/CH019_账上只够十九天.md` |
| CH020 | 5131 | PASS_ABOVE_NORMAL_TARGET | `b4f858b324ca3d979c8fa9df4f0b103bf3e8b536` | `novels/离婚当天我接手了他的烂尾楼/formal/CH020_四十分钟.md` |
| CH021 | 3459 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `d0f1b3919b7c1017b15c6224be0b14c1a18c1be0` | `novels/离婚当天我接手了他的烂尾楼/formal/CH021_三百万不到账.md` |
| CH022 | 3104 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `251ceb812b02d921854a951ebf5ff75055e0804f` | `novels/离婚当天我接手了他的烂尾楼/formal/CH022_第一笔钱先还旧账.md` |
| CH023 | 3241 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `bdb1a9e535f39b8dca79f9b4eec73d187ee85bcc` | `novels/离婚当天我接手了他的烂尾楼/formal/CH023_南嘉想回来.md` |
| CH024 | 3584 | PASS_NORMAL_TARGET | `b5cf8d99a1e537a5499234993953048a13d44f6c` | `novels/离婚当天我接手了他的烂尾楼/formal/CH024_同一张总图.md` |
| CH025 | 3169 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `0bb006997d68e1f02b7887b5ce6dce0c913f1636` | `novels/离婚当天我接手了他的烂尾楼/formal/CH025_不做样板间.md` |
| CH026 | 3673 | PASS_NORMAL_TARGET | `1522a2d9c71ade8e01e68fd036ee475575005c45` | `novels/离婚当天我接手了他的烂尾楼/formal/CH026_她带着孩子闯进来.md` |
| CH027 | 3582 | PASS_NORMAL_TARGET | `0189daa6b051a8858591eecb4fc3773e25ee2522` | `novels/离婚当天我接手了他的烂尾楼/formal/CH027_两年前的视频.md` |
| CH028 | 3357 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `72a301f6c03f7395a22950da5599a4064de2cd68` | `novels/离婚当天我接手了他的烂尾楼/formal/CH028_问题清单公开了.md` |
| CH029 | 2976 | FAIL_BELOW_HARD_MIN | `f0a89f038c14c58a05eac246673563d7b3199c85` | `novels/离婚当天我接手了他的烂尾楼/formal/CH029_第一批人重新进场.md` |
| CH030 | 3170 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `f1c6dedf6342c1486ebd7db3547b4730fe4d2c7b` | `novels/离婚当天我接手了他的烂尾楼/formal/CH030_十章以后.md` |
| CH031 | 3222 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `e3af7cbe29a0e91a18d04ade5c2689a98064fe18` | `novels/离婚当天我接手了他的烂尾楼/formal/CH031_同一批钢筋两个结果.md` |
| CH032 | 3295 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `a3c1ac6683c4ab9a40427bf2389269389346f9f1` | `novels/离婚当天我接手了他的烂尾楼/formal/CH032_第三方说不一样.md` |
| CH033 | 2899 | FAIL_BELOW_HARD_MIN | `96637d13c5cb87c4b61f5dd1b2e6618bbb7bd1ef` | `novels/离婚当天我接手了他的烂尾楼/formal/CH033_十七号变更单.md` |
| CH034 | 3000 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `f173c3fad3d238b43c50c89c9bd53119ae28a44a` | `novels/离婚当天我接手了他的烂尾楼/formal/CH034_三年前那句批注.md` |
| CH035 | 3054 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `c8eaa6d683fd5adb023c0a2791fd5b301026c29f` | `novels/离婚当天我接手了他的烂尾楼/formal/CH035_原来她三年前已经来过.md` |
| CH036 | 2486 | FAIL_BELOW_HARD_MIN | `b750f4de804f0359ca0a73203d88de68d32193ef` | `novels/离婚当天我接手了他的烂尾楼/formal/CH036_谁改了那句话.md` |
| CH037 | 2677 | FAIL_BELOW_HARD_MIN | `fc0b5f40bc827bf7e173a799bdc09ad84678a23e` | `novels/离婚当天我接手了他的烂尾楼/formal/CH037_不是所有人都在撒谎.md` |
| CH038 | 2699 | FAIL_BELOW_HARD_MIN | `82ce68ec9eca77496e10bb26e35b39fec7fa6ea3` | `novels/离婚当天我接手了他的烂尾楼/formal/CH038_先把活干完.md` |
| CH039 | 3202 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `41a505b100eaa92075f48c9683a53a1eb93b81c1` | `novels/离婚当天我接手了他的烂尾楼/formal/CH039_二次闭水.md` |
| CH040 | 3482 | PASS_HARD_MIN_BELOW_NORMAL_TARGET | `db6442e7a3693b0408c336ed29edb389b6fc38ba` | `novels/离婚当天我接手了他的烂尾楼/formal/CH040_第一笔真正的回款.md` |

## Core metrics

chapter_count: 30
total_body_chars: 102029
below_hard_min: ['CH029', 'CH033', 'CH036', 'CH037', 'CH038']
below_normal_target: ['CH013', 'CH014', 'CH017', 'CH021', 'CH022', 'CH023', 'CH025', 'CH028', 'CH029', 'CH030', 'CH031', 'CH032', 'CH033', 'CH034', 'CH035', 'CH036', 'CH037', 'CH038', 'CH039', 'CH040']
hit_locations: ['novels/离婚当天我接手了他的烂尾楼/formal/CH029_第一批人重新进场.md', 'novels/离婚当天我接手了他的烂尾楼/formal/CH033_十七号变更单.md', 'novels/离婚当天我接手了他的烂尾楼/formal/CH036_谁改了那句话.md', 'novels/离婚当天我接手了他的烂尾楼/formal/CH037_不是所有人都在撒谎.md', 'novels/离婚当天我接手了他的烂尾楼/formal/CH038_先把活干完.md']
post_fix_recalculation: REQUIRED_AFTER_FAILED_CHAPTER_REMEDIATION

## Evidence rule

This recount is calculable-gate evidence only. It does not replace the already completed P0, CRITIC, Strong QA non-length categories or 10-chapter audits.
