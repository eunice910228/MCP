# -*- coding: utf-8 -*-
"""用 Playwright 驅動 Web 版 Agent，依 demo 流程逐句操作並截圖。

前置：MCP server 與 web.py 皆已啟動（見 README）。
跑法：python run_playwright_demo.py
截圖輸出到 demo_shots/，檔名對應 make_demo_ppt.py 的 Demo 畫面頁。

本流程聚焦本次更新：VM 生命週期（建立 / 列出 / 關機 / 刪除確認）＋ RAG 同義詞檢索。
建議先清掉 data/vm_instances.csv，讓 VM 編號從 vm-0001 開始。
"""
import os
import sys
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:5000"
OUT = os.path.join(os.path.dirname(__file__), "demo_shots")
os.makedirs(OUT, exist_ok=True)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(URL, wait_until="networkidle")
        page.wait_for_timeout(800)

        def send(q):
            """送一句、等到新的 agent 回答出現。"""
            before = page.locator(".msg.agent").count()
            page.fill("#inp", q)
            page.click("#send-btn")
            try:
                page.wait_for_function(
                    "n => document.querySelectorAll('.msg.agent').length > n",
                    arg=before, timeout=180000)
            except Exception:
                print(f"[warn] 等待回答逾時：{q}")
            page.wait_for_timeout(1200)

        def shot(name):
            page.screenshot(path=os.path.join(OUT, f"{name}.png"), full_page=True)
            agents = page.locator(".msg.agent")
            ans = ""
            if agents.count():
                ans = agents.last.inner_text()[:70].replace("\n", " ")
            print(f"[shot] {name}.png  | 回答開頭：{ans}")

        def clear():
            page.click("#clear-btn")
            page.wait_for_timeout(600)

        def is_error():
            agents = page.locator(".msg.agent")
            if not agents.count():
                return False
            t = agents.last.inner_text().lower()
            return ("推理失敗" in t) or ("529" in t) or ("overload" in t)

        def scenario(name, queries, attempts=6):
            """清空 → 依序送出該情境的句子；遇 API 過載(529)整段重試。"""
            for k in range(attempts):
                clear()
                ok = True
                for q in queries:
                    send(q)
                    if is_error():
                        ok = False
                        break
                if ok:
                    shot(name)
                    return
                print(f"[retry] {name} 第{k+1}次遇 API 過載，等待後重試")
                page.wait_for_timeout(25000)
            shot(name)  # 仍失敗就截現況

        # 00 介面（現為 17 個工具，含 7 個 VM 工具）
        shot("00_interface")
        # ① 建立並開機 VM（執行動作）
        scenario("11_vm_create", ["幫我開一台 H100.small 的機器"])
        # ② 列出與關機（狀態機）
        scenario("12_vm_list_stop", ["列出我的機器", "把 vm-0001 關機"])
        # ③ 刪除前先確認（安全閘）
        scenario("13_vm_delete", ["刪掉 vm-0001", "確認"])
        # ④ 同義詞檢索 + 忠實度（RAG 升級）
        scenario("14_vm_faq", ["disk+ 是什麼？有沒有划算的方案？"])

        browser.close()
    print("完成，截圖在", OUT)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
