# chat-profile — 聊天记录个人六维画像 / Six-Dimension Personal Chat Profile

从**已导出的明文聊天记录**里抽出你本人发的消息，按六个维度做统计分析，生成画像数据 + Markdown 报告。纯本地运行，不解密、不联网、不上传原始数据。
Extract your own messages from **exported plain-text chat logs**, run six-dimension statistical analysis, and generate profile data + a Markdown report. Fully local — no decryption, no network, no data upload.

## 六个维度 / Six Dimensions

| 维度 Dimension | 输出 Output |
|---|---|
| 1. 说话风格 Style | 平均句长、短句占比、疑问句占比、感叹号、表情使用 / avg sentence length, short-sentence ratio, question ratio, exclamations, emoji |
| 2. 高频话题 Topics | jieba 分词 Top50（去停用词）/ jieba top-50 words (stopwords removed) |
| 3. 活跃时段 Timing | 24 小时分布、星期分布、峰值时段 / hourly, weekday, peak hours |
| 4. 沟通习惯 Habits | 主动发起率、秒回率、催办词频、开场白词频 / initiation rate, quick-reply rate, urging words, openers |
| 5. 情绪与决策 Emotion & Decisions | 正/负向词频、情绪倾向、决策词、征询/不确定词 / positive/negative words, tone, decision words, hedges |
| 6. 业务重心 Business Focus | 客户/合同/报价/产品/技术/管理 六类关键词命中与排序 / client/contract/quote/product/tech/management keyword hits |

> 统计只算硬指标。“性格画像”的解读交给 AI——把生成的 JSON 喂给大模型即可。
> Only hard metrics are computed. Feed the generated JSON to an LLM for the actual personality interpretation.

## 安装 / Install

```bash
pip install jieba
```

其余仅用 Python 标准库。Python 3.8+。
Only dependency is jieba; everything else is stdlib. Python 3.8+.

## 用法 / Usage

```bash
python profile.py --file 聊天记录.txt --me 牛牛
```

参数 / Arguments:

| 参数 Arg | 说明 Description |
|---|---|
| `--file` | 聊天记录文件路径（必填）/ chat log path (required) |
| `--me` | 本人标识，按发送人昵称子串匹配（必填）/ your name, matched as a substring of sender (required) |
| `--fmt` | `auto`/`txt`/`csv`/`json`，默认自动识别 / format, auto-detected by default |
| `--out` | Markdown 报告输出路径 / Markdown report output path |
| `--json-out` | JSON 数据输出路径 / JSON data output path |

输出两个文件：`<原名>_画像.md`（人读）、`<原名>_画像.json`（喂 AI）。
Outputs two files: `<name>_画像.md` (human-readable) and `<name>_画像.json` (for AI).

## 支持的格式 / Supported Formats

自动识别 TXT / CSV / JSON。Auto-detects TXT / CSV / JSON:

- **JSON**：消息数组，字段自动识别 `sender/from/nickname`、`time/timestamp`、`content/message/text`；支持 `{"messages":[...]}` 包裹。 / Message array; auto-detects fields `sender/from/nickname`, `time/timestamp`, `content/message/text`; supports `{"messages":[...]}` wrapper.
- **CSV**：需含表头，列如 `time,sender,content`。 / Requires header, e.g. `time,sender,content`.
- **TXT**：每行 `时间 昵称: 内容` 或 `昵称 时间: 内容`，也可由微信导出工具直接生成。 / Each line `time nickname: content` or `nickname time: content`; also works with WeChat export tools.

若识别不准，用 `--fmt` 手动指定。 Use `--fmt` to override auto-detection.

## 样例 / Example

```bash
python profile.py --file sample/demo.txt --me 牛牛
```

## 注意事项 / Notes

- 只统计本人发送的消息；若有对方记录，自动补充计算“主动发起率/秒回率”。 / Only your messages are profiled; if the other party's messages exist, initiation and quick-reply rates are also computed.
- 昵称匹配是子串，建议用唯一昵称避免误匹配。 / Name matching is substring-based — use a unique nickname to avoid false matches.
- 催办/情绪/业务词典在 `lexicon.py`，可按自己的业务改。 / Urging/emotion/business lexicons live in `lexicon.py` — customize them for your domain.
- 数据全程留在本机，脚本无任何网络请求。 / Data stays on your machine; the script makes no network calls.

## License
chat-profile — Six-Dimension Personal Chat Profile
Extract your own messages from exported plain-text chat logs, run six-dimension statistical analysis, and generate profile data + a Markdown report. Fully local — no decryption, no network, no data upload.

Six Dimensions
Dimension	Output
1. Style	avg sentence length, short-sentence ratio, question ratio, exclamations, emoji
2. Topics	jieba top-50 words (stopwords removed)
3. Timing	hourly distribution, weekday distribution, peak hours
4. Habits	initiation rate, quick-reply rate, urging words, openers
5. Emotion & Decisions	positive/negative word frequency, tone, decision words, hedges
6. Business Focus	ranked hits across six categories: client / contract / quote / product / tech / management
Only hard metrics are computed. Feed the generated JSON to an LLM for the actual personality interpretation.

Install
bash

pip install jieba
Only dependency is jieba; everything else is stdlib. Python 3.8+.

Usage
bash

python profile.py --file chatlog.txt --me YourName
Argument	Description
--file	chat log path (required)
--me	your name, matched as a substring of sender (required)
--fmt	auto/txt/csv/json, auto-detected by default
--out	Markdown report output path
--json-out	JSON data output path
Outputs two files: <name>_画像.md (human-readable) and <name>_画像.json (for AI).

Supported Formats
Auto-detects TXT / CSV / JSON:

JSON: message array; fields auto-detected as sender/from/nickname, time/timestamp, content/message/text; supports a {"messages":[...]} wrapper.
CSV: requires a header, e.g. time,sender,content.
TXT: each line is time nickname: content or nickname time: content; also works with logs produced by WeChat export tools.
Use --fmt to override auto-detection if recognition fails.

Example
bash

python profile.py --file sample/demo.txt --me YourName
Notes
Only your messages are profiled; if the other party's messages are present, initiation and quick-reply rates are also computed.
Name matching is substring-based — use a unique nickname to avoid false matches.
Urging / emotion / business lexicons live in lexicon.py — customize them for your domain.
Data stays on your machine; the script makes no network calls.
License
MIT
 
