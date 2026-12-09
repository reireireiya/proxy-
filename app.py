from urllib.parse import quote, urljoin
from bs4 import BeautifulSoup
from flask import Flask, Response, request
import requests

app = Flask(__name__)

INDEX_HTML = """
<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>簡易Webプロキシ</title>
  <style>
    body { font-family: sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; background: #f5f5f5; }
    .box { background: white; padding: 24px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); width: 90%; max-width: 500px; }
    h2 { margin-top: 0; }
    form { display: flex; gap: 8px; }
    input[type="url"] { flex: 1; padding: 8px; font-size: 16px; }
    button { padding: 8px 16px; font-size: 16px; cursor: pointer; }
  </style>
</head>
<body>
  <div class="box">
    <h2>簡易Webプロキシ</h2>
    <form action="/proxy" method="get">
      <input type="url" name="url" placeholder="https://example.com" required>
      <button type="submit">開く</button>
    </form>
  </div>
</body>
</html>
"""

EXCLUDED_HEADERS = {
    "content-encoding",
    "content-length",
    "transfer-encoding",
    "connection",
    "content-security-policy",
    "x-frame-options",
}


def to_proxy_url(base_url, raw_url):
    if not raw_url:
        return raw_url
    raw_url = raw_url.strip()
    if raw_url.startswith(("#", "javascript:", "data:", "mailto:", "tel:")):
        return raw_url
    absolute_url = urljoin(base_url, raw_url)
    return "/proxy?url=" + quote(absolute_url, safe="")


def rewrite_html(html_text, base_url):
    soup = BeautifulSoup(html_text, "html.parser")
    attr_map = {
        "a": "href",
        "link": "href",
        "script": "src",
        "img": "src",
        "iframe": "src",
        "source": "src",
        "form": "action",
    }
    for tag_name, attr in attr_map.items():
        for tag in soup.find_all(tag_name):
            if tag.has_attr(attr):
                tag[attr] = to_proxy_url(base_url, tag[attr])
    return str(soup)


@app.route("/")
def index():
    return INDEX_HTML


@app.route("/proxy", methods=["GET", "POST"])
def proxy():
    target_url = request.args.get("url", "").strip()
    if not target_url.startswith(("http://", "https://")):
        return "http:// または https:// で始まるURLを入力してください。", 400

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    try:
        if request.method == "POST":
            resp = requests.post(
                target_url,
                data=request.form,
                headers=headers,
                timeout=15,
                allow_redirects=True,
            )
        else:
            resp = requests.get(
                target_url,
                headers=headers,
                timeout=15,
                allow_redirects=True,
            )
    except requests.RequestException as e:
        return f"読み込みに失敗しました: {e}", 502

    response_headers = [
        (k, v)
        for k, v in resp.headers.items()
        if k.lower() not in EXCLUDED_HEADERS
    ]
    response_headers.append(("Access-Control-Allow-Origin", "*"))

    content_type = resp.headers.get("Content-Type", "")
    if "text/html" in content_type:
        rewritten = rewrite_html(resp.text, resp.url)
        return Response(rewritten, status=resp.status_code, headers=response_headers)

    return Response(resp.content, status=resp.status_code, headers=response_headers)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
