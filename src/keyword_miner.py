# src/keyword_miner.py
from __future__ import annotations

import math
import random
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

import jieba


# ========= 1) 强过滤：平台词/泛化词/非属性词（子串级） =========
BAN_SUBSTRINGS: Set[str] = {
    # 平台/渠道
    "京东", "淘宝", "拼多多", "天猫", "抖音", "快手", "小红书", "平台", "旗舰", "官方",

    # 泛化评价/情绪
    "不错", "很好", "满意", "推荐", "值得", "喜欢", "还行", "可以", "一般", "棒", "赞", "差评", "好评",

    # 非商品属性：物流/包装/客服
    "物流", "快递", "包装", "发货", "送货", "客服", "售后", "服务", "态度",

    # 极泛化词
    "东西", "商品", "宝贝", "质量", "性价比", "价格",
}

# 纯数字
_RE_ONLY_NUM = re.compile(r"^\d+(\.\d+)?$")
# 至少含中文
_RE_HAS_CN = re.compile(r"[\u4e00-\u9fff]")


def _is_bad_by_substring(tok: str) -> bool:
    for s in BAN_SUBSTRINGS:
        if s and s in tok:
            return True
    return False


def _is_good_token(tok: str) -> bool:
    tok = (tok or "").strip()
    if not tok:
        return False
    if len(tok) < 2:
        return False
    if _RE_ONLY_NUM.match(tok):
        return False
    if not _RE_HAS_CN.search(tok):
        return False
    if _is_bad_by_substring(tok):
        return False
    # 去掉过多标点
    if sum(1 for ch in tok if ch in "，。！？,.!?:;；、") >= 2:
        return False
    return True


def _tokenize(text: str) -> List[str]:
    """
    输出：词 + 少量相邻 bigram 短语，提升“属性短语”的概率
    """
    text = (text or "").strip()
    if not text:
        return []

    words = [w.strip() for w in jieba.lcut(text, HMM=False)]
    words = [w for w in words if _is_good_token(w)]

    # bigram 短语
    phrases: List[str] = []
    for i in range(len(words) - 1):
        a, b = words[i], words[i + 1]
        merged = a + b
        if 3 <= len(merged) <= 7 and _is_good_token(merged):
            phrases.append(merged)

    return words + phrases


def _normalize_cat(cat: str) -> str:
    return (cat or "").strip()


def _cat_blacklist(cat: str) -> Set[str]:
    """
    类目本身/同义泛化词：必须剔除（酒店主打酒店这种）
    """
    c = _normalize_cat(cat)
    bl = {c} if c else set()

    mapping = {
        "酒店": {"酒店", "宾馆", "旅店", "住宿", "房间", "客房", "标间", "大床", "大床房", "标准间"},
        "洗发水": {"洗发水", "洗发", "头发", "发丝"},
        "平板": {"平板", "平板电脑", "电脑", "设备", "机器", "屏幕"},
    }
    if c in mapping:
        bl |= mapping[c]

    # 再加一些极泛化词
    bl |= {"主打", "体验", "使用", "感觉", "效果", "问题"}
    return bl


@dataclass
class KeywordMinerConfig:
    max_df_ratio: float = 0.18     # 更严格：出现在超过 18% 商品中的词，直接判“太泛”
    sample_reviews_per_product_for_df: int = 250
    seed: int = 42
    min_tf: int = 2               # 低频词不选
    max_token_len: int = 7        # 太长也通常是噪声


class KeywordMiner:
    """
    轻量 TF-IDF + 多重过滤（子串/类目黑名单/df_ratio/停用规则）
    """
    def __init__(self, cfg: KeywordMinerConfig | None = None):
        self.cfg = cfg or KeywordMinerConfig()
        random.seed(self.cfg.seed)
        self.df: Dict[str, int] = defaultdict(int)
        self.n_products: int = 0

        # 给 jieba 加一些常见“属性词”，提高切分质量（可继续扩充）
        for w in [
            "去屑", "控油", "柔顺", "蓬松", "止痒", "防脱", "留香", "滋润",
            "续航", "流畅", "发热", "卡顿", "清晰", "触控", "音质",
            "早餐", "班车", "接送", "空调", "隔音", "卫生", "霉味", "地毯",
        ]:
            try:
                jieba.add_word(w)
            except Exception:
                pass

    def build_df(self, product_texts: Dict[str, List[str]]) -> None:
        self.df.clear()
        self.n_products = len(product_texts)

        for _, texts in product_texts.items():
            if len(texts) > self.cfg.sample_reviews_per_product_for_df:
                texts = random.sample(texts, self.cfg.sample_reviews_per_product_for_df)

            seen: Set[str] = set()
            for t in texts:
                for tok in _tokenize(str(t)):
                    seen.add(tok)

            for tok in seen:
                self.df[tok] += 1

    def _passes_df_ratio(self, tok: str) -> bool:
        if self.n_products <= 0:
            return True
        df = self.df.get(tok, 0)
        return (df / self.n_products) < self.cfg.max_df_ratio

    def extract_keywords(self, texts: List[str], cat: str, topn: int = 2) -> List[str]:
        blacklist = _cat_blacklist(cat)

        tf = Counter()
        for t in texts:
            for tok in _tokenize(str(t)):
                if tok in blacklist:
                    continue
                if not _is_good_token(tok):
                    continue
                if len(tok) > self.cfg.max_token_len:
                    continue
                if not self._passes_df_ratio(tok):
                    continue
                tf[tok] += 1

        # 频次过滤
        tf = Counter({k: v for k, v in tf.items() if v >= self.cfg.min_tf})
        if not tf:
            return []

        scored: List[Tuple[str, float]] = []
        for tok, freq in tf.items():
            df = self.df.get(tok, 0)
            idf = math.log((1.0 + self.n_products) / (1.0 + df)) + 1.0 if self.n_products > 0 else 1.0
            score = float(freq) * float(idf)
            scored.append((tok, score))

        scored.sort(key=lambda x: x[1], reverse=True)

        # 去重：避免 “早餐” 和 “早餐丰富” 同时出现
        selected: List[str] = []
        for tok, _ in scored:
            if _is_bad_by_substring(tok):
                continue
            if any(tok in s or s in tok for s in selected):
                continue
            selected.append(tok)
            if len(selected) >= topn:
                break
        return selected
