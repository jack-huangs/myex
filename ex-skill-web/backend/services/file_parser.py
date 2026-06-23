"""
聊天记录文件解析器

支持格式:
- .txt  — 纯文本(自动检测格式)
- .csv  — CSV 导出(微信等)
- .json — JSON 导出(iMessage/微博等)
- .html — HTML 导出(微信网页版等)

返回统一格式: [{"role": "me"|"them", "content": "..."}, ...]
"""
import csv
import io
import json
import re
from typing import Optional


class ParseResult:
    def __init__(self, records: list[dict], source_format: str, participants: list[str] = None):
        self.records = records
        self.source_format = source_format
        self.participants = participants or []


def parse_file(filename: str, content: bytes, me_name: str = "") -> ParseResult:
    """
    根据文件扩展名选择解析器。
    me_name: 用户指定的"我"的名字，用于自动区分发言者。
    """
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "txt"

    parsers = {
        "txt": parse_txt,
        "csv": parse_csv,
        "json": parse_json,
        "html": parse_html,
        "htm": parse_html,
    }

    parser = parsers.get(ext, parse_txt)
    return parser(content, me_name)


# ═══════════════════════════════════════════════════════════════
# TXT 解析 — 自动检测多种文本格式
# ═══════════════════════════════════════════════════════════════

def parse_txt(content: bytes, me_name: str = "") -> ParseResult:
    text = _decode(content)
    records = []

    # 策略 1: 检测微信 PC 版导出 (时间戳 + 用户名格式)
    # 例: "2024-01-01 12:00:00 小王\n消息内容"
    wx_pattern = re.compile(
        r'^(\d{2,4}[-/]\d{1,2}[-/]\d{1,2}\s+\d{1,2}:\d{2}(?::\d{2})?)\s+(.+?)$',
        re.MULTILINE
    )
    # 检测是否是微信导出格式
    wx_matches = list(wx_pattern.finditer(text))

    if len(wx_matches) >= 3:
        # 微信导出格式：每个时间戳行后面是消息内容
        return _parse_wx_export(text, wx_matches, me_name)

    # 策略 2: 检测带标记的格式 (我：/ ta： / [我] 等)
    markers = re.compile(r'^(?:我|me|自己|本人|ta|对方|them|她|他|ex|女友|男友)[：:\s]|^\[(?:我|ta|对方|她|他)\]|^\((?:我|ta|对方|她|他)\)')
    if any(markers.match(line.strip()) for line in text.split('\n')[:5]):
        records = _parse_marked_text(text)
        if records:
            return ParseResult(records, "marked-text")

    # 策略 3: 纯文本，按空行分段交替分配
    records = _parse_plain_alternating(text)
    return ParseResult(records, "plain-text")


def _decode(content: bytes) -> str:
    for enc in ['utf-8', 'gbk', 'gb2312', 'gb18030', 'utf-16']:
        try:
            return content.decode(enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return content.decode('utf-8', errors='replace')


def _parse_wx_export(text: str, matches: list, me_name: str) -> ParseResult:
    """解析微信导出格式"""
    records = []
    participants = set()

    for i, match in enumerate(matches):
        sender = match.group(2).strip()
        participants.add(sender)

        # 获取消息内容：当前匹配到下一个匹配之间的文本
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content_lines = text[start:end].strip().split('\n')
        content = '\n'.join(line.strip() for line in content_lines if line.strip())

        if content:
            # 自动判断 role：如果提供了 me_name 就用它匹配，否则第一个发言者为"对方"
            role = _determine_role(sender, me_name, len(records))
            records.append({"role": role, "content": content})

    return ParseResult(records, "wechat-export", list(participants))


def _parse_marked_text(text: str) -> list[dict]:
    """解析带标记的文本 (我：xxx / ta：xxx 等)"""
    records = []
    current_role = None
    me_pattern = re.compile(r'^(?:我|me|自己|本人)[：:\s]|^\[我\]|^\(我\)', re.IGNORECASE)
    them_pattern = re.compile(r'^(?:ta|对方|them|她|他|ex|女友|男友)[：:\s]|^\[(?:ta|对方|她|他)\]|^\((?:ta|对方|她|他)\)', re.IGNORECASE)

    for line in text.split('\n'):
        stripped = line.strip()
        if not stripped:
            continue

        if me_pattern.match(stripped):
            msg = re.sub(me_pattern, '', stripped, count=1).strip()
            if msg:
                current_role = 'me'
                records.append({"role": "me", "content": msg})
        elif them_pattern.match(stripped):
            msg = re.sub(them_pattern, '', stripped, count=1).strip()
            if msg:
                current_role = 'them'
                records.append({"role": "them", "content": msg})
        elif current_role and records:
            records[-1]["content"] += '\n' + stripped

    return records


def _parse_plain_alternating(text: str) -> list[dict]:
    """纯文本按空行分段，交替分配角色"""
    records = []
    blocks = re.split(r'\n\s*\n', text.strip())
    blocks = [b.strip() for b in blocks if b.strip()]

    for i, block in enumerate(blocks):
        role = 'them' if i % 2 == 0 else 'me'
        records.append({"role": role, "content": block})

    return records


def _determine_role(sender: str, me_name: str, existing_count: int) -> str:
    """根据名字判断是"我"还是"对方" """
    if me_name and me_name.lower() in sender.lower():
        return 'me'
    if me_name:
        return 'them'
    # 没有 me_name 时：第一个发言者算"对方"，我回复
    if existing_count == 0:
        return 'them'
    # 交替：如果上一条是 them 这就是 me，反之亦然
    return 'me'  # 简化处理


# ═══════════════════════════════════════════════════════════════
# CSV 解析
# ═══════════════════════════════════════════════════════════════

def parse_csv(content: bytes, me_name: str = "") -> ParseResult:
    text = _decode(content)
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        return ParseResult([], "csv")

    # 尝试自动检测列
    header = rows[0]
    sender_col = None
    content_col = None

    # 常见列名（中英文）
    sender_names = ['sender', 'name', '发送者', '发言人', '用户', 'user', 'username', 'from', 'person', '谁']
    content_names = ['content', 'message', 'msg', 'text', '内容', '消息', '正文', 'body', '聊天内容', 'StrContent']

    for i, col in enumerate(header):
        col_lower = col.strip().lower()
        if sender_col is None and any(n in col_lower for n in sender_names):
            sender_col = i
        if content_col is None and any(n in col_lower for n in content_names):
            content_col = i

    # 如果没检测到 header，尝试用第一列=发送者，最后一列=内容
    if sender_col is None:
        sender_col = 0
    if content_col is None:
        content_col = -1 if len(header) > 1 else 0

    records = []
    participants = set()

    for row in rows[1:]:
        if len(row) < 2:
            continue
        try:
            sender = row[sender_col].strip()
            content = row[content_col].strip()
        except IndexError:
            continue

        if not content:
            continue

        participants.add(sender)
        role = _determine_role(sender, me_name, len(records))
        records.append({"role": role, "content": content})

    return ParseResult(records, "csv", list(participants))


# ═══════════════════════════════════════════════════════════════
# JSON 解析
# ═══════════════════════════════════════════════════════════════

def parse_json(content: bytes, me_name: str = "") -> ParseResult:
    text = _decode(content)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return ParseResult([], "json")

    records = []
    participants = set()

    # 规范化为列表
    if isinstance(data, dict):
        # 尝试常见键名
        for key in ['messages', 'data', 'items', 'records', 'list', 'chat', 'conversation']:
            if key in data:
                data = data[key]
                break
        else:
            # 取第一个值是列表的键
            for val in data.values():
                if isinstance(val, list):
                    data = val
                    break

    if not isinstance(data, list):
        return ParseResult([], "json")

    for item in data:
        if not isinstance(item, dict):
            continue

        # 提取发送者
        sender = (
            item.get('sender') or
            item.get('name') or
            item.get('from') or
            item.get('user') or
            item.get('username') or
            item.get('author') or
            item.get('speaker') or
            item.get('发言者') or
            ''
        )

        # 提取内容
        content = (
            item.get('content') or
            item.get('message') or
            item.get('msg') or
            item.get('text') or
            item.get('body') or
            item.get('聊天内容') or
            item.get('StrContent') or
            ''
        )

        if isinstance(content, dict):
            content = content.get('text', str(content))
        if not content:
            continue
        content = str(content).strip()
        if not content:
            continue

        participants.add(str(sender))
        role = _determine_role(str(sender), me_name, len(records))
        records.append({"role": role, "content": content})

    return ParseResult(records, "json", list(participants))


# ═══════════════════════════════════════════════════════════════
# HTML 解析 — 微信网页版导出、Chat 存档
# ═══════════════════════════════════════════════════════════════

def parse_html(content: bytes, me_name: str = "") -> ParseResult:
    text = _decode(content)

    # 尝试提取微信 HTML 导出中的消息
    # 常见格式: <div class="message"> <span class="sender">xxx</span> <span class="content">xxx</span> </div>
    records = []
    participants = set()

    # 正则模式 1: 常见 HTML 聊天结构
    # <div ...> ... 用户名 ... </div> 或带 class 的结构
    msg_pattern = re.compile(
        r'<(?:div|p|li|span|article)[^>]*?(?:class|id)=["\'](?:message|msg|chat|bubble|row)[^"\']*["\'][^>]*>(.*?)</(?:div|p|li|span|article)>',
        re.DOTALL | re.IGNORECASE
    )

    sender_pattern = re.compile(
        r'<(?:span|div|strong|b|a|p)[^>]*?(?:class|id)=["\'](?:sender|name|user|from|author|nickname)[^"\']*["\'][^>]*>(.*?)</(?:span|div|strong|b|a|p)>',
        re.DOTALL | re.IGNORECASE
    )
    content_pattern = re.compile(
        r'<(?:span|div|p)[^>]*?(?:class|id)=["\'](?:content|message|msg|text|body|bubble|word)[^"\']*["\'][^>]*>(.*?)</(?:span|div|p)>',
        re.DOTALL | re.IGNORECASE
    )

    # 先尝试找结构化的消息块
    messages = msg_pattern.findall(text)
    if not messages:
        # 回退: 找所有包含发送者-内容对的结构
        messages = [text]

    for block in messages:
        senders = sender_pattern.findall(block)
        contents = content_pattern.findall(block)

        if senders and contents:
            for sender, content_text in zip(senders, contents):
                sender = _strip_html(sender).strip()
                content_text = _strip_html(content_text).strip()
                if content_text:
                    participants.add(sender)
                    role = _determine_role(sender, me_name, len(records))
                    records.append({"role": role, "content": content_text})
            continue

        # 没有匹配到结构化内容的情况：尝试提取纯文本后按行解析
        plain = _strip_html(block)
        if plain.strip():
            sub_records = _parse_marked_text(plain)
            if not sub_records:
                sub_records = _parse_plain_alternating(plain)
            records.extend(sub_records)

    return ParseResult(records, "html", list(participants))


def _strip_html(html_text: str) -> str:
    """去除 HTML 标签"""
    return re.sub(r'<[^>]+>', ' ', html_text)
