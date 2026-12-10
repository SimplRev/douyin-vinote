"""Measure prose length against one comparable Chinese speech stream."""

import re


DEFAULT_BODY_PERCENT = 55
LEGACY_BODY_PERCENT = 80
MIN_SPEECH_UNITS = 600
HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0002fa1f]")
UNITS = re.compile(HAN.pattern + r"|[A-Za-z0-9]+(?:[._-][A-Za-z0-9]+)*")
OTHER_CJK = re.compile(r"[\u3040-\u30ff\uac00-\ud7af]")
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.+)$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
LINK = re.compile(r"(!?)\[([^\]\n]*)\]\((?:<[^>\n]*>|[^)\n]*)\)")


def speech_budget(speech, minimum_percent=DEFAULT_BODY_PERCENT):
    if type(minimum_percent) is not int or not 0 <= minimum_percent <= 100:
        raise ValueError("正文比例需要是 0 到 100 的整数")
    total = han = other_cjk = 0
    previous = None
    for row in speech.get("segments", []):
        line = row["text"]
        units = UNITS.findall(line.casefold())
        if not units or units == previous:
            continue
        previous = units
        total += len(units)
        han += len(HAN.findall(line))
        other_cjk += len(OTHER_CJK.findall(line))
    language = (speech.get("language") or "").lower().replace("_", "-").split("-")[0]
    comparable = (
        total >= MIN_SPEECH_UNITS
        and 2 * han >= total
        and 4 * other_cjk < han
        and language in {"", "auto", "zh", "zho", "cmn", "yue"}
    )
    return {
        "speech_units": total,
        "minimum_percent": minimum_percent,
        "minimum_body_units": (total * minimum_percent + 99) // 100 if comparable else None,
    }


def prose_lines(markdown):
    """Visible Markdown lines outside comments and fenced examples."""
    markdown = re.sub(r"<!--.*?(?:-->|\Z)", "", markdown, flags=re.S)
    fence = ""
    for line in markdown.splitlines():
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker:
            fence = marker[1]
            continue
        yield line


def body_units(markdown):
    # Only the reading sections between the first level-two heading and the recap.
    in_body = False
    count = 0
    for line in prose_lines(markdown):
        heading = HEADING.match(line)
        if heading:
            if heading[1] == "##":
                if heading[2].strip() == "总结回顾":
                    break
                in_body = True
            continue
        if not in_body or re.match(r"^ {0,3}\[[^\]]+\]:\s", line):
            continue
        line = LINK.sub(lambda m: "" if m[1] else m[2], line)
        line = re.sub(r"https?://[^\s<>()]+", "", line)
        count += len(UNITS.findall(line))
    return count


def check_depth(markdown, speech, minimum_percent=DEFAULT_BODY_PERCENT):
    result = speech_budget(speech, minimum_percent)
    actual = body_units(markdown)
    minimum = result["minimum_body_units"]
    if minimum is not None and actual < minimum:
        raise ValueError(
            f"正文 {actual} 个计数单位，主转录 {result['speech_units']}。"
            f"按 {minimum_percent}% 至少需要 {minimum}，还差 {minimum - actual}。"
            "请逐段回查原片遗漏的理由、演示、案例和适用条件，再发布。"
        )
    return {**result, "body_units": actual}
