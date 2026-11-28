#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 coindozer 工程目录打成 fnOS 可安装的 .fpk 包。

结构对照真实 fpk：
  fpk (gzip tar) = app.tgz + cmd/* + config/privilege + config/resource
                   + ICON.PNG + ICON_256.PNG + manifest
  app.tgz (gzip tar) = app/ 目录下的全部内容（解包后即 TRIM_APPDEST）
  manifest 的 checksum = app.tgz 的 MD5
"""

import gzip
import hashlib
import io
import os
import sys
import tarfile

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coindozer')
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dist')
HTML_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'CoinDozer-推币机.html')
MTIME = 1795782000  # 固定时间戳，便于复现


def sync_www():
    """把 CoinDozer-build 构建出的单文件网页同步进 app/www/index.html（构建产物不纳入版本库）。"""
    dst = os.path.join(SRC, 'app', 'www', 'index.html')
    os.makedirs(os.path.dirname(dst), exist_ok=True)  # 空目录不入库，CI 里需要自己建
    if not os.path.isfile(HTML_SRC):
        sys.stderr.write('warning: %s 不存在，沿用现有 index.html\n' % HTML_SRC)
        return
    with open(HTML_SRC, 'rb') as fh:
        data = fh.read()
    with open(dst, 'wb') as fh:
        fh.write(data)
    print('sync     index.html (%d bytes)' % len(data))


def add_file(tar, arcname, data, mode):
    info = tarfile.TarInfo(arcname)
    info.size = len(data)
    info.mode = mode
    info.mtime = MTIME
    info.uid = info.gid = 0
    info.uname = info.gname = ''
    tar.addfile(info, io.BytesIO(data))


def add_dir(tar, arcname):
    info = tarfile.TarInfo(arcname)
    info.type = tarfile.DIRTYPE
    info.mode = 0o755
    info.mtime = MTIME
    info.uid = info.gid = 0
    info.uname = info.gname = ''
    tar.addfile(info)


def gz_bytes(raw, name):
    buf = io.BytesIO()
    with gzip.GzipFile(filename=name, mode='wb', fileobj=buf, mtime=MTIME, compresslevel=9) as f:
        f.write(raw)
    return buf.getvalue()


def build_app_tgz():
    app_dir = os.path.join(SRC, 'app')
    payload = io.BytesIO()
    with tarfile.open(fileobj=payload, mode='w', format=tarfile.GNU_FORMAT) as tar:
        for root, dirs, files in os.walk(app_dir):
            dirs.sort()
            rel_root = os.path.relpath(root, app_dir).replace('\\', '/')
            if rel_root != '.':
                add_dir(tar, rel_root)
            for name in sorted(files):
                rel = (rel_root + '/' + name) if rel_root != '.' else name
                with open(os.path.join(root, name), 'rb') as fh:
                    data = fh.read()
                add_file(tar, rel, data, 0o644)
    return gz_bytes(payload.getvalue(), 'app.tgz')


def read_manifest_with_checksum(checksum):
    with open(os.path.join(SRC, 'manifest'), 'r', encoding='utf-8') as fh:
        lines = [ln.rstrip() for ln in fh if ln.strip() and not ln.strip().startswith('checksum')]
    lines.append('checksum = ' + checksum)
    return ('\n'.join(lines) + '\n').encode('utf-8')


def main():
    if not os.path.isdir(SRC):
        sys.stderr.write('missing source dir: %s\n' % SRC)
        return 2

    sync_www()
    app_tgz = build_app_tgz()
    checksum = hashlib.md5(app_tgz).hexdigest()
    manifest = read_manifest_with_checksum(checksum)

    outer = io.BytesIO()
    with tarfile.open(fileobj=outer, mode='w', format=tarfile.GNU_FORMAT) as tar:
        add_file(tar, 'app.tgz', app_tgz, 0o644)
        add_dir(tar, 'cmd')
        for name in sorted(os.listdir(os.path.join(SRC, 'cmd'))):
            path = os.path.join(SRC, 'cmd', name)
            if os.path.isfile(path):
                with open(path, 'rb') as fh:
                    add_file(tar, 'cmd/' + name, fh.read(), 0o755)
        add_dir(tar, 'config')
        for name in ('privilege', 'resource'):
            with open(os.path.join(SRC, 'config', name), 'rb') as fh:
                add_file(tar, 'config/' + name, fh.read(), 0o644)
        # wizard/ 是安装向导：真实第三方 fpk（如 fn-knock）都会带，
        # fnpack 的打包检查也要求这个目录存在，缺了可能被应用中心判为格式不全。
        add_dir(tar, 'wizard')
        wizard_dir = os.path.join(SRC, 'wizard')
        if os.path.isdir(wizard_dir):
            for name in sorted(os.listdir(wizard_dir)):
                path = os.path.join(wizard_dir, name)
                if os.path.isfile(path):
                    with open(path, 'rb') as fh:
                        add_file(tar, 'wizard/' + name, fh.read(), 0o644)
        for name in ('ICON.PNG', 'ICON_256.PNG'):
            with open(os.path.join(SRC, name), 'rb') as fh:
                add_file(tar, name, fh.read(), 0o644)
        add_file(tar, 'manifest', manifest, 0o644)

    os.makedirs(OUT_DIR, exist_ok=True)
    version = '1.0.0'
    for line in manifest.decode('utf-8').splitlines():
        if line.strip().startswith('version') and '=' in line:
            version = line.split('=', 1)[1].strip()
            break
    out_path = os.path.join(OUT_DIR, 'coindozer-%s.fpk' % version)
    with open(out_path, 'wb') as fh:
        fh.write(gz_bytes(outer.getvalue(), 'coindozer.fpk'))

    print('app.tgz  md5 = %s (%d bytes)' % (checksum, len(app_tgz)))
    print('built    %s (%d bytes)' % (out_path, os.path.getsize(out_path)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
