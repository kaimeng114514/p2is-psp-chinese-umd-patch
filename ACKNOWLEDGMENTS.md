# 致谢（Acknowledgments）

## 原汉化团队

本汉化补丁的中文文本、汉化数据包（`P2PT_ALL.CPK`）与动画汉化内容，
均来自**原汉化团队**的发布版本。感谢以下成员（排名不分先后）：

- **统筹**：猴王、wuwei、华君
- **翻译**：粽子无神、never again、淡淡的蛋蛋、塔图因的坏蛋、test play、
  水色的美学、猴王、寞魂、冬葉無、不是我呀、旺仔 英、铃幡、yatori、
  特鲁斯小饼干、Silverman、LEAF、tan
- **测试**：tan、华君、wuwei、隐秘
- **程序**：wuwei、华君
- **美工**：华君

本项目只解决"**正版日版 UMD 直读**"场景下的加载路径、显示适配与动画重封装问题，
不重新翻译、不修改原汉化文本；**已获得汉化组成员 逆华君 的授权。**

### 汉化原作发布页面

《女神异闻录2：罪》PSP 简体中文汉化完善版
<https://b23.tv/dVk9vyd>

（哔哩哔哩发布页，建议先阅读原汉化组的说明与注意事项。）

## 参考过的开源项目与仓库

本项目在逆向、实验与工程实现过程中参考了以下开源项目（排名不分先后）：

| 项目 | 链接 | 参考内容 |
|---|---|---|
| **TheSola10 / umd-livepatch** | <https://github.com/Thesola10/umd-livepatch>（镜像 <https://git.tilde.town/thesola10/umd-livepatch>） | 通过 `sctrlHENFindDriver` 挂钩 UMD 驱动 `IoDevctl` 实现光盘读取替换的思路与 `PspIoDrv` 用法；`lp_UmdLba` 结构与读命令常量 |
| **TotalKommando / psp-media-toolkit** | <https://github.com/TotalKommando/psp-media-toolkit> | **PSMF/PMF 容器规范**（pack 恒 2048 字节、视频 PES 负载 = 2025 − opts、`0xBF` 逐帧 AU 索引表、PTS/DTS 规则、系统头等）及其逆向文档 `FINDINGS.md`，是最终动画重封装的直接依据 |
| **Jonathan64340 / umd_dumper_psp** | <https://github.com/Jonathan64340/umd_dumper_psp> | UMD → ISO 导出工具（Lua Player `UMD.ripISO`），用于导出正版光盘 ISO、提取 JP 原版动画作为封装参照 |
| **stepigor / pmf_converter** | <https://github.com/stepigor/pmf_converter> | PSMF/PMF 封装实现的参考（调研阶段） |
| **wicanr2 / procfw** | <https://github.com/wicanr2/procfw> | PRO CFW 源码；`SystemCtrlForKernel` 导出列表（`sctrlHENFindDriver` 等）与 NID 核对 |
| **PSP-Archive / procfw** | <https://github.com/PSP-Archive/procfw> | PRO CFW 源码镜像（核对导出 API 与结构定义） |
| **hz86 / procfw-chn** | <https://github.com/hz86/procfw-chn> | PRO-C 中文版（调研 CFW 升级可行性时的参考） |
| **hrydgard / PPSSPP** | <https://github.com/hrydgard/ppsspp> | `Core/HLE/sceMpeg.cpp`、`Core/HW/MpegDemux.cpp`：PSMF 头解析与 MPEG-PS 拆包逻辑，用于理解实机行为与本地验证 |

## 工具与库

- **FFmpeg / libx264**（<https://ffmpeg.org>）—— 视频解码与重编码（H.264 Main/CABAC/AUD，PSP 兼容参数）；
- **pspsdk / psp-gcc** —— 插件（PRX）构建工具链；
- **psplink** —— PSP 调试与运行时内存检查。

## 说明

- 使用本插件前，请先了解并遵守原汉化组发布页中的使用约定；
- 汉化文本与数据版权归原汉化团队所有；参考项目的代码与文档版权归各自作者所有；
- 本项目仅分发"加载适配插件与动画重封装数据"，不主张对汉化文本的任何权利。

再次感谢汉化团队与上述开源项目作者的辛勤工作。
