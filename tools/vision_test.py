"""階段一步驟 2：看圖測試。

把 testset/photos.csv 的每張照片送給 vision model，要求用 JSON 回答零件代號，
自動和標註比對，結果存成 results/step2_<backend>.jsonl。

用法：
  # Groq（金鑰放環境變數，不要寫進檔案）
  export GROQ_API_KEY=...
  python tools/vision_test.py --backend groq

  # 本機 Ollama（ROG 上，模型 qwen3-vl:4b-instruct）
  python tools/vision_test.py --backend ollama

  # 只跑前幾張試試
  python tools/vision_test.py --backend groq --limit 3

需要的套件：pillow；groq 另需 aisuite[groq]==0.2.0、groq==0.37.1；ollama 只用標準函式庫。
"""
import argparse, base64, csv, io, json, os, time, urllib.request
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

# 零件代號清單：模型只能從這裡選，才能自動計分
PARTS = {
    "tonearm": "唱臂整體（tonearm）",
    "tonearm_pivot": "唱臂支點／針壓刻度／抗滑（anti-skating）刻度盤",
    "counterweight": "唱臂尾端的配重（counterweight）",
    "headshell": "唱頭殼（headshell）與固定螺絲",
    "cartridge_wiring": "唱頭背面的四條接線",
    "stylus": "唱針（stylus）",
    "lift_lever": "唱臂升降桿（lift lever）",
    "speed_knob": "轉速切換旋鈕（33／45）",
    "rca_cable": "RCA 訊號線與地線",
    "dc_jack": "機身背面電源插孔與出線口",
    "dustcover_hinge": "防塵蓋鉸鏈",
    "packaging": "原廠紙箱與包裝材",
    "belt_subplatter": "內盤與驅動皮帶（拿掉唱盤後）",
    "motor_pulley": "馬達 pulley（皮帶輪）",
    "motor_pcb": "馬達控制電路板",
    "other": "以上都不是",
}

PROMPT = (
    "這是一台 Thorens TD 235 黑膠唱盤的照片。請判斷照片的主角是哪個零件，"
    "只能從下面的代號選一個：\n"
    + "\n".join(f"- {k}：{v}" for k, v in PARTS.items())
    + "\n\n只輸出一個 JSON 物件，不要有其他文字，格式："
    '{"part_id": "代號", "part_name": "零件中文名稱", '
    '"observation": "照片中觀察到的狀況（例如髒污、生鏽、鬆脫），一句話", '
    '"confidence": 0 到 1 的數字}'
)

MAX_SIDE = 1280  # 兩個模型都用同一個解析度，比較才公平


def image_b64(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()


def call_groq(b64, model):
    import aisuite as ai
    client = ai.Client(provider_configs={"groq": {"timeout": 90.0, "max_retries": 1}})
    r = client.chat.completions.create(
        model=f"groq:{model}",
        messages=[{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
        ]}],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    return r.choices[0].message.content


def call_ollama(b64, model, host):
    body = json.dumps({
        "model": model, "stream": False, "format": "json",
        "options": {"temperature": 0.2, "num_ctx": 8192},
        "messages": [{"role": "user", "content": PROMPT, "images": [b64]}],
    }).encode()
    req = urllib.request.Request(f"{host}/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.load(resp)["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["groq", "ollama"], required=True)
    ap.add_argument("--model", help="預設 groq: qwen/qwen3.8-27b；ollama: qwen3-vl:4b-instruct")
    ap.add_argument("--ollama-host", default="http://localhost:11434")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--sleep", type=float, default=None, help="每次呼叫間隔秒數（Groq 免費方案預設 20）")
    a = ap.parse_args()
    model = a.model or ("qwen/qwen3.8-27b" if a.backend == "groq" else "qwen3-vl:4b-instruct")
    sleep = a.sleep if a.sleep is not None else (20 if a.backend == "groq" else 0)

    rows = list(csv.DictReader(open(ROOT / "testset/photos.csv", encoding="utf-8")))[: a.limit]
    out_dir = ROOT / "results"; out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"step2_{a.backend}.jsonl"
    results = []
    with open(out_path, "w", encoding="utf-8") as out:
        for i, row in enumerate(rows):
            if i and sleep:
                time.sleep(sleep)  # 每張圖約 2K tokens，Groq 免費方案每分鐘 8K tokens
            b64 = image_b64(ROOT / "photos" / row["filename"])
            t0 = time.time(); raw = None; err = None
            try:
                raw = call_groq(b64, model) if a.backend == "groq" else call_ollama(b64, model, a.ollama_host)
            except Exception as e:
                err = str(e)[:300]
            secs = round(time.time() - t0, 1)
            parsed, valid = None, False
            if raw:
                try:
                    parsed = json.loads(raw); valid = isinstance(parsed, dict) and parsed.get("part_id") in PARTS
                except json.JSONDecodeError:
                    pass
            got = parsed.get("part_id") if isinstance(parsed, dict) else None
            accept = {row["part_id"]} | ({row["part_id_alt"]} if row["part_id_alt"] else set())
            rec = {
                "filename": row["filename"], "expected": row["part_id"], "expected_alt": row["part_id_alt"],
                "got": got, "strict": got == row["part_id"], "lenient": got in accept,
                "json_valid": valid, "confidence": parsed.get("confidence") if isinstance(parsed, dict) else None,
                "observation": parsed.get("observation") if isinstance(parsed, dict) else None,
                "seconds": secs, "model": model, "raw": raw, "error": err,
            }
            results.append(rec)
            out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
            mark = "✅" if rec["strict"] else ("🟡" if rec["lenient"] else "❌")
            print(f"{mark} {row['filename']:<36} 預期 {row['part_id']:<16} 得到 {got}  ({secs}s)")

    n = len(results)
    s = sum(r["strict"] for r in results); l = sum(r["lenient"] for r in results); v = sum(r["json_valid"] for r in results)
    print(f"\n{model}：嚴格 {s}/{n}、寬鬆（含可接受的替代答案）{l}/{n}、JSON 合格 {v}/{n}")
    print(f"結果存在 {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
