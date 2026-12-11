# -*- coding: utf-8 -*-
"""Package the v1.1 release (movie-subtitle support) into Desktop folder + zip."""
import hashlib
import os
import shutil
import zipfile

WORK = r'D:\ds工作区\p2umd\work'
FINAL = os.path.join(WORK, 'cavlc', 'final')
DESK = r'C:\Users\凯梦\Desktop'
REL = os.path.join(DESK, 'P2IS汉化补丁_v1.1')
ZIP = os.path.join(DESK, 'P2IS_CN_v1.1.zip')
PLUGIN = os.path.join(r'D:\ds工作区\p2umd\plugin', 'p2cn_v219.prx')
CPK = os.path.join(DESK, 'P2IS汉化补丁_v1.0', 'P2PT_ALL.CPK')

README = '''P2IS 汉化补丁 v1.1（正版 UMD 直读）
====================================

【新增 v1.1】
- 支持片头/过场动画的中文字幕（共 19 个动画，全部为实机可播放的重封装版本）
- 动画数据从记忆棒读取，原光盘动画不会被修改

【安装】
1. 将本文件夹整体复制到记忆棒根目录，得到 ms0:/P2CN/：
   ms0:/P2CN/P2PT_ALL.CPK      汉化数据（必需）
   ms0:/P2CN/movie/*.pmf       19 个动画（可选，用于动画字幕）
2. 将 p2cn.prx 放入 ms0:/SEPLUGINS/
3. 编辑 ms0:/SEPLUGINS/GAME.TXT，加入一行：
   ms0:/seplugins/p2cn.prx 1
4. 插入正版日版 UMD（ULJM-05759）启动游戏

【说明】
- 本补丁只修改内存中的文本/数据表，不修改光盘内容；
- 若删除 movie 文件夹，游戏仍可正常游玩，只是动画无中文字幕（使用光盘原版动画）；
- 需要 6.60 PRO 系 CFW（实测 PRO-B10 + Infinity）。

【致谢】
原汉化团队（排名不分先后）：
  统筹：猴王、wuwei、华君
  翻译：粽子无神、never again、淡淡的蛋蛋、塔图因的坏蛋、test play、
        水色的美学、猴王、寞魂、冬葉無、不是我呀、旺仔 英、铃幡、
        yatori、特鲁斯小饼干、Silverman、LEAF、tan
  测试：tan、华君、wuwei、隐秘
  程序：wuwei、华君
  美工：华君
动画汉化内容与中文文本来自原汉化团队（经成员 逆华君 授权），
发布页：https://b23.tv/dVk9vyd
本补丁（插件与动画重封装）由 凯梦 制作。
本项目参考过的开源仓库：
- TheSola10/umd-livepatch            https://github.com/Thesola10/umd-livepatch
- TotalKommando/psp-media-toolkit    https://github.com/TotalKommando/psp-media-toolkit
- Jonathan64340/umd_dumper_psp       https://github.com/Jonathan64340/umd_dumper_psp
- stepigor/pmf_converter             https://github.com/stepigor/pmf_converter
- wicanr2/procfw                     https://github.com/wicanr2/procfw
- PSP-Archive/procfw                 https://github.com/PSP-Archive/procfw
- hz86/procfw-chn                    https://github.com/hz86/procfw-chn
- hrydgard/ppsspp                    https://github.com/hrydgard/ppsspp
工具：FFmpeg/libx264、pspsdk、psplink

【校验】
SHA256SUMS.txt 内附各文件校验值。
'''


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    if os.path.exists(REL):
        shutil.rmtree(REL)
    os.makedirs(os.path.join(REL, 'movie'))
    shutil.copyfile(PLUGIN, os.path.join(REL, 'p2cn.prx'))
    shutil.copyfile(CPK, os.path.join(REL, 'P2PT_ALL.CPK'))
    n = 0
    for name in sorted(os.listdir(FINAL)):
        if name.lower().endswith('.pmf'):
            shutil.copyfile(os.path.join(FINAL, name), os.path.join(REL, 'movie', name))
            n += 1
    with open(os.path.join(REL, '使用说明.txt'), 'w', encoding='utf-8-sig') as f:
        f.write(README)
    sums = []
    for root, _, files in os.walk(REL):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            if fn == 'SHA256SUMS.txt':
                continue
            relp = os.path.relpath(p, REL).replace('\\', '/')
            sums.append('%s  %s' % (sha256(p), relp))
    with open(os.path.join(REL, 'SHA256SUMS.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(sums) + '\n')
    print('release folder ready: %s (movies=%d)' % (REL, n))
    total = sum(os.path.getsize(os.path.join(root, fn))
                for root, _, files in os.walk(REL) for fn in files)
    print('total size: %.1f MB' % (total / (1 << 20)))
    if os.path.exists(ZIP):
        os.remove(ZIP)
    with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for root, _, files in os.walk(REL):
            for fn in files:
                p = os.path.join(root, fn)
                z.write(p, os.path.relpath(p, DESK))
    print('zip: %s (%.1f MB)' % (ZIP, os.path.getsize(ZIP) / (1 << 20)))


if __name__ == '__main__':
    main()
