"""階段一步驟 4：標註測試。

告訴模型照片裡的零件名稱（實際系統中，使用者會先在下拉選單確認零件），
請它框出零件位置，再把框畫在照片上，由人工判斷「框得準／部分框到／框錯」。

用法：
  $env:GROQ_API_KEY="你的金鑰"
  python tools/bbox_test.py                 # 驗證組 12 張
  python tools/bbox_test.py --limit 2       # 先試 2 張
  python tools/bbox_test.py --redraw        # 不呼叫 API，用已存的回答重畫

輸出：
  results/step4_bbox.jsonl         每張的原始回答與換算後的框
  results/step4_boxes/*.jpg        畫上框的照片
  results/step4_sheet.jpg          12 張的總覽圖
"""
import argparse, csv, json, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vision_test import PARTS, image_b64, call_groq, MAX_SIDE  # 沿用步驟 2 的縮圖與呼叫方式

ROOT = Path(__file__).resolve().parent.parent

PROMPT = (
    "這是一台 Thorens TD 235 黑膠唱盤的照片。照片裡有「{part}」。"
    "請框出這個零件在照片中的位置。\n"
    "座標用相對比例：整張照片左上角是 (0, 0)、右下角是 (1000, 1000)。"
    "框要剛好包住這個零件，不要包含旁邊其他零件。\n"
    '只輸出一個 JSON 物件：{{"bbox": [x1, y1, x2, y2], "found": true 或 false, '
    '"position": "用一句中文描述零件在照片的哪個位置，例如「畫面中央偏左」"}}。'
    "看不到這個零件就回 found: false。"
)


def to_pixels(bbox, w, h, sent_w, sent_h):
    """把模型回的 0–1000 座標換成原圖像素。

    2026-12-07 實測：模型的 0–1000 是以照片「長邊」為基準（x、y 同一個比例），
    不是寬、高各自 0–1000。直式照片照寬、高分開換算，框會往左偏。
    如果數值超過 1000，視為送出那張縮圖的像素座標。
    """
    x1, y1, x2, y2 = [float(v) for v in bbox]
    if max(x1, y1, x2, y2) > 1000:
        s = w / sent_w
        return [x1 * s, y1 * s, x2 * s, y2 * s], "pixels"
    L = max(w, h)
    return [x1 / 1000 * L, y1 / 1000 * L, x2 / 1000 * L, y2 / 1000 * L], "long_side"


def draw(img, box, label):
    d = ImageDraw.Draw(img)
    width = max(4, img.width // 200)
    d.rectangle(box, outline=(255, 40, 40), width=width)
    try:
        font = ImageFont.truetype("msjh.ttc", max(24, img.width // 40))  # Windows 微軟正黑體
    except OSError:
        try:
            font = ImageFont.truetype("NotoSansCJK-Regular.ttc", max(24, img.width // 40))
        except OSError:
            font = ImageFont.load_default()
    d.text((box[0] + width, max(0, box[1] - img.width // 30)), label, fill=(255, 40, 40), font=font)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="testset/photos_val.csv")
    ap.add_argument("--model", default="qwen/qwen3.8-27b")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--sleep", type=float, default=20)
    ap.add_argument("--redraw", action="store_true", help="不呼叫 API，用 results/step4_bbox.jsonl 的原始回答重新換算、重畫")
    a = ap.parse_args()

    rows = list(csv.DictReader(open(ROOT / a.csv, encoding="utf-8")))[: a.limit]
    photo_dir = ROOT / ("photos_val" if "val" in Path(a.csv).stem else "photos")
    out_dir = ROOT / "results"; box_dir = out_dir / "step4_boxes"; box_dir.mkdir(parents=True, exist_ok=True)
    records = []
    saved = {}
    if a.redraw:
        saved = {json.loads(l)["filename"]: json.loads(l)["raw"] for l in open(out_dir / "step4_bbox.jsonl", encoding="utf-8")}
        rows = [r for r in rows if r["filename"] in saved]
    with open(out_dir / "step4_bbox.jsonl", "w", encoding="utf-8") as out:
        for i, row in enumerate(rows):
            if i and a.sleep and not a.redraw:
                time.sleep(a.sleep)
            part = PARTS[row["part_id"]]
            path = photo_dir / row["filename"]
            img = Image.open(path).convert("RGB")
            small = img.copy(); small.thumbnail((MAX_SIDE, MAX_SIDE))
            raw = err = None
            for attempt in range(0 if a.redraw else 3):
                try:
                    raw = call_groq(image_b64(path), a.model, PROMPT.format(part=part)); err = None; break
                except Exception as e:
                    err = str(e)[:500]
                    if "API key is missing" in err:
                        raise SystemExit('沒有設定金鑰：PowerShell 先執行 $env:GROQ_API_KEY="你的金鑰"')
                    if "429" in err and "per day" not in err:
                        print("   限流，等 60 秒後重試"); time.sleep(60); continue
                    break
            if a.redraw:
                raw = saved[row["filename"]]
            if err:
                print(f"⛔ {row['filename']} 呼叫失敗：{err}"); break
            rec = {"filename": row["filename"], "part_id": row["part_id"], "raw": raw, "box": None, "coord": None}
            try:
                ans = json.loads(raw)
                rec["found"] = ans.get("found"); rec["position"] = ans.get("position")
                if ans.get("found") is not False and isinstance(ans.get("bbox"), list) and len(ans["bbox"]) == 4:
                    box, kind = to_pixels(ans["bbox"], img.width, img.height, small.width, small.height)
                    box = [max(0, min(box[0], box[2])), max(0, min(box[1], box[3])),
                           min(img.width, max(box[0], box[2])), min(img.height, max(box[1], box[3]))]
                    rec["box"] = [round(v) for v in box]; rec["coord"] = kind
                    rec["area_ratio"] = round((box[2] - box[0]) * (box[3] - box[1]) / (img.width * img.height), 3)
                    draw(img, box, row["part_id"])
            except (json.JSONDecodeError, TypeError, ValueError):
                pass
            img.thumbnail((MAX_SIDE, MAX_SIDE)); img.save(box_dir / row["filename"], "JPEG", quality=85)
            records.append(rec); out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
            print(f"{row['filename']:<34} {row['part_id']:<16} 框 {rec['box']}（{rec['coord']}，占畫面 {rec.get('area_ratio')}）{rec.get('position')}")

    # 總覽圖：4 欄
    W = 400; cols = 4; thumbs = []
    for r in records:
        t = Image.open(box_dir / r["filename"]); t.thumbnail((W, W)); thumbs.append((r["filename"], t))
    if thumbs:
        rows_n = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (W * cols, (W + 24) * rows_n), "white"); d = ImageDraw.Draw(sheet)
        for k, (name, t) in enumerate(thumbs):
            x, y = (k % cols) * W, (k // cols) * (W + 24)
            sheet.paste(t, (x, y)); d.text((x + 4, y + W + 4), name, fill="black")
        sheet.save(out_dir / "step4_sheet.jpg", "JPEG", quality=85)
    print(f"\n完成 {len(records)} 張；框畫在 results/step4_boxes/，總覽圖 results/step4_sheet.jpg")


if __name__ == "__main__":
    main()
