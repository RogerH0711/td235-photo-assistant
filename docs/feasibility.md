# 階段一：手動可行性驗證紀錄

對應 `CLAUDE.md` 第 6 節。每一步記錄「做了什麼、結果、結論」。

---

## 步驟 0：確認可用的 vision model（2026-12-04）

### 條件

1. 能從 **Colab** 透過 API 呼叫（助教要能「全部執行」，不能依賴 Roger 本機的 Ollama）
2. 最好能沿用第七週的 `aisuite[groq]==0.2.0`＋`groq==0.37.1`＋Colab Secret `Groq`
3. 最好有免費額度

### 查到的事實（Groq 官方文件，2026-12-04 讀取）

| 項目 | 內容 | 出處 |
|---|---|---|
| Groq 支援圖片輸入的模型 | `qwen/qwen3.8-27b`、`meta-models/muse-spark-open` | `console.groq.com/docs/vision.md` |
| `muse-spark-open` | 限量預覽，要「contact us」申請，**不適合**（助教拿不到） | 同上 |
| `qwen/qwen3.8-27b` | 每次最多 3 張圖、每張圖算 2,048 input tokens、URL 圖片上限 20 MB；支援 JSON mode、tool use；context 131K | 同上 |
| 停用狀況 | `qwen/qwen3.6-27b` 已於 2026-09-14 停用，官方指定的後繼就是 `qwen/qwen3.8-27b`；`qwen3.8-27b` 目前沒有停用公告。舊的 `llama-4-scout`（有視覺）2026-07-17 已停用 | `console.groq.com/docs/deprecations.md` |
| 免費方案額度（官方表格是範例值，實際以自己 console 的 Limits 頁為準） | `qwen/qwen3.8-27b`：30 RPM、1K RPD、8K TPM、200K TPD | `console.groq.com/docs/rate-limits.md` |

> 推論：每張圖 2,048 tokens、每分鐘 8K tokens，所以**每分鐘大約只能送 3 張照片**。跑照片測試集時要在每次呼叫之間停約 20 秒，或遇到 429 時依 `retry-after` 重試。

### 驗證：aisuite 0.2.0 能不能傳圖片

- **讀原始碼**：`aisuite/providers/groq_provider.py` 的 `GroqMessageConverter` 直接繼承 OpenAI 格式的轉換器，dict 形式的 message 原封不動交給 `groq.Groq().chat.completions.create()`。所以 OpenAI 格式的 `{"type": "image_url", ...}` 會照樣送出。
- **實際執行**（`aisuite[groq]==0.2.0`＋`groq==0.37.1`，把 `base_url` 指到本機假伺服器，攔下送出的 request）：

```
endpoint: /openai/v1/chat/completions
model: qwen/qwen3.8-27b
content parts: ['text', 'image_url']
image data URI prefix: data:image/jpeg;base64,/9j/4AA
response_format: {'type': 'json_object'}
reply: {"part":"belt"}
```

結論：**不用換套件、不用新的金鑰**，沿用第七週的 `Groq` secret 就能送圖片，`response_format` 也能傳（步驟 2 要的 JSON 輸出）。

> 這一步只驗證了「request 格式正確」，還沒有真的呼叫 Groq（這個環境沒有 Roger 的金鑰）。真正的回答品質在步驟 2 用實拍照片測。

呼叫方式（期末 notebook 會用的寫法）：

```python
import base64
def image_to_data_url(path):
    with open(path, "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()

response = client.chat.completions.create(
    model="groq:qwen/qwen3.8-27b",
    messages=[{"role": "user", "content": [
        {"type": "text", "text": "這是 Thorens TD 235 唱盤的哪個零件？用 JSON 回答 part、observation、confidence。"},
        {"type": "image_url", "image_url": {"url": image_to_data_url("photos/01_belt.jpg")}},
    ]}],
    response_format={"type": "json_object"},
    temperature=0.2,
)
```

### 候選

| | 候選 | 能給助教跑 | 套件／金鑰 | 免費 | 用途 |
|---|---|---|---|---|---|
| **A（建議）** | Groq `qwen/qwen3.8-27b` | ✅ | 沿用第七週，不用改 | ✅ | 主力 vision model |
| B | Gemini API（aisuite 0.2.0 的 `gemini` provider） | ✅ | 要多裝 `google-genai`、多一個 Secret；aisuite 原始碼註明只收 base64 data URL | 免費額度**尚未查證** | A 不夠準時的備案 |
| C | 本機 Ollama `qwen3-vl:4b-instruct`（第七週 OCR 用的） | ❌ | — | ✅ | 只當步驟 2 的對照組，不能放進繳交的 notebook |

### 待 Roger 決定

### Roger 的決定（2026-12-04）

- ✅ 採用 A（Groq `qwen/qwen3.8-27b`）當主力
- ✅ 步驟 2 加入 C（本機 Ollama `qwen3-vl:4b-instruct`）當對照組，只用在比較，不放進繳交的 notebook
- 期末專案截止日與繳交規格：老師還沒公布

---

## 步驟 1：拍照（Roger 做）

拍自己的 TD 235 EV，每張只拍一個主角零件，背景盡量單純、光線充足、對焦清楚。每張配一句「使用者會怎麼問」的中文症狀，填進 `testset/photos.csv`。

建議清單（`doc_id` 對照第七週的 11 篇；`none` 表示說明書沒寫，用來測「說明書沒寫就說沒寫」）：

| # | 拍什麼 | 對應章節 | 症狀範例 |
|---|---|---|---|
| 01 | 唱盤（platter）與安全彈簧 | doc_003 拆箱與組裝 | 這個金屬片是做什麼的？ |
| 02 | 運輸鎖螺絲（如果還在） | doc_003 | 這顆螺絲要拆嗎？ |
| 03 | 背面接頭（電源 jack、RCA、地線） | doc_004 電源與訊號線連接 | 這條細線要接哪裡？ |
| 04 | 唱臂整體 | doc_006 唱臂與唱頭調整 | 唱臂要怎麼調平衡？ |
| 05 | 配重與針壓刻度近拍 | doc_006 | 這圈數字要轉到多少？ |
| 06 | 抗滑（anti-skating）旋鈕 | doc_006 | 這個旋鈕要調幾？ |
| 07 | 唱頭殼與 collar-lock | doc_007 安裝或更換唱頭 | 唱頭要怎麼拆下來？ |
| 08 | 唱頭背面四色接線 | doc_007 | 這四條線怎麼接？ |
| 09 | 唱針近拍 | doc_008 更換唱針 | 唱針多久要換？ |
| 10 | 左側轉速旋鈕 | doc_009 轉速切換 | 這個旋鈕轉了沒反應 |
| 11 | 升降桿 | doc_009 | 唱臂放下去太快 |
| 12 | 皮帶（拿起唱盤後拍） | none | 皮帶看起來鬆鬆的 |
| 13 | 馬達 pulley | none | 轉速偏慢 |

注意：

- **推上 GitHub 前先移除照片的定位資訊**（iPhone 照片的 EXIF 會帶 GPS），也確認畫面裡沒有住址、證件等個人資訊
- 檔名照 `01_platter.jpg` 這種格式；超過 2 MB 的先縮小（base64 上傳時比較不會被拒）
- `testset/photos.csv` 欄位：`filename,part,doc_id,symptom,note`

### 步驟 1 結果（2026-12-05）

- Roger 拍了 24 張，存在 `photos/`，標註在 `testset/photos.csv`（零件與 doc_id 由 Claude 看圖初標，**待 Roger 確認**；症狀欄由 Roger 填）
- 各章節題數：doc_003 ×2、doc_004 ×2、doc_005 ×2、doc_006 ×7、doc_007 ×5、doc_008 ×1、doc_009 ×2、none ×4（doc_001／002／010／011 是純文字或功能說明，不拍）
- 唱臂（doc_006）占 7 張，算命中率時權重偏高，報告要註明
- 處理方式（`/home/claude/scripts/prepare_photos.py` 的做法）：
  - **依 EXIF Orientation 轉正後再存檔**：24 張裡有 9 張的方向是靠 EXIF 標記，不是像素本身。base64 送給 API 時模型可能不看 EXIF，會看到橫的或倒的照片，所以先轉正
  - 存檔時不帶 EXIF（沒有 GPS、拍攝資訊）
  - 1612 的機身序號已高斯模糊
  - Roger 要求：11 張照片背景的個人雜物（杯子、衣物、零食包裝、手指、腳趾、桌面物品）已模糊，只保留唱盤本體（`/home/claude/scripts/blur_background.py`）
- 2026-12-05 Roger 確認 `testset/photos.csv` 的零件與 doc_id 標註無誤（症狀欄還沒填，步驟 3 才需要）

---

## 步驟 2：看圖測試

### 做法

- 腳本：`tools/vision_test.py`。同一組 24 張照片、同一段 prompt，分別送給 Groq `qwen/qwen3.8-27b` 和本機 Ollama `qwen3-vl:4b-instruct`
- 為了自動計分，模型只能從 16 個零件代號（`PARTS`）裡選一個，輸出 JSON `{part_id, part_name, observation, confidence}`；標註表新增 `part_id`、`part_id_alt` 兩欄
  - **嚴格**：`part_id` 完全對；**寬鬆**：對到 `part_id_alt` 也算（例如 1592 同時拍到唱臂和升降桿）
- 兩個模型都把照片縮到長邊 1280 px，比較才公平
- Groq 每次呼叫間隔 20 秒（免費方案每分鐘 8K tokens、每張圖約 2K tokens），24 張約 8 分鐘
- 腳本已用假伺服器驗證過兩條路徑（圖片尺寸、方向、JSON 解析、非 JSON 回應的處理），**還沒有真的呼叫模型**

### 執行（Roger 做）

```bash
# Mac 或 ROG 都可以；金鑰只放環境變數
pip install pillow "aisuite[groq]==0.2.0" "groq==0.37.1"
export GROQ_API_KEY=...
python tools/vision_test.py --backend groq --limit 3   # 先試 3 張
python tools/vision_test.py --backend groq             # 全部

# ROG（Ollama 要先開著）
python tools/vision_test.py --backend ollama
```

結果存在 `results/step2_groq.jsonl`、`results/step2_ollama.jsonl`，跑完 commit 進 repo。

### 結果（2026-12-05，Roger 在 ROG 上執行）

| | Groq `qwen3.8-27b` | Ollama `qwen3-vl:4b-instruct` |
|---|---|---|
| 零件嚴格命中 | **16/24** | 9/24 |
| 零件寬鬆命中（含替代答案） | **17/24** | 12/24 |
| **章節命中**（零件換算成 doc_id，檢索真正需要的） | **19/24** | 14/24 |
| JSON 合格 | 24/24 | 24/24 |
| 每張秒數 | 約 1–2 秒 | 約 4–6 秒 |

章節命中的換算：tonearm／tonearm_pivot／counterweight → doc_006；headshell／cartridge_wiring → doc_007；stylus → doc_008；lift_lever／speed_knob → doc_009；rca_cable／dc_jack → doc_004；dustcover_hinge → doc_003；packaging → doc_005；belt_subplatter／motor_pulley／motor_pcb → none；`other` 一律算錯。

Groq 答錯的 7 張：

| 照片 | 預期 | 得到 | 章節對嗎 | 判讀 |
|---|---|---|---|---|
| 1592 唱臂與升降桿 | tonearm | tonearm_pivot | ✅ | 照片同時拍到支點，標註本身有模糊空間 |
| 1598 唱針 | stylus | headshell | ❌ | 唱針很小，整個畫面都是唱頭殼 |
| 1599 唱頭殼螺絲 | headshell | dustcover_hinge | ❌ | 真的認錯 |
| 1608 pulley 側面 | motor_pulley | belt_subplatter | ✅ | 皮帶也在畫面裡 |
| 1609 pulley 俯視 | motor_pulley | tonearm_pivot | ❌ | 真的認錯 |
| 1614 防塵蓋鉸鏈 | dustcover_hinge | counterweight | ❌ | 兩個模型的鉸鏈都是 0/2 |
| 1612 鉸鏈＋標籤 | dustcover_hinge | tonearm_pivot | ❌ | 同上 |

### 結論

- **Groq 明顯較好**（章節 19/24 對 14/24），速度也快約 3 倍，維持當主力；4B 的結果留作報告裡的大小模型比較
- 錯誤集中在「零件很小」和「模型不知道長什麼樣子」（防塵蓋鉸鏈、馬達 pulley），JSON 格式完全穩定
- 照片辨識不會 100%，所以系統流程裡的**手動備案（下拉選單選零件）是必要的**，症狀文字也要一起送進檢索，不能只靠照片
- 注意：如果針對這 24 張改 prompt（例如加上「鉸鏈長什麼樣子」），再用同一組照片算分，分數會虛高。要改的話應該另外拍幾張沒看過的照片驗證


### 從錯誤答案看到的兩個問題（2026-12-05）

1. **confidence 沒有用**：Groq 答錯的 8 張，confidence 全部是 0.95；4B 答錯的也都在 0.95–0.98。模型「很確定地答錯」，所以原本設計的「confidence 低於門檻才跳出下拉選單」不會觸發
   - 改成：**每次都把辨識結果顯示給使用者，旁邊放「不對？自己選」的下拉選單**，由使用者確認零件後才檢索
2. **observation 會編造**：1608 Groq 寫「驅動皮帶已脫落並纏繞在中心軸上」，照片裡皮帶其實好好的。observation 不能直接當成事實送進回答，只能當參考，或請使用者確認

### 步驟 2b：prompt v2 ＋ 驗證組

- Roger 決定補照片、改 prompt。**為了避免分數虛高，先把 prompt v2 寫好 commit，再拍驗證組**，驗證組的照片不會拿來改 prompt
- prompt v2（`tools/vision_test.py` 的 `HINTS`）：依開發組答錯的地方補上鉸鏈、配重、支點、pulley、唱頭殼、唱針等的外觀說明，加上「主角＝畫面中央最大最清楚的零件」「observation 不要推測」「confidence 要反映真實把握」
- 驗證組：`photos_val/`＋`testset/photos_val.csv`（格式同開發組）
- 要比較的四組數字：v1／v2 × 開發組／驗證組。**報告裡只把驗證組當作真實準確率**

驗證組拍攝原則：

- 和開發組**不同的角度、距離、光線**，不要跟之前的照片幾乎一樣
- 一張只拍一個主角零件，背景盡量只有唱盤
- 拍好傳給 Claude 處理（轉正、去 EXIF、模糊雜物），處理完再加進 `photos_val/`

| # | 拍什麼 | part_id | doc_id | 為什麼 |
|---|---|---|---|---|
| V1 | 防塵蓋鉸鏈，另一邊或另一個角度，**不要拍到標籤** | dustcover_hinge | doc_003 | 開發組 0/2 |
| V2 | 防塵蓋鉸鏈，蓋子掀起來時的樣子 | dustcover_hinge | doc_003 | 同上 |
| V3 | 馬達 pulley，換個角度或距離 | motor_pulley | none | 開發組 0/2 |
| V4 | 唱針，從側面或下方拍 | stylus | doc_008 | 開發組認成唱頭殼 |
| V5 | 唱頭殼，從正上方拍兩顆螺絲 | headshell | doc_007 | 開發組認成鉸鏈 |
| V6 | 配重，單獨特寫 | counterweight | doc_006 | 和支點混淆 |
| V7 | 升降桿，換個角度 | lift_lever | doc_009 | 對照組：開發組答對，確認 v2 沒有改壞 |
| V8 | RCA 線接在機器上的樣子 | rca_cable | doc_004 | 對照組 |

### 驗證組照片（2026-12-05）

- Roger 拍了 12 張，存在 `photos_val/`，標註在 `testset/photos_val.csv`（由 Claude 看圖初標）
- 內容：鉸鏈 ×3、馬達 pulley ×2、唱針 ×2、唱頭殼 ×1、配重 ×2、升降桿 ×2（對照組）
- V8（RCA 線）沒拍：TD 235 EV 的 RCA 線直接固定在機身上，不能拔下，開發組的 1585 已經涵蓋。驗證組因此沒有 doc_004
- 已轉正、去 EXIF；背景只有木板和唱盤，沒有個人物品，不需要模糊

### 步驟 2b 第一輪結果（2026-12-05）

| | 驗證組 v1 | 驗證組 v2 | 開發組 v2 | 驗證組 4B v2 |
|---|---|---|---|---|
| 嚴格 | 7/12 | 8/12（只有前 9 張有效） | 0/24（全部呼叫失敗） | 6/12 |
| 寬鬆 | 10/12 | 8/12 | — | 7/12 |

- **v2 的後 3 張和開發組 24 張都是 API 呼叫失敗**（`None`、每張只花 0.5–0.9 秒），不是模型認錯。已確認是 Groq 免費方案的每日 token 上限（TPD）：錯誤訊息為 `Limit 200000, Used 199852, Requested 2846`
  - 每張照片約 2,850 tokens（圖 2,048＋prompt v2＋輸出），一天最多約 70 張
  - 推論：額度是逐步回補（錯誤訊息說等約 19 分鐘就夠一張，約每小時 8K tokens），不是午夜一次重置
  - 對期末 notebook 的影響：助教「全部執行」時看圖的照片數要控制，每張都會吃額度
- **前 9 張兩版都有效，可以比較**：v1 嚴格 4/9 → v2 **8/9**。馬達 pulley 0/2 → 2/2、唱頭殼 0/1 → 1/1、唱針 0/2 → 1/2，鉸鏈兩版都 3/3
- v1 在驗證組鉸鏈 3/3 全對：開發組那兩張鉸鏈認錯，比較可能是構圖（標籤、配重一起入鏡），不是模型不認得鉸鏈
- 腳本已改：遇到限流等 60 秒重試，當天額度用完就停止（不再寫出整排 `None`），加上 `--skip N` 可以接著跑

待補（額度恢復後）：

```powershell
python tools/vision_test.py --backend groq --prompt v2 --csv testset/photos_val.csv --skip 9
python tools/vision_test.py --backend groq --prompt v2
```

### 步驟 2b 最終結果（2026-12-07，額度恢復後重跑完整兩組）

「章節命中」＝零件換算成說明書章節後是否正確（檢索真正需要的）。

| | 開發組 24 張 v1 | 開發組 24 張 v2 | **驗證組 12 張 v1** | **驗證組 12 張 v2** | 驗證組 4B v2 |
|---|---|---|---|---|---|
| 零件嚴格命中 | 16/24（67%） | 22/24（92%） | 7/12（58%） | **11/12（92%）** | 6/12 |
| 零件寬鬆命中 | 17/24 | 23/24 | 10/12 | **12/12** | 7/12 |
| 章節命中 | 19/24（79%） | 23/24（96%） | 9/12（75%） | **11/12（92%）** | 8/12 |
| JSON 合格 | 24/24 | 24/24 | 12/12 | 12/12 | 12/12 |
| 每張秒數 | 1–2 | 4–6 | 1–2 | 1–6 | 4 |

結論：

- **採用 prompt v2**。在沒拿來寫 prompt 的驗證組上，章節命中 75% → 92%，零件嚴格命中 58% → 92%，所以進步不是分數虛高
- 開發組 v2（92%）和驗證組 v2（92%）差不多：這次沒觀察到明顯的「在看過的照片上分數偏高」。但驗證組只有 12 張，差 1 張就是 8%，只能說 v2 至少在新照片上沒有變差
- 剩下的錯誤都在「唱針 vs 唱頭殼」（1621、1597）：唱針就裝在唱頭殼下面，兩者經常同時入鏡。產品上靠「不對？自己選」的下拉選單補救
- confidence 不論對錯都是 0.95，仍然沒有參考價值（和步驟 2 結論相同）
- 本機 4B 用 v2 在驗證組章節 8/12，大模型明顯較好，Groq 維持主力
- v2 prompt 較長，每張變慢到約 5 秒、多用一些 token；跑開發組時遇到一次每分鐘限流，腳本自動等 60 秒後重試成功

---

## 步驟 3 準備：症狀欄（2026-12-07）

- 依 Roger 要求，**36 句症狀由 Claude 擬稿**（`testset/photos.csv`、`testset/photos_val.csv` 的 `symptom` 欄），待 Roger 確認；報告與註三要標明
- 撰寫原則：用一般使用者的口語，**避開說明書的英文關鍵字**（例如寫「後面這個圓柱」而不是 counterweight），以免檢索命中率虛高
- 新增 `symptom_doc_id`：這句話「應該檢索到哪一章」，和照片本身的 `doc_id` 不一定相同。例如 1593 拍的是唱臂支點（doc_006），但問的是生鏽，說明書沒寫，所以是 `none`
- 36 句中 `none`（說明書沒寫）共 8 句，用來測「說明書沒寫就說沒寫」
- 2026-12-07 Roger 確認 36 句症狀

## 步驟 3：檢索測試＋中英文比較

### 做法

- 腳本：`tools/retrieval_test.py`。向量庫、embedding 模型、前綴模板、門檻 0.62 都和第七週 RAG02 相同，只換查詢句
- 三種查詢寫法：
  - **A 只有中文症狀**：「後面這個圓柱要轉到哪裡？」
  - **B 零件名稱＋中文症狀**：零件名稱用步驟 2b prompt v2 的看圖結果（實際系統拿得到的資訊，看圖認錯也照用）
  - **C 改寫成英文**：用 Groq `gpt-oss-120b` 把 B 改寫成英文檢索句；prompt 要求忠實翻譯、不加使用者沒說的內容。改寫結果快取在 `results/step3_rewrites.json`
- 計分：說明書有寫的 28 題算 top-1／top-3 命中；說明書沒寫的 8 題看最高相似度和有沒有被門檻擋下
- 已用假向量庫＋假模型＋假 LLM 驗證流程與快取；**還沒有用真的 EmbeddingGemma 跑**（雲端環境連不到 Hugging Face 和 Google Drive）

### 執行（Roger 在 ROG 上）

```powershell
pip install "sentence-transformers==6.1.0" "transformers==5.20.1" "faiss-cpu==1.15.1"
$env:GROQ_API_KEY="你的金鑰"
python tools/retrieval_test.py
```

第一次會下載 rag-data.zip 和 EmbeddingGemma 模型。英文改寫 36 句只用純文字，token 很少。

### 結果（2026-12-07，Roger 在 ROG 上執行）

說明書有寫的 28 題（開發組 18＋驗證組 10）：

| 查詢寫法 | top-1 | top-3 | 有答案題被門檻誤擋 |
|---|---|---|---|
| A 只有中文症狀 | 15/28（54%） | 23/28（82%） | 3 題 |
| **B 零件名稱＋中文症狀** | **21/28（75%）** | **26/28（93%）** | 0 題 |
| C 改寫成英文 | 11/28（39%） | 22/28（79%） | 0 題 |

分組看 B：開發組 top-1 14/18、top-3 16/18；驗證組 top-1 7/10、top-3 10/10。

說明書沒寫的 8 題（最高相似度）：A 最高 0.708、B 最高 0.679、C 最高 0.751；B 和 C 一題都沒被 0.62 門檻擋下。

### 判讀

- **採用 B，不做英文改寫**。B 最好，而且不用多呼叫一次 API
- **C 變差的原因是 Claude 寫的改寫 prompt**：prompt 裡提到「Thorens TD 235 operating instructions」，模型幾乎每句都加上這串字，有幾句甚至只剩「Thorens TD 235 operating instructions PDF」，結果把檢索拉向 doc_001（致用戶信）、doc_002（保固）。換更好的 prompt 也許能改善，但 B 已經夠好，不值得多花 API
- 「零件名稱」的幫助很大：A 只寫「後面這個圓柱」「這個黑色的方塊」，模型不知道在講什麼；加上看圖得到的零件名稱就找得到。這也證明「看圖」這一段對檢索真的有用
- B 剩下的兩個錯都是唱頭接線（1600、1601 → 跑到 doc_010）。「線」太模糊；可以考慮在系統裡加一張「零件 → 章節」對照表，使用者確認零件後，把對應章節一定放進 context
- 門檻 0.62 只擋得掉離題問題：B 寫法下，「說明書沒寫」題的分數（最高 0.679）和有答案題（最低 0.645）重疊，和第七週結論相同。有沒有寫要靠 prompt 規則讓模型說「說明書沒有提到」
- 用 A 寫法時門檻會誤擋 3 題有答案的問題，B 寫法則 0 題，是採用 B 的另一個理由

---

## 步驟 4：標註測試

### 做法

- 腳本：`tools/bbox_test.py`，用驗證組 12 張
- **直接告訴模型零件名稱**，只請它框位置。實際系統裡使用者會先在下拉選單確認零件，所以這樣測的是「定位」本身，不受看圖認錯影響
- 座標要求 0–1000 的相對比例；模型如果回超過 1000 的數字，當作送出那張縮圖的像素座標換算
- 沒有標準答案可以自動算分，腳本把框畫在照片上（`results/step4_boxes/`）並拼成總覽圖（`results/step4_sheet.jpg`），**由 Roger 和 Claude 人工判斷**：框得準／部分框到／框錯
- 同時請模型回一句文字位置（例如「畫面中央偏左」），框不準時改用文字指位
- 已用假伺服器驗證座標換算、畫框和總覽圖；還沒有用真的模型跑

### 執行（Roger 在 ROG 上）

```powershell
$env:GROQ_API_KEY="你的金鑰"
python tools/bbox_test.py
```

### 結果（2026-12-07，Roger 在 ROG 上執行驗證組 12 張）

**發現座標換算的 bug**：第一次畫出來的框，直式照片全部往左偏，橫式照片大致正常。用存下來的原始回答（不重新呼叫 API）試另一種換算後確認：

- 模型回的 0–1000 座標是**以照片長邊為基準**（x、y 用同一個比例），不是寬、高各自 0–1000
- 直式照片的寬比高短，原本照寬、高分開換算，x 座標被縮小，框就往左偏
- 已修正 `to_pixels()`，並新增 `--redraw` 用已存回答重畫；修正前後對照在 `results/step4_compare_before_after.jpg`（紅＝修正前、綠＝修正後）

修正後人工判斷（Claude 看圖，待 Roger 確認）：

| 判斷 | 張數 | 照片 |
|---|---|---|
| 框得準 | **10/12** | 1617、1618 鉸鏈；1619、1620 pulley；1622 唱針；1623 唱頭殼；1624、1625 配重；1626、1627 升降桿 |
| 部分框到 | 2/12 | 1616（只框到鉸鏈下半的轉軸）；1621（框在唱針上方一點，照片裡唱針很小） |
| 框錯 | 0/12 | — |

### 結論

- **可以在照片上畫框**，不用退回文字指位。前提是使用者先確認零件（實際系統流程本來就是這樣）
- 模型也會回一句文字位置（例如「畫面中央偏右」），可以和框一起顯示
- 小零件（唱針）框得比較小、位置可能偏一點，畫框時可以加一點外擴
- 教訓：模型座標的定義要用實際畫圖檢查，不能只看數字範圍合不合理

---

## 階段一總結（2026-12-07）

| 步驟 | 結論 |
|---|---|
| 0 選模型 | Groq `qwen/qwen3.8-27b`，沿用第七週的 aisuite 和 `Groq` secret |
| 2／2b 看圖 | 採用 prompt v2；驗證組章節命中 11/12（v1 為 9/12）；confidence 沒有參考價值 → 每次都給「不對？自己選」 |
| 3 檢索 | 查詢句用「零件名稱＋中文症狀」，top-3 26/28；不做英文改寫；門檻 0.62 只擋離題 |
| 4 標註 | 修正座標換算後 10/12 框得準、0 框錯；可以畫框 |
| 限制 | Groq 免費方案每日 20 萬 tokens，每張照片約 2,850 tokens |

每一段都走得通，可以進入階段二：串成完整的 Gradio 系統。

---

## 階段二步驟 9：整條流程評估（2026-12-07，Roger 在 ROG 上執行驗證組 12 張）

腳本 `tools/e2e_eval.py`；逐題回答與判讀在 `docs/step9_answers.md`。看圖結果沿用步驟 2b（prompt v2），檢索／補章節／門檻／prompt 和 notebook 第 15.3 節相同，單輪回答。

### 自動統計

| 情境 | 零件正確 | 說明書有寫（10 題）：正確章節在參考資料 | 回答引用正確章節 | 說明書沒寫（2 題）：回答說沒寫 |
|---|---|---|---|---|
| auto（AI 認的零件，不修正） | 11/12 | 10/10 | 9/10 | 2/2 |
| confirmed（使用者確認零件） | 12/12 | 10/10 | **10/10** | 2/2 |

### 人工判讀（Claude 對照原文初判，Roger 2026-12-20 確認同意）

| 情境 | 正確 | 部分正確 | 錯誤 |
|---|---|---|---|
| auto | 8 | 3 | **1**（1621） |
| confirmed | **8** | **4** | **0** |

- **零件確認有用**：1621 看圖認成唱頭殼，auto 情境整題被帶去「換唱頭」，還把綠線說成左聲道接地（原文是右聲道接地）；改成正確零件後變成「部分正確」，不再有錯誤事實
- **最常見的問題是「過度推論」**：唱針（1621、1622）兩題都推論「要換唱針必須照換唱頭程序拆下整個唱頭」，說明書只寫約 500 小時檢查；1623 說 mounting screws「不涉及任何調整」，但原文要先不鎖緊、移動唱頭調 overhang。和步驟 8 在 Colab 看到的唱針問題相同
- **規則有發揮作用**：1624 依規則 9 主動說明「原文誤印為 1.5 mN，已校正為 15 mN」；說明書沒寫的 2 題（pulley）都明說沒寫並建議洽代理商
- **引用小錯**：1620 把 WARNING 標成 doc_010（應為 doc_002），和步驟 7 的 RCA 引用問題同類
- 限制：驗證組只有 12 題、說明書沒寫的只有 2 題；判讀由 Claude 初判，需要 Roger 確認
