# 可信賴雲 AI Agent（MCP 架構）

以 MCP（Model Context Protocol）實作的雲端方案查詢 AI Agent，整合本地 LLM、工具呼叫與使用者偏好記憶。

架構參考 `canon55012/Work-study-student` 的分層方式重新組織，把原本扁平的程式拆成 agent / mcp_server / mcp_client / prompt / config 等模組。

## 環境需求

- Python 3.10+
- pip
- Ubuntu / Linux 環境（建議）
- 連線本地 LLM 前需先連上 VPN

## 安裝

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements_llm.txt
```

## 設定

所有設定集中在專案根目錄的 `.env`，由 `config/settings.py` 統一讀取。本地 LLM 三個參數為必填，其餘選填：

```
ANTHROPIC_API_KEY=...        # Claude 備援金鑰
LOCAL_LLM_BASE_URL=...       # 本地 LLM 端點
LOCAL_LLM_API_KEY=...        # 本地 LLM 金鑰
LOCAL_LLM_MODEL=...          # 本地 LLM 模型名稱
```

`.env` 含金鑰，已列入 `.gitignore`，請勿提交。

## 啟動

需開兩個終端機，先 Server 後 Agent，皆從專案根目錄執行。

1. 啟動 MCP Server：

```bash
uvicorn mcp_server.server:app --host 0.0.0.0 --port 8000 --reload
```

2. 啟動 Agent（擇一）：

```bash
python main.py     # CMD 版
python web.py      # Web 版，瀏覽器開 http://127.0.0.1:5000
```

連線測試（確認本地 LLM 可用）：

```bash
bash test_llm.sh
```

## 專案架構

```
mcp-0510/
│
├── agent/                  # Agent 推理核心
│   ├── llm.py              #   LLM 用戶端（本地 LLM，連不上改用 Claude）
│   └── core.py             #   組裝訊息、解析 LLM 輸出
│
├── mcp_server/             # MCP Server（工具服務端）
│   ├── server.py           #   彙整工具並對外服務
│   └── tools/              #   各項工具
│       ├── pricing.py      #     報價查詢 / 方案推薦 / 方案比較 / 費用估算
│       ├── user_behavior.py#     查詢記錄 / 歷史 / AI 分析
│       └── utils.py        #     時間
│
├── mcp_client/             # MCP Client 呼叫層
│   └── client.py
│
├── prompt/                 # Prompt 模板
│   └── system_prompt.py
│
├── config/                 # 設定
│   └── settings.py         #   從 .env 載入，統一供各模組取用
│
├── rag/                    # 檢索增強模組
│   └── faq.py              #   FAQ 檢索（語意→TF-IDF→關鍵字 三層 fallback）＋ 忠實度檢核
│
├── data/                   # 資料檔
│   ├── pricing.csv
│   ├── user_history.csv
│   ├── faq.csv             #   FAQ 知識庫（search_faq 的資料來源）
│   └── faq_eval.csv        #   FAQ 檢索評估集（量測命中率用）
│
├── main.py                 # CMD 版 Agent 進入點
├── web.py                  # Web 版 Agent 進入點
├── test_llm.sh             # 本地 LLM 連線測試
├── eval_faq.py             # FAQ 檢索評估（python eval_faq.py）
├── requirements_llm.txt    # 依賴套件
├── make_demo_ppt.py        # 產生 demo 簡報（改完重跑即可）
├── demo_live_cmd.py        # 會議現場 Live Demo — CMD 版（純終端機，免瀏覽器）
├── demo_live.py            # 會議現場 Live Demo — Web 版（Playwright 有頭瀏覽器）
├── run_playwright_demo.py  # 自動截圖（無頭，產生 demo_shots/）
├── DEMO_講稿.md            # demo 逐字講稿 / 操作順序 / Q&A
├── DEMO_簡報.pptx          # demo 投影片
├── .env                    # 環境變數（不提交）
├── .gitignore
└── README.md
```

## 可用工具（MCP Tools）

| 類別 | 工具 | 功能 |
| --- | --- | --- |
| 報價 | `query_pricing(keyword)` | 查詢方案報價，可用關鍵字（CPU/GPU/Memory/Basic）篩選 |
| 報價 | `recommend_server(vcpu, memory_gb, need_gpu)` | 依規格需求推薦方案 |
| 報價 | `compare_plans(plan_a, plan_b)` | 比較兩方案的規格、價格與月費差異 |
| 報價 | `estimate_cost(plan, hours_per_day, days)` | 估算特定使用情境下的總花費（純計算，可驗算） |
| 行為 | `log_query(query_type, keyword, selected_plan, note)` | 記錄使用者查詢行為 |
| 行為 | `get_user_history(limit)` | 查看最近的查詢記錄 |
| 行為 | `get_recommendations()` | 依歷史記錄統計推薦 |
| 行為 | `analyze_usage()` | 用 AI 分析使用偏好（LLM 連不上時退回純統計） |
| 知識庫 | `search_faq(question)` | 從本地 FAQ 知識庫檢索回答依據（輕量 RAG，零依賴） |
| 一般 | `get_current_time()` | 取得目前日期時間 |

> 新增工具時請維持「單一職責、描述精準」原則——工具的設計品質才影響準確率，數量本身不會。
> `search_faq` 的知識內容放在 `data/faq.csv`，要擴充直接加列即可，程式不需更動。

### FAQ 檢索（RAG）說明

`search_faq` 採三層檢索，由上而下嘗試，某層不可用才退下一層，與本專案 LLM 的 fallback 同精神：

1. **Tier 0（最佳）**：語意檢索（embedding + 餘弦相似度）
   - 聽得懂同義詞（顯卡≈GPU、划算≈便宜），突破字面比對的天花板
   - 走 OpenAI 相容的 `/embeddings`（設定見下），連不上或未裝 `openai` 自動退下一層
2. **Tier 1（次佳）**：TF-IDF + 餘弦相似度（sklearn，字元 n-gram，免中文斷詞）
3. **Tier 2（後備）**：關鍵字命中 + 字元 bigram 重疊（零依賴，永遠可用）

三層都查不到時回傳「查無相關」，並要求 LLM 老實告知、不可自行編造。

**忠實度檢核（生成端）**：用過 `search_faq` 後，`main.py` / `web.py` 會以
`rag.faq.check_grounding()` 比對回答是否「超出」檢索內容，疑似杜撰會標記提醒——
把「忠實原則」從口頭提醒升級成可程式驗證的檢核。

**語意檢索設定**（`.env`，選填；不設則沿用本地 LLM 端點，連不上自動退回 TF-IDF）：

```
EMBEDDING_ENABLED=1                         # 設 0 可關閉語意檢索
EMBEDDING_BASE_URL=...                       # 預設沿用 LOCAL_LLM_BASE_URL
EMBEDDING_API_KEY=...                        # 預設沿用 LOCAL_LLM_API_KEY
EMBEDDING_MODEL=text-embedding-3-small       # embedding 模型名稱
EMBEDDING_MIN_SIM=0.35                        # 語意相似度門檻（可調）
```

**評估**：改動知識庫或檢索邏輯後請重跑，會印出命中率、實際服務後端與忠實度檢核示範：

```bash
python eval_faq.py
```

> 誠實結論：在目前規模（約 24 筆）的知識庫上，三層命中率相當；保留分層是為了
> 知識庫成長後的升級空間——語意檢索在資料量大、需要同義詞理解時才會明顯勝出。

## 現場 Live Demo（會議用，兩個版本）

兩版都會自動啟動所需後端、依 demo 流程逐句跑，每句之間先停住等你按 Enter
才送出（方便先口頭講解再觸發），結束自動收掉自己啟動的行程。依環境擇一：

### CMD 版（純終端機，免瀏覽器）— 適合有 VPN 的 Ubuntu / SSH

```bash
python demo_live_cmd.py
```

只用到 MCP server 與 Agent，直接在終端機印出推理過程與回答；有 VPN 時走本地 LLM。

### Web 版（Playwright 有頭瀏覽器）— 適合有 GUI 的環境

```bash
pip install playwright && python -m playwright install chromium   # 首次需安裝
python demo_live.py
```

開啟最大化、可見的瀏覽器操作 Web 介面。

> 本地 LLM（需 VPN）連不上時，Agent 會自動退回 Claude（數秒內，見 `LOCAL_LLM_PROBE_TIMEOUT`），demo 照常進行。
> 若想離線預先產生截圖（給投影片用），跑 `python run_playwright_demo.py`，輸出在 `demo_shots/`。

## 整體流程

```
使用者輸入
   ↓
Agent（main.py / web.py）
   ↓
LLM 推理（agent/llm.py + agent/core.py）
   ↓
判斷是否需要工具
   ↓
MCP Client 送出請求（mcp_client）
   ↓
MCP Server 執行工具（mcp_server）
   ↓
回傳結果
   ↓
最終回答
```

