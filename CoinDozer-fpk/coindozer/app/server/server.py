#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CoinDozer 静态页面服务（仅用 Python 标准库，无第三方依赖）。"""

import os
import sys
import posixpath
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', 'www'))


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        self.send_header('X-Content-Type-Options', 'nosniff')
        super().end_headers()

    def log_message(self, fmt, *args):
        pass

    def translate_path(self, path):
        # 只服务 www 目录，忽略查询串
        path = path.split('?', 1)[0].split('#', 1)[0]
        path = posixpath.normpath(path)
        parts = [p for p in path.split('/') if p and p not in ('.', '..')]
        if not parts:
            parts = ['index.html']
        return os.path.join(ROOT, *parts)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 3877
    if not os.path.isfile(os.path.join(ROOT, 'index.html')):
        print('index.html not found in %s' % ROOT, file=sys.stderr)
        return 2
    ThreadingHTTPServer.allow_reuse_address = True
    httpd = ThreadingHTTPServer(('0.0.0.0', port), Handler)
    httpd.daemon_threads = True
    print('CoinDozer serving %s on 0.0.0.0:%d' % (ROOT, port), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
