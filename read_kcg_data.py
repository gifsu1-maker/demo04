import csv
import json
import ssl
import urllib.request

url = "https://data.kcg.gov.tw/File/DirectDownload/80bbbbd3-9ee4-4244-98e9-b4c08deda91b"

# 建立一個 SSLContext，忽略憑證驗證（測試用）
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

try:
    with urllib.request.urlopen(url, context=ssl_context) as response:
        raw_data = response.read()
        try:
            text = raw_data.decode("utf-8")
        except UnicodeDecodeError:
            text = raw_data.decode("utf-8", errors="replace")

        content_type = response.headers.get("Content-Type", "unknown")
        print("==== 讀取結果 ====")
        print(f"URL: {url}")
        print(f"Content-Type: {content_type}")
        print(f"資料長度: {len(raw_data)} bytes")
        print("===================\n")

        trimmed = text.strip()
        if not trimmed:
            print("內容為空。")
        else:
            def print_record(record, index=None):
                if index is not None:
                    print(f"==== 第{index}筆資料 ====")
                for key, value in record.items():
                    print(f"{key}：{value}")
                print()

            # 先嘗試 JSON
            if trimmed.startswith("{") or trimmed.startswith("["):
                try:
                    parsed = json.loads(trimmed)
                    if isinstance(parsed, list):
                        for i, item in enumerate(parsed[:20], start=1):
                            if isinstance(item, dict):
                                print_record(item, i)
                            else:
                                print(item)
                                print()
                        if len(parsed) > 20:
                            print("... (略)")
                    elif isinstance(parsed, dict):
                        print_record(parsed)
                    else:
                        print(trimmed)
                except json.JSONDecodeError:
                    print(trimmed)
            else:
                # 嘗試 CSV
                rows = list(csv.reader(trimmed.splitlines()))
                if len(rows) > 1 and len(rows[0]) > 1:
                    headers = rows[0]
                    print(f"總列數: {len(rows) - 1}，欄位數: {len(headers)}")
                    for i, row in enumerate(rows[1:21], start=1):
                        record = {headers[j]: row[j] if j < len(row) else "" for j in range(len(headers))}
                        print_record(record, i)
                    if len(rows) > 21:
                        print("... (略)")
                else:
                    print(trimmed)
except urllib.error.URLError as e:
    print(f"無法讀取 URL: {e}")
except Exception as e:
    print(f"發生錯誤: {e}")
