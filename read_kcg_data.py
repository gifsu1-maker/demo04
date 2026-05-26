import csv
import json
import ssl
import urllib.error
import urllib.request

from flask import Flask, jsonify, render_template

app = Flask(__name__)

URL = "https://data.ntpc.gov.tw/api/datasets/781b822e-214a-4b9a-b4db-32c9f4626d98/csv/file"
FIELD_LABELS = {
    'title': '【標題】',
    'type': '【類型】',
    'author': '【發佈機構】',
    'startdate': '【開始日期】',
    'enddate': '【結束日期】',
    'pubdate': '【發佈時間】',
    'link': '【連結】',
    'description': '【簡介】'
}


def create_ssl_context():
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    return ssl_context


def fetch_remote_data(url):
    ssl_context = create_ssl_context()
    with urllib.request.urlopen(url, context=ssl_context) as response:
        raw_data = response.read()
        try:
            text = raw_data.decode("utf-8")
        except UnicodeDecodeError:
            text = raw_data.decode("utf-8", errors="replace")

        return {
            "text": text.strip(),
            "content_type": response.headers.get("Content-Type", "unknown"),
            "length": len(raw_data),
        }


def parse_data(text):
    if not text:
        return {"records": [], "headers": [], "source": "empty"}

    if text.startswith("{") or text.startswith("["):  # JSON 格式
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return {"records": [{"raw": text}], "headers": ["raw"], "source": "raw"}

        if isinstance(parsed, list):
            records = [item if isinstance(item, dict) else {"value": item} for item in parsed]
        elif isinstance(parsed, dict):
            records = [parsed]
        else:
            records = [{"value": parsed}]
    else:  # CSV 格式
        rows = list(csv.reader(text.splitlines()))
        if len(rows) > 1 and len(rows[0]) > 1:
            headers = rows[0]
            records = [
                {headers[j]: row[j] if j < len(row) else "" for j in range(len(headers))}
                for row in rows[1:]
            ]
        else:
            return {"records": [{"raw": text}], "headers": ["raw"], "source": "raw"}

    headers = sorted({key for record in records for key in record})
    return {"records": records, "headers": headers, "source": "json" if text.startswith("{") or text.startswith("[") else "csv"}


def build_page_data():
    result = fetch_remote_data(URL)
    parsed = parse_data(result["text"])
    return {
        "url": URL,
        "content_type": result["content_type"],
        "length": result["length"],
        "record_count": len(parsed["records"]),
        "records": parsed["records"],
        "source": parsed["source"],
    }


@app.route("/")
def index():
    try:
        page_data = build_page_data()
        return render_template("index.html", url=URL, data=page_data, field_labels=FIELD_LABELS)
    except urllib.error.URLError as error:
        return render_template("index.html", url=URL, data={}, field_labels=FIELD_LABELS, error=f"無法讀取 URL: {error}")
    except Exception as error:
        return render_template("index.html", url=URL, data={}, field_labels=FIELD_LABELS, error=f"發生錯誤: {error}")


@app.route("/api/data")
def api_data():
    try:
        page_data = build_page_data()
        return jsonify(page_data)
    except urllib.error.URLError as error:
        return jsonify({"error": f"無法讀取 URL: {error}"}), 500
    except Exception as error:
        return jsonify({"error": f"發生錯誤: {error}"}), 500


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
