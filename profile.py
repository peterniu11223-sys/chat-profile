#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""chat-profile — 从导出的明文聊天记录生成个人六维画像。

用法:
    python profile.py --file chat.txt --me "牛牛"
    python profile.py --file chat.csv --me "牛牛" --out report.md
    python profile.py --file chat.json --me "刘鹏" --fmt json

输出: 结构化 JSON + Markdown 报告。画像解读交给 AI。
"""
import argparse
import json
import os
import sys
from datetime import datetime

from parser import load_messages, split_by_sender
from analyzer import profile


def render_md(result, me):
    L = []
    L.append(f"# {me} 性格画像（数据源：本人发送消息）\n")
    L.append(f"> 生成时间：{datetime.now():%Y-%m-%d %H:%M} ｜ 分析消息数：{result['total_my_messages']} 条\n")
    L.append("---\n")

    # 说话风格
    s = result["说话风格"]
    L.append("## 1. 说话风格\n")
    L.append(f"平均句长 {s['平均句长']} 字；短句（≤6字）占比 {s['短句占比%']}%；"
             f"疑问句占比 {s['疑问句占比%']}%；感叹号 {s['感叹号总数']} 个；含表情消息 {s['含表情消息数']} 条。\n")

    # 高频话题
    w = result["高频话题"]
    L.append("## 2. 高频话题\n")
    if isinstance(w, list):
        L.append("Top20：" + "、".join(f"{x['词']}({x['次数']})" for x in w[:20]) + "\n")
    else:
        L.append(str(w) + "\n")

    # 活跃时段
    a = result["活跃时段"]
    L.append("## 3. 活跃时段\n")
    L.append(f"峰值：{a['峰值星期']} {a['峰值小时']:02d}:00。24h 分布：\n")
    L.append("| 时段 | 条数 |\n|---|---|")
    for h, c in a["24小时分布"].items():
        if c:
            L.append(f"| {h}:00 | {c} |")
    L.append("")
    L.append("星期分布：" + "、".join(f"{k}{v}" for k, v in a["星期分布"].items()) + "\n")

    # 沟通习惯
    c = result["沟通习惯"]
    L.append("## 4. 沟通习惯\n")
    if "本人主动发起率%" in c:
        L.append(f"主动发起率：本人 {c['本人主动发起率%']}% / 对方 {c['对方主动发起率%']}%；"
                 f"本人秒回率 {c['本人秒回率%']}%（{c['本人秒回次数']} 次）。\n")
    L.append(f"催办词总命中 {c['催办总次数']} 次：" +
             "、".join(f"{k}({v})" for k, v in list(c["催办词频"].items())[:10]) + "\n")

    # 情绪与决策
    e = result["情绪与决策"]
    L.append("## 5. 情绪与决策\n")
    L.append(f"情绪倾向：{e['情绪倾向']}（正向 {e['正向总次数']} / 负向 {e['负向总次数']}）。"
             f"决策词 {e['决策总次数']} 次，征询/不确定 {e['不确定总次数']} 次。\n")
    L.append("决策高频：" + "、".join(f"{k}({v})" for k, v in list(e["决策词频"].items())[:10]) + "\n")

    # 业务重心
    b = result["业务重心"]
    L.append("## 6. 业务重心\n")
    L.append(f"最重心：**{b['最重心']}**。排序：" + " > ".join(b["排序"]) + "\n")
    for cat, d in b["分类明细"].items():
        if d["命中次数"]:
            L.append(f"- {cat}：{d['命中次数']} 次（" +
                     "、".join(f"{k}({v})" for k, v in list(d["高频词"].items())[:6]) + "）")
    L.append("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="聊天记录个人六维画像")
    ap.add_argument("--file", required=True, help="聊天记录文件路径")
    ap.add_argument("--me", required=True, help="本人标识（发送人昵称/账号，子串匹配）")
    ap.add_argument("--fmt", default="auto", choices=["auto", "txt", "csv", "json"])
    ap.add_argument("--out", default=None, help="Markdown 报告输出路径")
    ap.add_argument("--json-out", default=None, help="JSON 数据输出路径")
    args = ap.parse_args()

    if not os.path.exists(args.file):
        print(f"错误：文件不存在 {args.file}", file=sys.stderr)
        sys.exit(1)

    msgs, fmt = load_messages(args.file, args.fmt)
    mine, other = split_by_sender(msgs, args.me)
    if not mine:
        print(f"错误：未找到发送人含 '{args.me}' 的消息。文件识别格式={fmt}，"
              f"共 {len(msgs)} 条。请检查 --me 是否与记录中的昵称一致。", file=sys.stderr)
        sys.exit(2)

    result = profile(mine, other if other else None)
    result["源文件"] = args.file
    result["识别格式"] = fmt
    result["本人标识"] = args.me
    result["总消息数"] = len(msgs)
    result["分析消息数"] = len(mine)

    md = render_md(result, args.me)
    out_md = args.out or os.path.splitext(args.file)[0] + "_画像.md"
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(md)

    out_json = args.json_out or os.path.splitext(args.file)[0] + "_画像.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"完成：识别格式={fmt}，总消息={len(msgs)}，本人消息={len(mine)}")
    print(f"报告：{out_md}")
    print(f"数据：{out_json}")


if __name__ == "__main__":
    main()
