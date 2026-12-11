# -*- coding: utf-8 -*-
"""Create GitHub release v1.1 and upload the zip asset."""
import json
import os
import subprocess
import sys

REPO = 'kaimeng114514/p2is-psp-chinese-umd-patch'
TAG = 'v1.1'
NAME = 'v1.1 — 动画中文字幕（剧情 + 鉴赏室）'
ZIP = r'C:\Users\凯梦\Desktop\P2IS_CN_v1.1.zip'

BODY = '''## v1.1 新增：全部 19 个动画中文字幕

- 剧情 / 片头动画：中文字幕 + 原版音轨
- 鉴赏室动画：中文正常播放
- 正版 UMD 直读，实测 6.60 PRO-B10 + Infinity

### 安装（四步）
1. `p2cn.prx` → `ms0:/seplugins/p2cn.prx`
2. `P2PT_ALL.CPK` → `ms0:/P2CN/P2PT_ALL.CPK`
3. `movie/` → `ms0:/P2CN/movie/`（19 个动画，可省略但会失去中文字幕）
4. `GAME.TXT` 添加 `ms0:/seplugins/p2cn.prx 1`

### 说明
- 动画为本项目重封装（H.264 Main/CABAC/AUD + 规范 PSMF 封装），仅替换播放数据，
  光盘内容不被修改；
- 若删除 movie 目录，游戏正常游玩但动画为原版日文。

### 致谢
动画汉化内容来自原汉化组（经成员 逆华君 授权）：https://b23.tv/dVk9vyd
'''


def token():
    p = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True, cwd=r'D:\ds工作区\p2is-umd')
    for line in p.stdout.splitlines():
        if line.startswith('password='):
            return line.split('=', 1)[1]
    return None


def main():
    tok = token()
    if not tok:
        sys.exit('no token')
    body = {
        'tag_name': TAG,
        'name': NAME,
        'body': BODY,
        'draft': False,
        'prerelease': False,
    }
    r = subprocess.run(['curl.exe', '-sS', '-X', 'POST',
                        'https://api.github.com/repos/%s/releases' % REPO,
                        '-H', 'Authorization: token %s' % tok,
                        '-H', 'Accept: application/vnd.github+json',
                        '-H', 'User-Agent: dsh',
                        '-d', json.dumps(body, ensure_ascii=False)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(r.stdout[:500])
    print(r.stderr[:300])
    try:
        rel = json.loads(r.stdout)
    except Exception:
        sys.exit('bad json')
    if 'upload_url' not in rel:
        sys.exit('release create failed: %s' % rel.get('message'))
    rid = rel['id']
    print('release id', rid)
    name = os.path.basename(ZIP)
    up = rel['upload_url'].split('{')[0] + '?name=' + name
    r2 = subprocess.run(['curl.exe', '-sS', '--max-time', '1800', '-X', 'POST', up,
                         '-H', 'Authorization: token %s' % tok,
                         '-H', 'Content-Type: application/zip',
                         '-H', 'User-Agent: dsh',
                         '--data-binary', '@' + ZIP],
                        capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('upload rc', r2.returncode)
    print(r2.stdout[:600])
    print(r2.stderr[:300])


if __name__ == '__main__':
    main()
