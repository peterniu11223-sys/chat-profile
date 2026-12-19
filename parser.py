# -*- coding: utf-8 -*-
"""聊天记录解析器：支持 TXT / CSV / JSON，自动识别格式。

统一输出消息列表：
    [{"time": datetime|None, "sender": str, "content": str}, ...]
"""
import csv
import json
import re
import io
from datetime import datetime

TIME_FORMATS = [
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
    "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M",
    "%Y年%m月%d日 %H:%M:%S", "%Y年%m月%d日 %H:%M",
    "%Y-%m-%d %H:%M:%S.%f",
]

# TXT 常见格式: "2024-01-01 10:00:00 张三  消息内容"  或  "张三 2024-01-01 10:00:00: 消息内容"
TXT_LINE = re.compile(
    r'^(?:(?P<t1>\d{4}[-/年]\d{1,2}[-/月]\d{1,2}日?\s+\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?)\s+(?P<n1>[^\s:：]{1,32})\s*[:：]?\s*|'
    r'(?P<n2>[^\s:：]{1,32})\s+(?P<t2>\d{4}[-/年]\d{1,2}[-/月]\d{1,2}日?\s+\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?)\s*[:：]?\s*)(?P<msg>.*)$'
)


def parse_time(s):
    if not s:
        return None
    s = str(s).strip()
    for f in TIME_FORMATS:
        try:
            return datetime.strptime(s, f)
        except ValueError:
            continue
    # 纯时间戳
    try:
        v = float(s)
        if v > 1e11:
            v /= 1000
        return datetime.fromtimestamp(v)
    except (ValueError, OSError):
        return None


def _detect_format(text):
    head = text.lstrip()[:500]
    if head.startswith("{") or head.startswith("["):
        return "json"
    # 检测 CSV 表头
    first = head.splitlines()[0] if head.splitlines() else ""
    if "," in first or "\t" in first:
        lower = first.lower()
        if any(k in lower for k in ("time", "date", "sender", "content", "message", "昵称", "时间", "内容", "发送")):
            return "csv"
    return "txt"


def _parse_json(text):
    data = json.loads(text)
    if isinstance(data, dict):
        # 常见外层包裹: {"messages": [...]} / {"data": {"messages":[...]}}
        for key in ("messages", "data", "records", "chat", "list", "items"):
            if key in data and isinstance(data[key], list):
                data = data[key]
                break
        else:
            # 尝试找出第一个 list 值
            for v in data.values():
                if isinstance(v, list):
                    data = v
                    break
    if not isinstance(data, list):
        raise ValueError("JSON 结构无法识别：需要消息数组")
    out = []
    for m in data:
        if not isinstance(m, dict):
            continue
        sender = next((str(m[k]) for k in ("sender", "from", "nickname", "nick", "name", "user", "发送人", "昵称") if k in m), "")
        t = next((m[k] for k in ("time", "timestamp", "date", "datetime", "时间") if k in m), None)
        content = next((m[k] for k in ("content", "message", "text", "msg", "内容", "消息") if k in m), "")
        out.append({"time": parse_time(t), "sender": sender, "content": str(content)})
    return out


def _parse_csv(text):
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    fields = {f.lower(): f for f in (reader.fieldnames or [])}
    def pick(keys):
        for k in keys:
            if k.lower() in fields:
                return fields[k.lower()]
        return None
    tk = pick(("time", "timestamp", "date", "datetime", "时间"))
    sk = pick(("sender", "from", "nickname", "nick", "name", "user", "发送人", "昵称"))
    ck = pick(("content", "message", "text", "msg", "内容", "消息"))
    out = []
    for row in reader:
        out.append({
            "time": parse_time(row.get(tk)) if tk else None,
            "sender": str(row.get(sk, "")) if sk else "",
            "content": str(row.get(ck, "")) if ck else "",
        })
    return out


def _parse_txt(text):
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = TXT_LINE.match(line)
        if m:
            t = m.group("t1") or m.group("t2")
            n = m.group("n1") or m.group("n2")
            out.append({"time": parse_time(t), "sender": n.strip(), "content": m.group("msg").strip()})
        else:
            # 无发送人/时间的行，附加到上一条
            if out:
                out[-1]["content"] += "\n" + line
            else:
                out.append({"time": None, "sender": "", "content": line})
    return out


def load_messages(path, fmt="auto"):
    """读取聊天记录文件，返回标准化消息列表。"""
    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        text = f.read()
    if not text.strip():
        raise ValueError("文件为空")
    if fmt == "auto":
        fmt = _detect_format(text)
    if fmt == "json":
        msgs = _parse_json(text)
    elif fmt == "csv":
        msgs = _parse_csv(text)
    else:
        msgs = _parse_txt(text)
    msgs = [m for m in msgs if m.get("content")]
    msgs.sort(key=lambda m: m["time"] or datetime.min)
    return msgs, fmt


def split_by_sender(msgs, me):
    """按本人标识拆分。返回 (my_msgs, other_msgs)。匹配 sender 包含 me。"""
    mine = [m for m in msgs if me and me in (m["sender"] or "")]
    other = [m for m in msgs if not (me and me in (m["sender"] or ""))]
    return mine, other
