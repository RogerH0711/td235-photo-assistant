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
