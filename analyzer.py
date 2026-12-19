# -*- coding: utf-8 -*-
"""六维度画像统计引擎。所有计算本地完成，无网络请求。"""
import re
from collections import Counter

try:
    import jieba
    JIEBA = True
except ImportError:
    JIEBA = False

from lexicon import (URGE_WORDS, INITIATE_WORDS, POS_WORDS, NEG_WORDS,
                     DECISION_WORDS, HEDGE_WORDS)

WEEK_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def _count_hits(texts, words):
    c = Counter()
    wl = [w.strip() for w in words if w.strip()]
    for t in texts:
        low = t.lower()
        for w in wl:
            n = low.count(w.lower())
            if n:
                c[w] += n
    return c


def _avg_len(texts):
    if not texts:
        return 0.0
    return round(sum(len(t) for t in texts) / len(texts), 1)


def _remove_outliers(data, factor=1.5):
    if not data:
        return []
    s = sorted(data)
    n = len(s)
    q1, q3 = s[n // 4], s[min(3 * n // 4, n - 1)]
    iqr = q3 - q1
    lo, hi = q1 - factor * iqr, q3 + factor * iqr
    f = [x for x in data if lo <= x <= hi]
    return f or data


def profile(mine, other=None):
    """mine: 本人消息列表。other: 对方消息列表(可选，用于秒回/主动率)。"""
    mine = [m for m in mine if m.get("content")]
    texts = [m["content"] for m in mine]
    n = len(texts)
    out = {"total_my_messages": n}

    # ---- 1. 说话风格 ----
    lens = _remove_outliers([len(t) for t in texts])
    short = sum(1 for t in texts if len(t) <= 6)
    questions = sum(1 for t in texts if "?" in t or "？" in t)
    exclam = sum(t.count("!") + t.count("！") for t in texts)
    emojiish = sum(1 for t in texts if re.search(r"[😂😅😊🙏👍🎉❤️🤣😭]", t))
    out["说话风格"] = {
        "平均句长": round(sum(lens) / max(1, len(lens)), 1),
        "短句占比%": round(short / max(1, n) * 100, 1),
        "疑问句占比%": round(questions / max(1, n) * 100, 1),
        "感叹号总数": exclam,
        "含表情消息数": emojiish,
    }

    # ---- 2. 高频话题 ----
    if JIEBA:
        words = []
        for t in texts:
            words += jieba.lcut(t)
        from lexicon import STOP_WORDS
        filtered = [w for w in words if len(w) >= 2 and not w.isdigit()
                    and w not in STOP_WORDS and not re.match(r'^[\s\d\W]+$', w)]
        top = Counter(filtered).most_common(50)
        out["高频话题"] = [{"词": w, "次数": c} for w, c in top]
    else:
        out["高频话题"] = {"error": "jieba 未安装"}

    # ---- 3. 活跃时段 ----
    hourly = [0] * 24
    weekday = [0] * 7
    timed = 0
    for m in mine:
        t = m.get("time")
        if not t:
            continue
        timed += 1
        hourly[t.hour] += 1
        weekday[t.weekday()] += 1
    peak_h = max(range(24), key=lambda h: hourly[h]) if timed else 0
    peak_w = max(range(7), key=lambda w: weekday[w]) if timed else 0
    out["活跃时段"] = {
        "有时间戳消息": timed,
        "24小时分布": {f"{h:02d}": hourly[h] for h in range(24)},
        "星期分布": {WEEK_CN[w]: weekday[w] for w in range(7)},
        "峰值小时": peak_h,
        "峰值星期": WEEK_CN[peak_w],
    }

    # ---- 4. 沟通习惯 ----
    urge = _count_hits(texts, URGE_WORDS)
    init = _count_hits(texts, INITIATE_WORDS)
    comm = {
        "催办词频": dict(urge.most_common()),
        "催办总次数": sum(urge.values()),
        "开场白词频": dict(init.most_common()),
    }
    # 主动发起率：本人消息与前一条间隔 > 5 分钟算一次发起
    if other is not None:
        allmsg = sorted(mine + other, key=lambda m: m["time"] or __import__("datetime").datetime.min)
        my_init = oth_init = 0
        for i, m in enumerate(allmsg):
            is_me = m in mine
            if i == 0:
                if is_me: my_init += 1
                else: oth_init += 1
                continue
            prev = allmsg[i - 1]
            if not m["time"] or not prev["time"]:
                continue
            gap = (m["time"] - prev["time"]).total_seconds()
            if gap >= 300:
                if is_me: my_init += 1
                else: oth_init += 1
        tot = my_init + oth_init
        comm["本人主动发起率%"] = round(my_init / max(1, tot) * 100, 1)
        comm["对方主动发起率%"] = round(oth_init / max(1, tot) * 100, 1)
        # 秒回率：本人回复对方 <=30s
        quick = slow = 0
        for i in range(1, len(allmsg)):
            cur, prev = allmsg[i], allmsg[i - 1]
            if cur in mine and prev not in mine and cur["time"] and prev["time"]:
                gap = (cur["time"] - prev["time"]).total_seconds()
                if 0 <= gap < 86400:
                    if gap <= 30: quick += 1
                    else: slow += 1
        comm["本人秒回次数"] = quick
        comm["本人秒回率%"] = round(quick / max(1, quick + slow) * 100, 1)
    out["沟通习惯"] = comm

    # ---- 5. 情绪与决策 ----
    pos, neg = _count_hits(texts, POS_WORDS), _count_hits(texts, NEG_WORDS)
    dec, hedge = _count_hits(texts, DECISION_WORDS), _count_hits(texts, HEDGE_WORDS)
    psum, nsum = sum(pos.values()), sum(neg.values())
    out["情绪与决策"] = {
        "正向词频": dict(pos.most_common(20)), "正向总次数": psum,
        "负向词频": dict(neg.most_common(20)), "负向总次数": nsum,
        "情绪倾向": ("偏正向" if psum > nsum * 1.3 else "偏负向" if nsum > psum * 1.3 else "中性"),
        "决策词频": dict(dec.most_common(20)), "决策总次数": sum(dec.values()),
        "征询/不确定词频": dict(hedge.most_common(20)), "不确定总次数": sum(hedge.values()),
    }

    # ---- 6. 业务重心 ----
    from lexicon import BIZ_CATEGORIES
    biz = {}
    for cat, words in BIZ_CATEGORIES.items():
        c = _count_hits(texts, words)
        biz[cat] = {"命中次数": sum(c.values()), "高频词": dict(c.most_common(10))}
    ranked = sorted(biz.items(), key=lambda kv: kv[1]["命中次数"], reverse=True)
    out["业务重心"] = {
        "分类明细": biz,
        "排序": [k for k, _ in ranked],
        "最重心": ranked[0][0] if ranked and ranked[0][1]["命中次数"] else "无明显倾向",
    }
    return out
