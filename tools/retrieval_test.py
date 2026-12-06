"""階段一步驟 3：檢索測試＋中英文比較。

用第七週的向量庫（rag-data.zip，EmbeddingGemma 2＋FAISS），比較三種查詢寫法哪一種最容易找到正確章節：

  A 只有中文症狀              例：「後面這個圓柱要轉到哪裡？」
  B 零件名稱＋中文症狀        例：「唱臂尾端的配重：後面這個圓柱要轉到哪裡？」（零件名稱用步驟 2b prompt v2 的看圖結果）
  C 改寫成英文                用 Groq gpt-oss-120b 把 B 改寫成英文檢索句

計分（對照 testset 的 symptom_doc_id）：
  - 說明書有寫的題目：top-1、top-3 是否找到正確章節
  - 說明書沒寫的題目（none）：記錄最高相似度、有沒有被門檻 0.62 擋下

用法（ROG，先啟用 venv）：
  pip install "sentence-transformers==6.1.0" "transformers==5.20.1" "faiss-cpu==1.15.1" "aisuite[groq]==0.2.0" "groq==0.37.1"
  $env:GROQ_API_KEY="你的金鑰"      # 只有 C 需要
  python tools/retrieval_test.py              # 開發組＋驗證組
  python tools/retrieval_test.py --no-rewrite # 只跑 A、B，不呼叫 API

英文改寫會快取在 results/step3_rewrites.json，重跑不會再花 token。
"""
import argparse, csv, hashlib, io, json, os, re, time, urllib.request, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAG_ZIP_URL = "https://drive.google.com/uc?export=download&id=1_-jACKgzovK9Pmrdkmq1jNG23Fs_c258"
CACHE_DIR = ROOT / ".cache"
SIMILARITY_THRESHOLD = 0.62  # 第七週 RAG02 第 15.1 節
REWRITE_MODEL = "groq:openai/gpt-oss-120b"  # 第七週回答用的模型，純文字、額度和看圖模型分開算

SETS = {
    "dev": ("testset/photos.csv", "results/step2_groq_v2_dev.jsonl"),
    "val": ("testset/photos_val.csv", "results/step2_groq_v2_val.jsonl"),
}

REWRITE_PROMPT = (
    "You turn a turntable owner's question into one short English search query for the "
    "Thorens TD 235 operating instructions (which cover unpacking, dust cover hinges, electrical "
    "connections, tonearm balance, tracking force, anti-skating, mounting a cartridge, replacing "
    "the stylus, speed selection, the lift lever and packing for transport). "
    "Translate faithfully; do not add facts, part numbers or causes the user did not mention. "
    "Output only the query, no quotes.\n\nPart in the photo: {part}\nUser question (Chinese): {symptom}"
)


# ---------- 向量庫（照第七週 RAG02 第 3–6 節） ----------

def load_kb():
    CACHE_DIR.mkdir(exist_ok=True)
    zip_path = CACHE_DIR / "rag-data.zip"
    if not zip_path.exists():
        print("下載 rag-data.zip …")
        with urllib.request.urlopen(RAG_ZIP_URL, timeout=60) as resp:
            zip_path.write_bytes(resp.read())
    zip_bytes = zip_path.read_bytes()
    if not zipfile.is_zipfile(io.BytesIO(zip_bytes)):
        zip_path.unlink()
        raise SystemExit("下載到的不是 ZIP（可能是 Drive 權限頁面），請確認網址。")
    files = {}
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        for name in ["index.faiss", "documents.json", "index_doc_ids.json", "config.json"]:
            files[name] = z.read(name)
    config = json.loads(files["config.json"])
    for name in ["index.faiss", "documents.json", "index_doc_ids.json"]:
        if hashlib.sha256(files[name]).hexdigest() != config["file_sha256"][name]:
            raise SystemExit(f"{name} 完整性檢查失敗")
    kb_dir = CACHE_DIR / "rag-data"; kb_dir.mkdir(exist_ok=True)
    (kb_dir / "index.faiss").write_bytes(files["index.faiss"])
    import faiss
    index = faiss.read_index(str(kb_dir / "index.faiss"))
    documents = {d["doc_id"]: d for d in json.loads(files["documents.json"])}
    index_doc_ids = json.loads(files["index_doc_ids.json"])
    print(f"向量庫：{len(documents)} 篇，zip sha256 {hashlib.sha256(zip_bytes).hexdigest()[:12]}…")
    return config, index, documents, index_doc_ids


def load_model(config):
    import torch
    from sentence_transformers import SentenceTransformer
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device == "cuda" and torch.cuda.is_bf16_supported() else torch.float32
    model = SentenceTransformer(
        config["model_id"], revision=config["model_revision"], token=False, device=device,
        config_kwargs=config["model_config_kwargs"],
        model_kwargs={"dtype": dtype, "attn_implementation": "eager"},
    )
    model.max_seq_length = config["max_seq_length"]
    print(f"Embedding 模型：{config['model_id']}（{device}、{dtype}）")
    return model


class Searcher:
    def __init__(self, config, index, documents, index_doc_ids, model):
        self.config, self.index, self.documents, self.ids, self.model = config, index, documents, index_doc_ids, model

    def search(self, question, top_k=3):
        import faiss, numpy as np
        q = self.config["query_template"].format(question=question.strip())
        v = self.model.encode([q], prompt=self.config["encode_prompt"], convert_to_numpy=True,
                              normalize_embeddings=True, show_progress_bar=False)
        v = np.ascontiguousarray(v, dtype=np.float32); faiss.normalize_L2(v)
        scores, pos = self.index.search(v, top_k)
        return [(self.ids[int(p)], float(s)) for p, s in zip(pos[0], scores[0])]


# ---------- 英文改寫（快取） ----------

def rewrite_fn(cache_path, enabled):
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    client = None

    def rewrite(part, symptom):
        nonlocal client
        key = f"{part}｜{symptom}"
        if key in cache:
            return cache[key]
        if not enabled:
            return None
        if client is None:
            import aisuite as ai
            client = ai.Client(provider_configs={"groq": {"timeout": 90.0, "max_retries": 1}})
        for attempt in range(3):
            try:
                r = client.chat.completions.create(
                    model=REWRITE_MODEL, temperature=0.2, max_tokens=512,
                    messages=[{"role": "user", "content": REWRITE_PROMPT.format(part=part, symptom=symptom)}],
                )
                text = (r.choices[0].message.content or "").strip().strip('"')
                break
            except Exception as e:
                msg = str(e)
                if "API key is missing" in msg:
                    raise SystemExit('沒有設定金鑰：PowerShell 先執行 $env:GROQ_API_KEY="你的金鑰"，或加 --no-rewrite 只跑 A、B。')
                if "429" in msg and "per day" not in msg and attempt < 2:
                    print("   限流，等 60 秒後重試"); time.sleep(60); continue
                raise SystemExit(f"英文改寫失敗：{msg[:300]}")
        cache[key] = text
        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
        return text

    return rewrite


# ---------- 主程式 ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sets", nargs="+", choices=list(SETS), default=list(SETS))
    ap.add_argument("--no-rewrite", action="store_true", help="不呼叫 API，只跑 A、B（已快取的英文改寫仍會用）")
    a = ap.parse_args()

    config, index, documents, ids = load_kb()
    searcher = Searcher(config, index, documents, ids, load_model(config))
    out_dir = ROOT / "results"; out_dir.mkdir(exist_ok=True)
    rewrite = rewrite_fn(out_dir / "step3_rewrites.json", not a.no_rewrite)

    records = []
    for set_name in a.sets:
        csv_path, vision_path = SETS[set_name]
        rows = list(csv.DictReader(open(ROOT / csv_path, encoding="utf-8")))
        vision = {}
        if (ROOT / vision_path).exists():
            for line in open(ROOT / vision_path, encoding="utf-8"):
                r = json.loads(line); vision[r["filename"]] = r
        for row in rows:
            v = vision.get(row["filename"], {})
            part = (json.loads(v["raw"]).get("part_name") if v.get("raw") else None) or row["part"]
            queries = {
                "A_zh": row["symptom"],
                "B_zh_part": f"{part}：{row['symptom']}",
                "C_en": rewrite(part, row["symptom"]),
            }
            expected = row["symptom_doc_id"]
            for variant, q in queries.items():
                if not q:
                    continue
                top = searcher.search(q, 3)
                rec = {
                    "set": set_name, "filename": row["filename"], "variant": variant, "query": q,
                    "expected": expected, "top": top, "top1_score": round(top[0][1], 4),
                    "blocked": top[0][1] < SIMILARITY_THRESHOLD,
                }
                if expected != "none":
                    got = [d for d, _ in top]
                    rec["hit1"] = got[0] == expected
                    rec["hit3"] = expected in got
                records.append(rec)
            mark = " ".join(
                ("✅" if r.get("hit1") else "🟡" if r.get("hit3") else "❌") if expected != "none"
                else f"({r['top1_score']:.2f})"
                for r in records if r["filename"] == row["filename"] and r["set"] == set_name
            )
            print(f"{set_name} {row['filename']:<34} 預期 {expected:<8} A/B/C {mark}")

    out_path = out_dir / "step3_retrieval.jsonl"
    with open(out_path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print("\n說明書有寫的題目（top-1 / top-3 命中）：")
    for set_name in a.sets:
        for variant in ["A_zh", "B_zh_part", "C_en"]:
            rs = [r for r in records if r["set"] == set_name and r["variant"] == variant and r["expected"] != "none"]
            if rs:
                print(f"  {set_name} {variant:<10} top-1 {sum(r['hit1'] for r in rs)}/{len(rs)}  top-3 {sum(r['hit3'] for r in rs)}/{len(rs)}")
    print(f"\n說明書沒寫的題目（最高相似度；低於 {SIMILARITY_THRESHOLD} 會被門檻擋下）：")
    for set_name in a.sets:
        for variant in ["A_zh", "B_zh_part", "C_en"]:
            rs = [r for r in records if r["set"] == set_name and r["variant"] == variant and r["expected"] == "none"]
            if rs:
                s = sorted(r["top1_score"] for r in rs)
                print(f"  {set_name} {variant:<10} 最低 {s[0]:.3f}  最高 {s[-1]:.3f}  被擋 {sum(r['blocked'] for r in rs)}/{len(rs)}")
    print(f"\n結果存在 {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
