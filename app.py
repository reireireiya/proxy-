from flask import Flask, request, Response
import requests
import re

app = Flask(__name__)

# トップページ（URL入力フォーム）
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

@app.route("/")
def index():
    return INDEX_HTML

@app.route("/proxy")
def proxy():
    target_url = request.args.get("url", "").strip()
    if not target_url.startswith(("http://", "https://")):
        return "http:// または https:// で始まるURLを入力してください。", 400

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        resp = requests.get(target_url, headers=headers, timeout=10)
        content_type = resp.headers.get("Content-Type", "")

        # HTMLの場合は画像やCSSの相対パスが崩れないよう <base> タグを挿入
        if "text/html" in content_type:
            html = resp.text
            base_tag = f'<base href="{target_url}">'
            html = re.sub(r"(<head[^>]*>)", r"\1" + base_tag, html, count=1, flags=re.IGNORECASE)
            return Response(html, status=resp.status_code, content_type=content_type)

        return Response(resp.content, status=resp.status_code, content_type=content_type)

    except requests.RequestException as e:
        return f"読み込みに失敗しました: {e}", 502

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
