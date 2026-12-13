# -*- coding: utf-8 -*-
"""Package the v1.2 release (movie subtitles + gallery fix) into Desktop folder + zip."""
import os
import shutil
import zipfile
import hashlib

WORK = r'D:\ds工作区\p2umd\work'
DESK = r'C:\Users\凯梦\Desktop'
REL = os.path.join(DESK, 'P2IS汉化补丁_v1.2')
ZIP = os.path.join(DESK, 'P2IS_CN_v1.2.zip')
PLUGIN = os.path.join(r'D:\ds工作区\p2umd\plugin', 'p2cn_v317.prx')
FINAL = os.path.join(WORK, 'cavlc', 'final')
CPK = os.path.join(DESK, 'P2IS汉化补丁_v1.1', 'P2PT_ALL.CPK')

README = """P2IS 汉化补丁 v1.2（PSP 实机 · 正版 UMD）
=================================================

v1.2 修复内容
--------------
1. 鉴赏室第一个动画（96 秒开场重制版）冷启动直接播放：
   此前会跳过；现在可完整播放到最后一秒。
2. 同一动画连续重播：此前第二遍会变日文/跳过；现在每次都是完整中文。
3. 根因：该动画存在单帧过大的视频帧（超过 PSP 媒体引擎单帧上限），
   已用恒定码率重新编码；插件同时修复了重播时文件句柄失效的问题。

安装方法
--------
1. 将本文件夹整体复制到记忆棒根目录，得到 ms0:/P2CN/：
   ms0:/P2CN/P2PT_ALL.CPK      汉化数据（必需）
   ms0:/P2CN/movie/*.pmf       19 个动画（可选，用于动画字幕）
2. 将 p2cn.prx 放入 ms0:/SEPLUGINS/
3. 在 ms0:/SEPLUGINS/GAME.TXT 中加入一行：
   ms0:/seplugins/p2cn.prx 1
4. 启动游戏即可。

兼容性
------
- PSP 6.60 PRO-B10 / Infinity（正版 UMD 直读）
- 其它 CFW 未测试

使用许可
--------
本项目禁止商业使用（详见仓库 LICENSE）：可免费使用、复制、修改与非商业分发；
严禁出售、付费分发、捆绑销售或任何以盈利为目的的使用；
修改版须保留原作者署名与本协议，并保留原汉化团队致谢名单。

版本记录
--------
v1.1  汉化菜单 + 动画字幕；鉴赏室 96 秒 OP 冷启动跳过（已知问题）
v1.2  修复鉴赏室 OP 冷启动跳过与重播问题；其余 18 个动画检查无影响

排查与制作记录：https://github.com/kaimeng114514/p2is-psp-chinese-umd-patch
"""


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    if os.path.exists(REL):
        shutil.rmtree(REL)
    os.makedirs(os.path.join(REL, 'movie'), exist_ok=True)
    shutil.copyfile(PLUGIN, os.path.join(REL, 'p2cn.prx'))
    shutil.copyfile(CPK, os.path.join(REL, 'P2PT_ALL.CPK'))
    n = 0
    for name in sorted(os.listdir(FINAL)):
        if not name.lower().endswith('.pmf'):
            continue
        shutil.copyfile(os.path.join(FINAL, name), os.path.join(REL, 'movie', name))
        n += 1
    with open(os.path.join(REL, 'README.txt'), 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(README)
    with open(os.path.join(REL, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\r\n') as f:
        for root, _, files in os.walk(REL):
            for fn in sorted(files):
                if fn == 'SHA256SUMS.txt':
                    continue
                fp = os.path.join(root, fn)
                relp = os.path.relpath(fp, REL).replace('\\', '/')
                f.write('%s  %s\n' % (sha256(fp), relp))
    size_mb = sum(os.path.getsize(os.path.join(r, f))
                  for r, _, fs in os.walk(REL) for f in fs) / (1 << 20)
    print('release dir: %s (%.1f MB, %d movies)' % (REL, size_mb, n))
    if os.path.exists(ZIP):
        os.remove(ZIP)
    with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for root, _, files in os.walk(REL):
            for fn in sorted(files):
                fp = os.path.join(root, fn)
                relp = os.path.relpath(fp, REL)
                z.write(fp, os.path.join('P2IS汉化补丁_v1.2', relp))
    print('zip: %s (%.1f MB)' % (ZIP, os.path.getsize(ZIP) / (1 << 20)))


if __name__ == '__main__':
    main()
