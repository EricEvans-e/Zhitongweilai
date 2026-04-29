# scripts/make_demo_data.py
from __future__ import annotations

import argparse
import math
import random
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd

# === 保证从项目根目录导入 src（Windows 直接跑 scripts/*.py 必备）===
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.keyword_miner import KeywordMiner, KeywordMinerConfig, BAN_SUBSTRINGS  # noqa: E402


# ----------------------------
# Utils
# ----------------------------
_RE_SPACE = re.compile(r"\s+")

# === [最小改动] Demo 宣传文案专用禁用片段 ===
# 这些词常出现在评论，但不适合作为“宣传卖点关键词”，会造成“以前再也”等怪词进入 promo_text。
# 仅影响 demo 文案生成，不影响风控算法本体。
DEMO_PROMO_BAN_SUBSTRINGS = (
    "以前", "再也", "以后", "之后", "从此", "现在", "当时", "后来", "一直", "经常", "偶尔",
    "真的", "就是", "感觉", "有点", "特别", "非常", "完全", "真心", "怎么", "为什么",
    "这个", "那个", "这种", "那种", "还有", "然后", "所以",
)

def _clean_text(x: str) -> str:
    x = str(x or "")
    x = x.replace("\u3000", " ")
    x = _RE_SPACE.sub(" ", x).strip()
    return x


def _ensure_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    目标列：
      - text: 评论文本（必须）
      - label: 情绪标签（可选）
      - cat: 类目（可选，默认"未知"）
      - product_id: 商品ID（可选，如果没有，后续会自动合成）
      - review_id: 评论ID（可选，如果没有则用 id 或 index 生成）
    """
    col_map = {}

    # text
    if "text" not in df.columns:
        for c in ["review", "评论", "content", "内容", "comment", "Comment", "text_content"]:
            if c in df.columns:
                col_map[c] = "text"
                break

    # label
    if "label" not in df.columns:
        for c in ["sentiment", "标签", "y", "target"]:
            if c in df.columns:
                col_map[c] = "label"
                break

    # cat
    if "cat" not in df.columns:
        for c in ["category", "类目", "品类", "cat_name", "category_name"]:
            if c in df.columns:
                col_map[c] = "cat"
                break

    # product_id（可选）
    if "product_id" not in df.columns:
        for c in ["pid", "商品id", "商品ID", "item_id", "ItemId", "product", "productId"]:
            if c in df.columns:
                col_map[c] = "product_id"
                break

    # review_id（可选）
    if "review_id" not in df.columns:
        for c in ["id", "ID", "reviewid", "review_id", "comment_id"]:
            if c in df.columns:
                col_map[c] = "review_id"
                break

    if col_map:
        df = df.rename(columns=col_map)

    if "text" not in df.columns:
        raise ValueError(f"labeled_all.csv 缺少 text 列。当前列：{list(df.columns)}")

    if "label" not in df.columns:
        df["label"] = -1

    if "cat" not in df.columns:
        df["cat"] = "未知"

    if "review_id" not in df.columns:
        df["review_id"] = df.index.map(lambda x: f"row_{int(x)}")

    # product_id 允许缺失：后续自动合成
    return df


def _is_bad_kw(kw: str) -> bool:
    kw = (kw or "").strip()
    if len(kw) < 2:
        return True

    # 原有禁用（来自 KeywordMiner）
    for s in BAN_SUBSTRINGS:
        if s and s in kw:
            return True

    # === [最小改动] demo 宣传文案禁用（避免“以前再也”等）===
    for s in DEMO_PROMO_BAN_SUBSTRINGS:
        if s and s in kw:
            return True

    return False


def _safe_pick(rng: random.Random, items: List[str], k: int = 1) -> List[str]:
    items = [x for x in items if x and str(x).strip()]
    if not items:
        return []
    if k <= 1:
        return [rng.choice(items)]
    if len(items) <= k:
        rng.shuffle(items)
        return items[:k]
    return rng.sample(items, k=k)


# ----------------------------
# Phrase banks（更丰富）
# ----------------------------
COMMON_STRONG_CLAIMS = [
    "无效退款", "100%有效", "效果不满意可退", "不满意包退", "品质保障",
    "官方正品", "正品保障", "假一赔十", "全程质检", "严格品控",
    "7天无理由退换", "支持退换", "售后无忧", "极速退款", "破损包赔",
    "48小时发货", "闪电发货", "极速发货", "保价护航",
    "先用后付", "退换无忧", "安心购", "品质优选",
    "支持开票", "正品溯源", "质量问题包退",
]

CAT_CLAIMS: Dict[str, List[str]] = {
    "酒店": ["免费取消", "入住保障", "到店无房赔付", "延迟退房", "24小时前台", "免费寄存", "行李寄存", "可开发票"],
    "洗发水": ["温和不刺激", "敏感头皮可用", "持续留香", "坚持使用更有效", "配方升级", "头皮护理"],
    "平板": ["性能稳定", "续航持久", "护眼模式", "办公学习两相宜", "系统稳定", "售后保障"],
}

CAT_FEATURE_PHRASES: Dict[str, List[str]] = {
    "洗发水": [
        "控油清爽", "去屑止痒", "柔顺顺滑", "蓬松丰盈", "留香持久",
        "修护干枯", "改善毛躁", "深层清洁", "温和配方", "防脱固发",
        "起泡丰富", "易冲洗不残留", "清爽不假滑", "清洁力强",
    ],
    "酒店": [
        "隔音安静", "卫生整洁", "床品舒适", "空调给力", "热水稳定",
        "早餐丰富", "地理位置便利", "交通方便", "房间宽敞", "服务贴心",
        "环境安静", "设施齐全", "性价比高", "入住便捷",
    ],
    "平板": [
        "续航持久", "运行流畅", "屏幕清晰", "触控灵敏", "轻薄便携",
        "扬声器立体", "护眼模式", "发热控制", "学习办公", "影音娱乐",
        "多任务分屏", "系统稳定", "键盘适配", "书写体验",
    ],
}

COMMON_FEATURE_PHRASES = [
    "核心功能稳定", "体验顺畅", "做工扎实", "材质耐用", "细节到位",
    "使用方便", "易上手", "外观简洁", "性能够用", "满足日常",
    "设计合理", "稳定可靠", "实用性强",
]

SERVICE_PHRASES = [
    "支持退换", "售后响应快", "质保服务", "安心保障", "售后无忧",
    "正品保障", "极速退款", "退换无忧",
]

PROMO_TEMPLATES = [
    "【{cat}】主打：{k1}、{k2}。{claim}。",
    "【{cat}】亮点：{k1}；{k2}。{claim}。",
    "【{cat}】推荐理由：{k1}、{k2}，{claim}。",
    "【{cat}】核心卖点：{k1}+{k2}。{claim}。",
    "【{cat}】{k1}｜{k2}。{claim}。",
    "【{cat}】升级体验：{k1} + {k2}；{claim}。",
    "【{cat}】主推：{k1}/{k2}，{claim}。",
]


# ----------------------------
# Price series
# ----------------------------
def _gen_price_series(rng: random.Random, days: int) -> Tuple[List[str], List[float], List[str]]:
    base = rng.uniform(30, 350)
    dates = [(datetime(2025, 1, 1) + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days)]
    prices: List[float] = []
    tags: List[str] = []

    mode = rng.random()
    fake_discount = mode < 0.30
    high_spike = 0.30 <= mode < 0.40
    low_spike = 0.40 <= mode < 0.48

    inc_ratio = rng.uniform(0.18, 0.50) if fake_discount else 0.0
    spike_ratio = rng.uniform(0.25, 0.80)

    for i in range(days):
        noise = rng.uniform(-2.0, 2.0)
        p = base + noise
        tag = "base"

        if fake_discount:
            if 10 <= i < 25:
                p = base * (1.0 + inc_ratio) + noise
                tag = "raise"
            elif 25 <= i < 45:
                p = base * (1.0 + rng.uniform(-0.03, 0.03)) + noise
                tag = "drop"

        if high_spike and 20 <= i < 28:
            p = base * (1.0 + spike_ratio) + noise
            tag = "high_spike"

        if low_spike and 35 <= i < 42:
            p = base * (1.0 - min(0.60, spike_ratio)) + noise
            tag = "low_spike"

        prices.append(max(1.0, float(p)))
        tags.append(tag)

    return dates, prices, tags


# ----------------------------
# Promo building
# ----------------------------
def _fallback_keywords(cat: str) -> List[str]:
    cat = (cat or "").strip()
    if cat in CAT_FEATURE_PHRASES:
        return CAT_FEATURE_PHRASES[cat][:]
    return COMMON_FEATURE_PHRASES[:]


def _pick_claim(rng: random.Random, cat: str) -> str:
    pool = []
    if cat in CAT_CLAIMS:
        pool.extend(CAT_CLAIMS[cat])
    pool.extend(COMMON_STRONG_CLAIMS)
    pool = [p for p in pool if not _is_bad_kw(p)]
    return rng.choice(pool) if pool else "售后无忧"


def _pick_promo_template(rng: random.Random) -> str:
    return rng.choice(PROMO_TEMPLATES)


def _sanitize_keywords(kws: List[str]) -> List[str]:
    kws = [str(k).strip() for k in kws if k and str(k).strip()]
    kws = [k for k in kws if not _is_bad_kw(k)]

    out = []
    for k in kws:
        if any(k in x or x in k for x in out):
            continue
        out.append(k)
    return out


def _choose_keywords_for_product(
    rng: random.Random,
    miner: KeywordMiner,
    cat: str,
    texts: List[str],
    topn: int = 2,
    kw_sample_per_product: int = 800,
) -> List[str]:
    if len(texts) > kw_sample_per_product:
        sample_texts = rng.sample(texts, kw_sample_per_product)
    else:
        sample_texts = texts

    kws = miner.extract_keywords(sample_texts, cat=cat, topn=topn)
    kws = _sanitize_keywords(kws)

    if len(kws) < topn:
        fb = _sanitize_keywords(_fallback_keywords(cat))
        kws = (kws + fb)[:topn]

    if len(kws) < topn:
        kws = ["核心功能稳定", "体验顺畅"][:topn]

    return kws


# ----------------------------
# New: synthesize product_id when missing
# ----------------------------
def _synthesize_product_ids(
    df: pd.DataFrame,
    num_products: int,
    min_reviews_per_product: int,
    seed: int,
) -> pd.DataFrame:
    """
    当原始数据没有 product_id 时：
    - 先按 cat 分组
    - 每个 cat 分配若干“合成商品”
    - 将该 cat 的评论均匀分桶到这些商品里
    """
    rng = random.Random(seed)
    df = df.copy()

    df["cat"] = df["cat"].astype(str).map(lambda x: _clean_text(x) or "未知")
    df["text"] = df["text"].astype(str).map(_clean_text)
    df = df[df["text"].str.len() > 0].copy()

    cat_counts = df["cat"].value_counts().to_dict()
    total = sum(cat_counts.values()) if cat_counts else 0
    if total <= 0:
        raise ValueError("数据为空，无法合成 product_id。")

    # 先按占比给每个类目分配商品数（至少1个）
    cat_to_k = {}
    cats = list(cat_counts.keys())

    # 初分配
    for c in cats:
        ratio = cat_counts[c] / total
        k = max(1, int(round(num_products * ratio)))
        cat_to_k[c] = k

    # 调整总数到 num_products
    cur = sum(cat_to_k.values())
    if cur != num_products:
        # 排序按样本量大优先增减
        cats_sorted = sorted(cats, key=lambda x: cat_counts[x], reverse=True)
        while cur > num_products:
            for c in cats_sorted:
                if cur <= num_products:
                    break
                if cat_to_k[c] > 1:
                    cat_to_k[c] -= 1
                    cur -= 1
        while cur < num_products:
            for c in cats_sorted:
                if cur >= num_products:
                    break
                cat_to_k[c] += 1
                cur += 1

    # 现在按 cat 分桶生成 product_id
    new_pids = []
    for cat, sub in df.groupby("cat"):
        k = cat_to_k.get(cat, 1)

        # 如果评论太少，k 要降下来，否则无法满足 min_reviews_per_product
        max_k_by_min = max(1, len(sub) // max(1, min_reviews_per_product))
        k = min(k, max_k_by_min) if max_k_by_min > 0 else 1
        k = max(1, k)

        # 打乱顺序再分桶
        idxs = sub.index.tolist()
        rng.shuffle(idxs)

        for j, idx in enumerate(idxs):
            bucket = j % k
            pid = f"{cat}_{bucket:02d}"
            new_pids.append((idx, pid))

    pid_series = pd.Series({idx: pid for idx, pid in new_pids})
    df["product_id"] = df.index.map(pid_series).astype(str)

    # 如果某些商品桶太小（<min_reviews），合并到同类目桶
    # 简单做法：再次迭代修正
    for cat, sub in df.groupby("cat"):
        counts = sub["product_id"].value_counts()
        small_pids = counts[counts < min_reviews_per_product].index.tolist()
        if not small_pids:
            continue
        big_pids = counts[counts >= min_reviews_per_product].index.tolist()

        # 如果没有 big_pids，就只能把 k 降到 1
        if not big_pids:
            df.loc[sub.index, "product_id"] = f"{cat}_00"
            continue

        for spid in small_pids:
            spid_idxs = sub[sub["product_id"] == spid].index.tolist()
            # 轮询塞进大桶
            for t, idx in enumerate(spid_idxs):
                df.at[idx, "product_id"] = big_pids[t % len(big_pids)]

    return df


# ----------------------------
# Main
# ----------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project_root", type=str, default=".")
    ap.add_argument("--num_products", type=int, default=200)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min_reviews_per_product", type=int, default=80)
    ap.add_argument("--days", type=int, default=60, help="price_history 天数")
    ap.add_argument("--kw_sample_per_product", type=int, default=800, help="每个商品用于挖关键词的评论抽样数")
    ap.add_argument("--df_sample_per_product", type=int, default=250, help="每个商品用于DF统计的抽样数")
    ap.add_argument("--max_df_ratio", type=float, default=0.18, help="DF比例阈值（越小越严格）")
    args = ap.parse_args()

    project_root = Path(args.project_root).resolve()
    in_path = project_root / "data" / "processed" / "labeled_all.csv"
    out_dir = project_root / "data" / "demo"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[DEBUG] project_root =", project_root, flush=True)
    print("[DEBUG] in_path      =", in_path, flush=True)
    print("[DEBUG] in_exists    =", in_path.exists(), flush=True)

    if not in_path.exists():
        raise FileNotFoundError(f"找不到 {in_path}，请确认 data/processed/labeled_all.csv 已生成。")

    df = pd.read_csv(in_path)
    df = _ensure_columns(df)

    df["text"] = df["text"].astype(str).map(_clean_text)
    df["cat"] = df["cat"].astype(str).map(lambda x: _clean_text(x) or "未知")
    df["review_id"] = df["review_id"].astype(str)
    df = df[df["text"].str.len() > 0].copy()

    # 关键：如果没有 product_id，就自动合成
    if "product_id" not in df.columns:
        print("[WARN] labeled_all.csv 没有 product_id，将自动合成商品桶。", flush=True)
        df = _synthesize_product_ids(
            df=df,
            num_products=args.num_products,
            min_reviews_per_product=args.min_reviews_per_product,
            seed=args.seed,
        )
    else:
        df["product_id"] = df["product_id"].astype(str)

    # 过滤：只保留我们需要的商品数量（若合成后超出）
    # 这里按评论数降序取前 num_products
    pid_counts = df["product_id"].value_counts()
    top_pids = pid_counts.head(args.num_products).index.tolist()
    df_demo = df[df["product_id"].isin(top_pids)].copy()

    # 构建 DF（用于过滤“太泛”的词）
    rng = random.Random(args.seed)
    product_texts: Dict[str, List[str]] = {}
    for pid, sub in df_demo.groupby("product_id"):
        product_texts[str(pid)] = sub["text"].tolist()

    miner = KeywordMiner(
        KeywordMinerConfig(
            max_df_ratio=args.max_df_ratio,
            sample_reviews_per_product_for_df=args.df_sample_per_product,
            seed=args.seed,
        )
    )
    miner.build_df(product_texts)

    # products.csv
    products_rows = []
    for pid, sub in df_demo.groupby("product_id"):
        pid = str(pid)
        cat = str(sub["cat"].iloc[0])
        texts = sub["text"].tolist()

        kws = _choose_keywords_for_product(
            rng=rng,
            miner=miner,
            cat=cat,
            texts=texts,
            topn=2,
            kw_sample_per_product=args.kw_sample_per_product,
        )

        claim = _pick_claim(rng, cat)
        extra = _safe_pick(rng, [x for x in SERVICE_PHRASES if not _is_bad_kw(x)], k=1)
        extra_phrase = extra[0] if extra else ""

        tpl = _pick_promo_template(rng)
        k1, k2 = kws[0], kws[1]
        claim2 = f"{claim} {extra_phrase}".strip() if extra_phrase and extra_phrase not in claim else claim
        promo_text = tpl.format(cat=cat, k1=k1, k2=k2, claim=claim2)
        promo_text = promo_text.replace("。。", "。").strip()

        # 最终安全门：避免任何禁词出现（原 BAN + demo 禁用）
        if any(s in promo_text for s in BAN_SUBSTRINGS) or any(s in promo_text for s in DEMO_PROMO_BAN_SUBSTRINGS):
            fb = [x for x in _fallback_keywords(cat) if not _is_bad_kw(x)]
            if len(fb) < 2:
                fb = ["核心功能稳定", "体验顺畅"]
            promo_text = f"【{cat}】主打：{fb[0]}、{fb[1]}。{claim}。"

        products_rows.append({"product_id": pid, "cat": cat, "promo_text": promo_text})

    products_df = pd.DataFrame(products_rows).sort_values(["cat", "product_id"]).reset_index(drop=True)

    # reviews.csv
    # 注意：你的原数据列叫 id，这里我们统一写 review_id
    reviews_df = df_demo[["product_id", "review_id", "text", "label", "cat"]].copy()

    # price_history.csv
    price_rows = []
    for pid in products_df["product_id"].tolist():
        dates, prices, tags = _gen_price_series(rng, days=args.days)
        for d, p, tag in zip(dates, prices, tags):
            price_rows.append({"product_id": pid, "date": d, "price": float(p), "tag": tag})
    price_df = pd.DataFrame(price_rows)

    # 写出
    products_out = out_dir / "products.csv"
    reviews_out = out_dir / "reviews.csv"
    price_out = out_dir / "price_history.csv"

    products_df.to_csv(products_out, index=False, encoding="utf-8")
    reviews_df.to_csv(reviews_out, index=False, encoding="utf-8")
    price_df.to_csv(price_out, index=False, encoding="utf-8")

    print("[OK] demo 数据已生成：", flush=True)
    print("  ", products_out, flush=True)
    print("  ", reviews_out, flush=True)
    print("  ", price_out, flush=True)
    print(f"products: {len(products_df)} reviews: {len(reviews_df)} price rows: {len(price_df)}", flush=True)

    print("[SAMPLE promo_text]", flush=True)
    sample_n = min(10, len(products_df))
    for _, r in products_df.sample(n=sample_n, random_state=args.seed).iterrows():
        print(" -", r["product_id"], ":", r["promo_text"], flush=True)


if __name__ == "__main__":
    main()
