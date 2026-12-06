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

  # 加了外觀提示的 prompt v2，跑驗證組
  python tools/vision_test.py --backend groq --prompt v2 --csv testset/photos_val.csv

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

PROMPT_V1 = (
    "這是一台 Thorens TD 235 黑膠唱盤的照片。請判斷照片的主角是哪個零件，"
    "只能從下面的代號選一個：\n"
    + "\n".join(f"- {k}：{v}" for k, v in PARTS.items())
    + "\n\n只輸出一個 JSON 物件，不要有其他文字，格式："
    '{"part_id": "代號", "part_name": "零件中文名稱", '
    '"observation": "照片中觀察到的狀況（例如髒污、生鏽、鬆脫），一句話", '
    '"confidence": 0 到 1 的數字}'
)

# v2：依開發組（testset/photos.csv）答錯的地方補上外觀說明。
# 這段是看過開發組結果後才寫的，所以 v2 的真實準確率要用驗證組（photos_val.csv）判斷。
HINTS = """
外觀提示（容易混淆的零件）：
- dustcover_hinge：機身後緣的黑色方塊形塑膠座，透明壓克力防塵蓋的板子插在裡面。常和配重或機身標籤一起入鏡，但如果黑色方塊在畫面中央，主角就是鉸鏈。
- counterweight：唱臂尾端的銀色金屬圓柱。銀色圓柱在畫面中央時選這個。
- tonearm_pivot：唱臂中段的金屬框架，側面和底部有黑白刻度環（針壓、抗滑）。
- motor_pulley：要拿掉唱盤才看得到。銀色金屬底板上小小的黃銅色圓柱，皮帶繞在上面，周圍有很多圓孔。它不是唱臂支點。
- belt_subplatter：大圓形的黑色內盤加上整條皮帶。只看到小小的黃銅輪和一段皮帶時，選 motor_pulley。
- headshell：唱臂最前端的黑色塑膠件，印有 THORENS 字樣，有兩顆固定唱頭的螺絲和一根手指撥桿。
- stylus：唱頭下方的綠色可拆座，裡面有細針。從正前方拍唱頭、綠色件在畫面中央時選 stylus。
- dc_jack：機身背面下緣金屬片上的圓形電源插孔和出線口。
- motor_pcb：綠色電路板。

判斷原則：主角是畫面中央、最大、對焦最清楚的零件。observation 只寫照片裡清楚看得到的狀況，看不清楚就寫「看不清楚」，不要推測。confidence 要反映你真的有多確定，不確定時給低一點的數字。
"""
PROMPT_V2 = PROMPT_V1.replace("\n\n只輸出一個 JSON", HINTS + "\n只輸出一個 JSON")
PROMPTS = {"v1": PROMPT_V1, "v2": PROMPT_V2}
PROMPT = PROMPT_V1

MAX_SIDE = 1280  # 兩個模型都用同一個解析度，比較才公平


def image_b64(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()


def call_groq(b64, model, prompt):
    import aisuite as ai
    client = ai.Client(provider_configs={"groq": {"timeout": 90.0, "max_retries": 1}})
    r = client.chat.completions.create(
        model=f"groq:{model}",
        messages=[{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
        ]}],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    return r.choices[0].message.content


def call_ollama(b64, model, host, prompt):
    body = json.dumps({
        "model": model, "stream": False, "format": "json",
        "options": {"temperature": 0.2, "num_ctx": 8192},
        "messages": [{"role": "user", "content": prompt, "images": [b64]}],
    }).encode()
    req = urllib.request.Request(f"{host}/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.load(resp)["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["groq", "ollama"], required=True)
    ap.add_argument("--model", help="預設 groq: qwen/qwen3.8-27b；ollama: qwen3-vl:4b-instruct")
    ap.add_argument("--ollama-host", default="http://localhost:11434")
    ap.add_argument("--prompt", choices=list(PROMPTS), default="v1")
    ap.add_argument("--csv", default="testset/photos.csv", help="開發組 testset/photos.csv；驗證組 testset/photos_val.csv")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--skip", type=int, default=0, help="跳過前 N 張（中斷後接著跑，結果會附加到同一個檔案）")
    ap.add_argument("--sleep", type=float, default=None, help="每次呼叫間隔秒數（Groq 免費方案預設 20）")
    a = ap.parse_args()
    model = a.model or ("qwen/qwen3.8-27b" if a.backend == "groq" else "qwen3-vl:4b-instruct")
    sleep = a.sleep if a.sleep is not None else (20 if a.backend == "groq" else 0)

    prompt = PROMPTS[a.prompt]
    rows = list(csv.DictReader(open(ROOT / a.csv, encoding="utf-8")))[a.skip:][: a.limit]
    photo_dir = ROOT / ("photos_val" if "val" in Path(a.csv).stem else "photos")
    out_dir = ROOT / "results"; out_dir.mkdir(exist_ok=True)
    set_name = "val" if "val" in Path(a.csv).stem else "dev"
    # 第一次跑的 v1／開發組沿用舊檔名 step2_<backend>.jsonl
    suffix = "" if (a.prompt == "v1" and set_name == "dev") else f"_{a.prompt}_{set_name}"
    out_path = out_dir / f"step2_{a.backend}{suffix}.jsonl"
    results = []
    with open(out_path, "a" if a.skip else "w", encoding="utf-8") as out:
        for i, row in enumerate(rows):
            if i and sleep:
                time.sleep(sleep)  # 每張圖約 2K tokens，Groq 免費方案每分鐘 8K tokens
            b64 = image_b64(photo_dir / row["filename"])
            t0 = time.time(); raw = None; err = None
            for attempt in range(3):
                try:
                    raw = call_groq(b64, model, prompt) if a.backend == "groq" else call_ollama(b64, model, a.ollama_host, prompt)
                    err = None
                    break
                except Exception as e:
                    err = str(e)[:500]
                    if "per day" in err or "TPD" in err or "RPD" in err:
                        break  # 今天的額度用完，重試沒有用
                    if "429" in err or "rate" in err.lower():
                        print(f"   限流，等 60 秒後重試（{attempt + 1}/3）")
                        time.sleep(60)
                        continue
                    break
            if err and not raw:
                print(f"\n⛔ {row['filename']} 呼叫失敗，停止執行：\n{err}")
                if "API key is missing" in err:
                    print('沒有設定金鑰：PowerShell 先執行 $env:GROQ_API_KEY="你的金鑰"（每開新視窗都要重設）。')
                elif "per day" in err:
                    print(f"今天的額度用完；額度回補後用 --skip {a.skip + i} 接著跑剩下的照片。")
                else:
                    print(f"已完成的結果有存下來；排除問題後用 --skip {a.skip + i} 接著跑剩下的照片。")
                break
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
                "seconds": secs, "model": model, "prompt": a.prompt, "raw": raw, "error": err,
            }
            results.append(rec)
            out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
            mark = "✅" if rec["strict"] else ("🟡" if rec["lenient"] else "❌")
            print(f"{mark} {row['filename']:<36} 預期 {row['part_id']:<16} 得到 {got}  ({secs}s)")

    if a.skip:  # 接著跑時，總計要算整個檔案
        results = [json.loads(l) for l in open(out_path, encoding="utf-8")]
    n = len(results)
    s = sum(r["strict"] for r in results); l = sum(r["lenient"] for r in results); v = sum(r["json_valid"] for r in results)
    print(f"\n{model}（prompt {a.prompt}、{set_name}）：嚴格 {s}/{n}、寬鬆（含可接受的替代答案）{l}/{n}、JSON 合格 {v}/{n}")
    def avg(xs):
        xs = [x for x in xs if isinstance(x, (int, float))]
        return f"{sum(xs)/len(xs):.2f}" if xs else "-"
    print(f"平均 confidence：答對 {avg(r['confidence'] for r in results if r['strict'])}、答錯 {avg(r['confidence'] for r in results if not r['strict'])}")
    print(f"結果存在 {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
