# src/utils_text.py
import re
from pathlib import Path

_CONTROL_CHARS = "".join(map(chr, range(0, 32)))
_CONTROL_CHAR_RE = re.compile(f"[{re.escape(_CONTROL_CHARS)}]+")

def clean_text(text: object) -> str:
    """清洗：去控制符、统一空白、去前后空"""
    if text is None:
        return ""
    if isinstance(text, float):
        # NaN
        try:
            import math
            if math.isnan(text):
                return ""
        except Exception:
            pass
    if not isinstance(text, str):
        text = str(text)

    text = text.replace("\ufeff", " ")
    text = _CONTROL_CHAR_RE.sub(" ", text)
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()

def read_text_file(path: Path) -> str:
    """鲁棒读取：utf-8 -> utf-8-sig -> gb18030 -> gbk -> ignore"""
    data = path.read_bytes()
    for enc in ("utf-8", "utf-8-sig", "gb18030", "gbk"):
        try:
            return data.decode(enc)
        except Exception:
            continue
    return data.decode("utf-8", errors="ignore")

def merge_multiline_text(raw: str) -> str:
    """多行评论合并：去空行，空格拼接"""
    lines = [ln.strip() for ln in raw.split("\n")]
    lines = [ln for ln in lines if ln]
    return clean_text(" ".join(lines))
