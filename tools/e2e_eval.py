"""階段二步驟 9：整條流程評估（看圖 → 查說明書 → 技師回答）。

為了省額度，看圖結果直接用步驟 2b 已存的 results/step2_groq_v2_<set>.jsonl（prompt v2，不重新呼叫）。
比較兩種情境：
  auto       直接用 AI 看圖的零件（使用者沒有修正）
  confirmed  使用者在下拉選單確認／修正成正確零件（用標註的 part_id）
兩者零件相同時只呼叫一次 LLM。

檢索、補章節、門檻、prompt 都和 photo_assistant.ipynb 第 15.3 節相同（人設與規則直接從 notebook 讀出）。

用法（ROG，先啟用 venv）：
  $env:GROQ_API_KEY="你的金鑰"
  python tools/e2e_eval.py              # 驗證組 12 張
  python tools/e2e_eval.py --sets dev val

輸出：results/step9_e2e.jsonl、docs/step9_answers.md（逐題回答，給人工判讀）
"""
import argparse, csv, json, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from vision_test import PARTS
from retrieval_test import load_kb, load_model, Searcher, SIMILARITY_THRESHOLD

PART_DOCS = {
    "tonearm": "doc_006", "tonearm_pivot": "doc_006", "counterweight": "doc_006",
    "headshell": "doc_007", "cartridge_wiring": "doc_007", "stylus": "doc_008",
    "lift_lever": "doc_009", "speed_knob": "doc_009", "rca_cable": "doc_004", "dc_jack": "doc_004",
    "dustcover_hinge": "doc_003", "packaging": "doc_005",
    "belt_subplatter": None, "motor_pulley": None, "motor_pcb": None, "other": None,
}
NOT_IN_MANUAL = re.compile(r"說明書(沒有|未|並未|中沒有|裡沒有|上沒有)|沒有提到|未提及|未說明|沒有寫")
SETS = {"dev": ("testset/photos.csv", "results/step2_groq_v2_dev.jsonl"),
        "val": ("testset/photos_val.csv", "results/step2_groq_v2_val.jsonl")}


def load_notebook_prompt(g):
    """從 photo_assistant.ipynb 取出 SYSTEM_PROMPT、build_messages、call_llm、normalize_citations。"""
    nb = json.load(open(ROOT / "photo_assistant.ipynb", encoding="utf-8"))
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    prompt_cell = next(c for c in cells if c.startswith("# 🔧 與老師範例不同：SYSTEM_PROMPT"))
    exec(prompt_cell.split("print(build_messages")[0], g)
    exec(next(c for c in cells if c.startswith("def safe_api_error")), g)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sets", nargs="+", choices=list(SETS), default=["val"])
    ap.add_argument("--sleep", type=float, default=30, help="每次 LLM 呼叫間隔（免費方案每分鐘 8K tokens）")
    a = ap.parse_args()

    import aisuite as ai
    g = {"json": json, "re": re}
    load_notebook_prompt(g)
    g.update(client=ai.Client(provider_configs={"groq": {"timeout": 90.0, "max_retries": 1}}),
             LLM_MODEL="groq:openai/gpt-oss-120b", TEMPERATURE=0.2, MAX_OUTPUT_TOKENS=4096)

    config, index, documents, ids = load_kb()
    searcher = Searcher(config, index, documents, ids, load_model(config))

    def retrieve(part_id, symptom):
        ranked = searcher.search(f"{PARTS[part_id]}：{symptom}", index.ntotal)
        ctx = ranked[:3]; extra = None
        pd_ = PART_DOCS[part_id]
        if pd_ and pd_ not in [d for d, _ in ctx]:
            extra = next((i + 1, d, s) for i, (d, s) in enumerate(ranked) if d == pd_)
            ctx = ctx + [(extra[1], extra[2])]
        blocked = pd_ is None and ctx[0][1] < SIMILARITY_THRESHOLD
        return ctx, blocked, extra

    records, n_calls = [], 0
    out_path = ROOT / "results/step9_e2e.jsonl"
    with open(out_path, "w", encoding="utf-8") as out:
        for set_name in a.sets:
            csv_path, vision_path = SETS[set_name]
            vision = {json.loads(l)["filename"]: json.loads(l) for l in open(ROOT / vision_path, encoding="utf-8")}
            for row in csv.DictReader(open(ROOT / csv_path, encoding="utf-8")):
                auto_part = vision[row["filename"]]["got"]
                cases = {"auto": auto_part, "confirmed": row["part_id"]}
                cache = {}
                for cond, part in cases.items():
                    if part not in PARTS:
                        continue
                    if part not in cache:
                        ctx, blocked, extra = retrieve(part, row["symptom"])
                        if blocked:
                            answer = "（低於相似度門檻，未呼叫 LLM：說明書沒有相關內容）"
                        else:
                            if n_calls:
                                time.sleep(a.sleep)
                            n_calls += 1
                            results = [{"doc_id": d, "text": documents[d]["text"], "metadata": documents[d]["metadata"]} for d, _ in ctx]
                            q = f"（照片中的零件，使用者已確認：{PARTS[part]}）{row['symptom']}"
                            try:
                                answer = g["normalize_citations"](g["call_llm"](g["build_messages"](q, results)))
                            except RuntimeError as e:
                                print(f"⛔ {row['filename']}：{e}"); answer = None
                        cache[part] = (ctx, blocked, extra, answer)
                    ctx, blocked, extra, answer = cache[part]
                    exp = row["symptom_doc_id"]
                    rec = {"set": set_name, "filename": row["filename"], "condition": cond, "part": part,
                           "part_correct": part == row["part_id"], "symptom": row["symptom"], "expected": exp,
                           "context": [[d, round(s, 4)] for d, s in ctx], "added_by_table": extra and extra[1],
                           "blocked": blocked, "answer": answer}
                    if answer is not None:
                        if exp == "none":
                            rec["says_not_in_manual"] = blocked or bool(NOT_IN_MANUAL.search(answer))
                        else:
                            rec["in_context"] = exp in [d for d, _ in ctx]
                            rec["cites_expected"] = f"[{exp}]" in answer
                    records.append(rec); out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
                    print(f"{set_name} {cond:<9} {row['filename']:<34} 零件{'✅' if rec['part_correct'] else '❌'} "
                          f"預期 {exp:<8} " + (f"說沒寫 {rec.get('says_not_in_manual')}" if exp == "none"
                          else f"在 context {rec.get('in_context')}  引用 {rec.get('cites_expected')}"))

    lines = ["# 步驟 9：整條流程的逐題回答（給人工判讀）", "",
             "欄位：零件是否正確、預期章節、參考章節、回答。人工判讀請在每題最後填「正確／部分正確／錯誤」與原因。", ""]
    for r in records:
        if r["condition"] == "auto" and r["part_correct"]:
            pass  # auto 與 confirmed 相同時只列一次
        elif r["condition"] == "confirmed" and not any(x["filename"] == r["filename"] and x["condition"] == "auto" and not x["part_correct"] for x in records):
            continue
        lines += [f"## {r['filename']}（{r['condition']}）",
                  f"- 零件：{PARTS[r['part']]}（{'正確' if r['part_correct'] else '錯誤'}）",
                  f"- 症狀：{r['symptom']}　預期章節：{r['expected']}",
                  f"- 參考章節：{', '.join(f'{d}({s})' for d, s in r['context'])}" + (f"；對照表補上 {r['added_by_table']}" if r["added_by_table"] else ""),
                  "", (r["answer"] or "（呼叫失敗）"), "", "- 人工判讀：", ""]
    (ROOT / "docs/step9_answers.md").write_text("\n".join(lines), encoding="utf-8")

    print("\n== 統計 ==")
    for cond in ["auto", "confirmed"]:
        rs = [r for r in records if r["condition"] == cond and r.get("answer") is not None]
        yes = [r for r in rs if r["expected"] != "none"]; no = [r for r in rs if r["expected"] == "none"]
        print(f"{cond:<9} 零件正確 {sum(r['part_correct'] for r in rs)}/{len(rs)}｜說明書有寫：正確章節在 context {sum(r['in_context'] for r in yes)}/{len(yes)}、"
              f"回答引用正確章節 {sum(r['cites_expected'] for r in yes)}/{len(yes)}｜說明書沒寫：回答說沒寫 {sum(r['says_not_in_manual'] for r in no)}/{len(no)}")
    print(f"LLM 呼叫 {n_calls} 次；逐題回答在 docs/step9_answers.md，請人工判讀")


if __name__ == "__main__":
    main()
