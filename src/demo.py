"""손그림 사진을 올리면 HTML과 화면을 보여 주는 데모.
예) python src/demo.py --adapter adapters/main  →  http://localhost:8765"""
import argparse
import io
import json
import re
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from mlx_vlm import generate, load
from mlx_vlm.prompt_utils import apply_chat_template
from mlx_vlm.utils import load_config
from PIL import UnidentifiedImageError

from photo import load_photo
from prompts import SHORT

a = argparse.ArgumentParser()
a.add_argument('--model', default='models/qwen3-vl-2b-4bit')
a.add_argument('--adapter', default='adapters/main')
a.add_argument('--port', type=int, default=8765)
a = a.parse_args()

SRC = Path(__file__).parent
model, processor = load(a.model, adapter_path=a.adapter)
prompt = apply_chat_template(processor, load_config(a.model), SHORT, num_images=1)


class Handler(BaseHTTPRequestHandler):
    def send(self, body, kind):
        self.send_response(200)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/kit.css':
            self.send((SRC / 'kit.css').read_bytes(), 'text/css')
        else:
            self.send((SRC / 'demo.html').read_bytes(), 'text/html')

    def do_POST(self):
        raw = self.rfile.read(int(self.headers['Content-Length']))
        t = time.time()
        try:
            g = generate(model, processor, prompt, image=[load_photo(io.BytesIO(raw))], max_tokens=1200, temperature=0.0, verbose=False)
            html = re.sub(r'^```(?:html)?\s*|\s*```\s*$', '', g.text.strip())
            out = {'html': html, 'sec': round(time.time() - t, 1), 'tokens': g.generation_tokens}
        except UnidentifiedImageError:
            out = {'error': '사진 파일이 아니거나 읽을 수 없음'}
        except Exception as e:
            out = {'error': f'{type(e).__name__}: {e}'}
        self.send(json.dumps(out, ensure_ascii=False).encode(), 'application/json')

    def log_message(self, *_):
        pass


print(f'http://localhost:{a.port}', flush=True)
HTTPServer(('127.0.0.1', a.port), Handler).serve_forever()
