import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch
from urllib.request import Request
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from secure_http import authenticated_urlopen
from publication_gate import paths, transfer, validate


class SecurityTests(unittest.TestCase):
    def test_authenticated_redirect_never_reaches_second_host(self):
        seen = []
        class Destination(BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append('GET'); self.send_response(200); self.end_headers()
            def do_POST(self):
                seen.append('POST'); self.send_response(200); self.end_headers()
            def log_message(self, *args): pass
        target = HTTPServer(('127.0.0.1', 0), Destination)
        class Redirect(BaseHTTPRequestHandler):
            def do_POST(self):
                self.send_response(int(self.path[1:]))
                self.send_header('Location', f'http://127.0.0.1:{target.server_port}/sink')
                self.end_headers()
            def log_message(self, *args): pass
        origin = HTTPServer(('127.0.0.1', 0), Redirect)
        for server in (target, origin):
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        for status in (301,302,303,307,308):
            request = Request(f'http://127.0.0.1:{origin.server_port}/{status}', data=b'{}', headers={'Authorization':'Bearer fixture', 'x-goog-api-key':'fixture'})
            with self.assertRaises(HTTPError) as caught:
                authenticated_urlopen(request, timeout=3)
            caught.exception.close()
            self.assertEqual(caught.exception.code, status)
        self.assertEqual(seen, [])

    def test_publication_gate_blocks_exact_key_in_db_and_encoded_key(self):
        edition = '2026-12-24'
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'OPENAI_API_KEY':'only-synthetic-fixture'}, clear=True):
            root = Path(tmp) / 'source'; stage = Path(tmp) / 'stage'
            for relative in paths(edition):
                p = root / relative; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b'clean')
            for relative, content in [('data/intelligence.db', b'\x00only-synthetic-fixture\x00'), ('reports/workbench.json', b'b25seS1zeW50aGV0aWMtZml4dHVyZQ=='), ('index.html', b'sk-' + b'x'*40)]:
                p = root / relative; p.write_bytes(content)
                with self.assertRaisesRegex(ValueError, 'Credential scan blocked'):
                    transfer(root, stage, edition)
                self.assertFalse(stage.exists())
                p.write_bytes(b'clean')
            transfer(root, stage, edition)
            validate(stage, edition, exact=True)
            (stage/'unexpected.txt').write_text('no')
            with self.assertRaisesRegex(ValueError, 'Unexpected artifact'):
                transfer(stage, Path(tmp)/'restore', edition, exact=True)

    def test_publication_gate_rejects_symlinks(self):
        edition = '2026-12-24'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in paths(edition):
                p = root / relative; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b'clean')
            (root/'index.html').unlink(); (root/'index.html').symlink_to(root/'reports/index.html')
            with self.assertRaisesRegex(ValueError, 'symlinked'):
                validate(root, edition)
