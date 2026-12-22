import base64
import json


def build_seekable_video_html(video_bytes, mime="video/webm"):
    # 内嵌 Blob 避免静态服务不支持 Range 请求时无法拖动进度条。
    if not isinstance(video_bytes, (bytes, bytearray, memoryview)):
        raise TypeError("video_bytes must be bytes-like")
    data = bytes(video_bytes)
    if not data:
        raise ValueError("video_bytes must not be empty")
    if not isinstance(mime, str) or not mime.startswith("video/"):
        raise ValueError("mime must be a video/* type")
    encoded = base64.b64encode(data).decode("ascii")
    mime_literal = json.dumps(mime, ensure_ascii=True).replace("<", "\\u003c")
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
html, body {{ margin: 0; height: 100%; background: #111; color: #eee; font-family: system-ui, sans-serif; }}
body {{ display: flex; align-items: center; justify-content: center; }}
#status {{ padding: 16px; text-align: center; }}
#video {{ width: 100%; height: 100%; max-height: 100vh; background: #000; }}
#video.hidden, #status.hidden {{ display: none; }}
</style>
</head>
<body>
<div id="status">正在加载视频...</div>
<video id="video" class="hidden" controls preload="auto" playsinline></video>
<script>
(() => {{
  const mime = {mime_literal};
  const encoded = "{encoded}";
  const statusEl = document.getElementById('status');
  const video = document.getElementById('video');
  let objectUrl = null;

  function fail(message) {{
    statusEl.textContent = message;
    statusEl.classList.remove('hidden');
    video.classList.add('hidden');
  }}

  try {{
    let binary = atob(encoded);
    const bytes = new Uint8Array(binary.length);
    for (let index = 0; index < binary.length; index++) bytes[index] = binary.charCodeAt(index);
    binary = null;
    if (!bytes.length) throw new Error('视频内容为空');
    objectUrl = URL.createObjectURL(new Blob([bytes], {{ type: mime }}));
    video.addEventListener('loadedmetadata', () => {{
      statusEl.classList.add('hidden');
      video.classList.remove('hidden');
    }}, {{ once: true }});
    video.addEventListener('error', () => fail('视频加载失败。'), {{ once: true }});
    video.src = objectUrl;
    video.load();
  }} catch (error) {{
    fail('视频加载失败：' + (error && error.message ? error.message : '未知错误'));
  }}

  window.addEventListener('beforeunload', () => {{
    if (objectUrl) URL.revokeObjectURL(objectUrl);
  }});
}})();
</script>
</body>
</html>
"""
