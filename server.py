import csv, os
from datetime import datetime
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("理財小幫手")
CSV_FILE = "expenses.csv"

def _init_csv():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["日期", "品項", "金額"])

@mcp.tool()
def add_expense(item: str, amount: float) -> str:
    """輸入品項名稱跟金額，新增一筆消費"""
    _init_csv()
    date = datetime.now().strftime("%Y-%m-%d")
    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([date, item, amount])
    result = f"已記錄：{item} ${amount}"
    return result
@mcp.tool()
def get_summary(month: str = "") -> str:
    """查詢消費摘要，month 格式 2026-03，不填則查全部"""
    _init_csv()
    rows = []
    with open(CSV_FILE, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if month and not row["日期"].startswith(month):
                continue
            rows.append(row)
    if not rows:
        return "查無資料"
    totals = {}
    for r in rows:
        item = r["品項"]
        totals[item] = totals.get(item, 0) + float(r["金額"])
    total = sum(totals.values())
    lines = [f"{item}: ${amt:.0f}" for item, amt in sorted(totals.items(), key=lambda x: -x[1])]
    lines.append(f"總計: ${total:.0f}  共 {len(rows)} 筆")
    return "\n".join(lines)
@mcp.tool()
def list_expenses(limit: int = 10) -> str:
    """列出最近幾筆消費"""
    _init_csv()
    with open(CSV_FILE, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return "尚無紀錄"
    recent = rows[-limit:]
    lines = [f"{r['日期']} | {r['品項']} | ${r['金額']}" for r in recent]
    return "\n".join(lines)
    
if __name__ == "__main__":
    mcp.run(transport="streamable-http")