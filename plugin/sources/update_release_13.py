# -*- coding: utf-8 -*-
"""Update release v1.1: notes with known issue + replace asset with repackaged zip."""
import json
import os
import subprocess
import sys

REPO = 'kaimeng114514/p2is-psp-chinese-umd-patch'
REL_ID = 477701293
OLD_ASSET = 864224587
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

### 已知问题（鉴赏室 96 秒开场重制版）
- 鉴赏室**第一次**播放第一个动画（96 秒开场重制版）会被跳过；
- **临时解决方法**：进入鉴赏室后先播放任意其它动画，再播放第一个动画即可正常观看；
  该动画播放结束后需再次"预热"才能重复观看；
- 剧情/片头动画不受影响（正常中文）。

### 说明
- 动画为本项目重封装（H.264 Main/CABAC/AUD + 规范 PSMF 封装），仅替换播放数据，
  光盘内容不被修改；
- 若删除 movie 目录，游戏正常游玩但动画为原版日文。

### 致谢

**原汉化团队**（排名不分先后）：
- 统筹：猴王、wuwei、华君
- 翻译：粽子无神、never again、淡淡的蛋蛋、塔图因的坏蛋、test play、水色的美学、猴王、寞魂、冬葉無、不是我呀、旺仔 英、铃幡、yatori、特鲁斯小饼干、Silverman、LEAF、tan
- 测试：tan、华君、wuwei、隐秘
- 程序：wuwei、华君
- 美工：华君

中文文本与动画汉化内容均来自原汉化团队（经成员 逆华君 授权）：
<https://b23.tv/dVk9vyd>

**参考的开源仓库**：
- [TheSola10/umd-livepatch](https://github.com/Thesola10/umd-livepatch) — UMD 驱动挂钩思路
- [TotalKommando/psp-media-toolkit](https://github.com/TotalKommando/psp-media-toolkit) — PSMF/PMF 封装规范（动画重封装依据）
- [Jonathan64340/umd_dumper_psp](https://github.com/Jonathan64340/umd_dumper_psp) — UMD→ISO 导出
- [stepigor/pmf_converter](https://github.com/stepigor/pmf_converter) — PMF 封装参考
- [wicanr2/procfw](https://github.com/wicanr2/procfw) / [PSP-Archive/procfw](https://github.com/PSP-Archive/procfw) — PRO CFW 源码与导出 API
- [hz86/procfw-chn](https://github.com/hz86/procfw-chn) — PRO-C 中文版（调研参考）
- [hrydgard/ppsspp](https://github.com/hrydgard/ppsspp) — PSMF 头解析与 MPEG-PS 拆包逻辑

工具：FFmpeg/libx264、pspsdk、psplink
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
    hdr = ['-H', 'Authorization: token %s' % tok, '-H', 'Accept: application/vnd.github+json',
           '-H', 'User-Agent: dsh']
    r = subprocess.run(['curl.exe', '-sS', '-X', 'PATCH',
                        'https://api.github.com/repos/%s/releases/%d' % (REPO, REL_ID)] + hdr +
                       ['-d', json.dumps({'body': BODY}, ensure_ascii=False)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('patch rc', r.returncode, r.stdout[:80])
    r = subprocess.run(['curl.exe', '-sS', '-X', 'DELETE',
                        'https://api.github.com/repos/%s/releases/assets/%d' % (REPO, OLD_ASSET)] + hdr,
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('delete rc', r.returncode)
    up = 'https://uploads.github.com/repos/%s/releases/%d/assets?name=%s' % (
        REPO, REL_ID, os.path.basename(ZIP))
    r = subprocess.run(['curl.exe', '-sS', '--max-time', '1800', '-X', 'POST', up] + hdr +
                       ['-H', 'Content-Type: application/zip', '--data-binary', '@' + ZIP],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('upload rc', r.returncode)
    print(r.stdout[:300])


if __name__ == '__main__':
    main()
