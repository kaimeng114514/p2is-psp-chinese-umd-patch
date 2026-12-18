# 女神异闻录2 罪 PSP 正版 UMD 汉化补丁 | Persona 2: Innocent Sin (PSP) Chinese Patch for Retail UMD

> **《女神异闻录2：罪》（ペルソナ2 罪 / PERSONA 2 INNOCENT SIN）PSP 简体中文汉化补丁**
> 让**正版日版 UMD 光盘**（ULJM-05759）直接显示中文：标题、剧情对话、设置菜单、
> 鉴赏室、读档/存档对话框、取名确认框、地图帮助图例全部中文。
>
> **⚠️ 实验性项目**：本汉化补丁只在 **PSP-3000 + 破解系统 6.60 PRO-B10** 环境下
> 完整通关运行测试过。考虑到 PSP 型号和破解系统版本众多，不保证每一位玩家的机器
> 100% 可用，因此本项目仍标注为**实验性**。

[![Release](https://img.shields.io/github/v/release/kaimeng114514/psp-persona-2-innocent-sin-jp-retail-umd-chinese-patch-plugin)](https://github.com/kaimeng114514/psp-persona-2-innocent-sin-jp-retail-umd-chinese-patch-plugin/releases)
[![License](https://img.shields.io/badge/license-NonCommercial-red)](LICENSE)
[![Pages](https://img.shields.io/badge/%E4%B8%BB%E9%A1%B5-Pages-orange)](https://kaimeng114514.github.io/psp-persona-2-innocent-sin-jp-retail-umd-chinese-patch-plugin/)

> 项目主页（含截图与安装步骤）：<https://kaimeng114514.github.io/psp-persona-2-innocent-sin-jp-retail-umd-chinese-patch-plugin/>

## ⚠️ 免责声明

- 本项目是**非盈利的同人爱好者项目**，仅供学习、研究与交流使用；与 ATLUS、SEGA、CRI 等公司及其关联方没有任何关系。
- 《女神异闻录2 罪》的游戏本体、角色、文本、商标等一切权利归其各自权利人所有。
  本项目**不提供游戏本体**，也不提供、不引导获取任何盗版资源；使用时请自备正版游戏光盘。
- 汉化文本与汉化数据来自原汉化团队的发布成果（本项目已获授权），版权归原汉化团队所有；
  本项目仅提供“正版日版 UMD 直读”的加载适配与相关修复。
- 本项目**禁止任何形式的商业使用**（详见 LICENSE）：请勿出售、付费分发或捆绑销售。
- 使用本补丁及自制系统/插件对游戏进行修改存在风险（包括但不限于设备、存档或数据损失），
  请自行备份并自行承担风险。
- 如权利人认为本项目内容侵犯了您的权益，请联系我们，我们会及时处理（删除或修改）。
- 使用本补丁即视为已阅读并同意以上声明。

---

## ✨ 汉化范围

| 内容 | 截图 |
|---|---|
| 标题画面 | <img src="docs/screenshots/title.png" width="260"> |
| 剧情 / 对话 | <img src="docs/screenshots/story-dialogue.png" width="260"> |
| 设置菜单（Config） | <img src="docs/screenshots/config.png" width="260"> |
| 读档 / 存档对话框 | <img src="docs/screenshots/save-load.png" width="260"> |
| 取名确认框 | <img src="docs/screenshots/name-entry.png" width="260"> |
| 地图帮助图例 | <img src="docs/screenshots/map-legend.png" width="260"> |
| **剧情/片头动画字幕** | <img src="docs/screenshots/opening-movie.png" width="260"> |

## 🔧 安装（四步）

1. `p2cn.prx` → `ms0:/seplugins/p2cn.prx`
2. `P2PT_ALL.CPK` → `ms0:/P2CN/P2PT_ALL.CPK`（文件名不可改、页序不可重排）
3. `movie/` 整个目录 → `ms0:/P2CN/movie/`（18 个中文动画；可省略；缺少的动画自动播原版）
4. `GAME.TXT` → `ms0:/seplugins/GAME.TXT`（已有该文件时**追加**一行 `ms0:/seplugins/p2cn.prx 1`）

然后插入 UMD，从光盘启动游戏。

**环境要求**：PSP 自制系统（实测 6.60 PRO-B10 + Infinity）+ 正版日版 UMD（ULJM-05759）。

## 📌 致谢

本汉化补丁是在**原汉化团队**已完成工作的基础上制作的：简体中文文本与汉化数据包
（`P2PT_ALL.CPK`）、动画汉化内容均来自原汉化团队的发布版本；本项目只解决"正版日版 UMD 直读"的
加载与显示适配，不重新翻译。**已获得汉化组成员 逆华君 的授权。**

**原汉化团队**（排名不分先后）：

- **统筹**：猴王、wuwei、华君
- **翻译**：粽子无神、never again、淡淡的蛋蛋、塔图因的坏蛋、test play、水色的美学、猴王、寞魂、冬葉無、不是我呀、旺仔 英、铃幡、yatori、特鲁斯小饼干、Silverman、LEAF、tan
- **测试**：tan、华君、wuwei、隐秘
- **程序**：wuwei、华君
- **美工**：华君

![游戏内「汉化制作名单」](docs/screenshots/staff-credits.png)

*游戏内「汉化制作名单」画面（PSP 实机截图）*

汉化原作发布页面（哔哩哔哩）：
《女神异闻录2：罪》PSP 简体中文汉化完善版 — <https://b23.tv/dVk9vyd>

本项目参考过的开源仓库（完整列表见 [`ACKNOWLEDGMENTS.md`](ACKNOWLEDGMENTS.md)）：

- [TheSola10/umd-livepatch](https://github.com/Thesola10/umd-livepatch) — UMD 驱动挂钩思路
- [TotalKommando/psp-media-toolkit](https://github.com/TotalKommando/psp-media-toolkit) — **PSMF/PMF 封装规范**（动画重封装依据）
- [Jonathan64340/umd_dumper_psp](https://github.com/Jonathan64340/umd_dumper_psp) — UMD→ISO 导出
- [stepigor/pmf_converter](https://github.com/stepigor/pmf_converter) — PMF 封装参考
- [wicanr2/procfw](https://github.com/wicanr2/procfw) / [PSP-Archive/procfw](https://github.com/PSP-Archive/procfw) — PRO CFW 源码与导出 API
- [hz86/procfw-chn](https://github.com/hz86/procfw-chn) — PRO-C 中文版（调研参考）
- [hrydgard/ppsspp](https://github.com/hrydgard/ppsspp) — PSMF 头解析与 MPEG-PS 拆包逻辑

工具：FFmpeg/libx264、pspsdk、psplink。

使用前请先阅读原汉化组发布页的说明与使用约定；汉化文本版权归原汉化组所有。

## 🛠️ 技术原理（简述）

插件是 6.60 PRO 内核 PRX，在 `pspsys` 启动回调里完成：

1. **CPK 路径重定向**（`disc0:/PSP_GAME/USRDIR/pack/%s` → `ms0:/P2CN/%s`）；
2. **39 处代码差异**（码表引用 / 新增段跳转）；
3. **`.rodata`**：码表 16 KB、选框字符串、剩余差异 14 段 3.6 KB；
4. **`.data` 文本表**：按段移植 CN 运行时数据，指针位置保留零售值；
5. **地图帮助图例**：`0x49B800` 混合块按"文本中文 + 零售指针"处理；
6. **系统对话框**：memset 返回钩子把语言写成中文（读档/存档界面）。

完整分析记录（约 40 节）：[`docs/19-menu-translation-status.md`](docs/19-menu-translation-status.md)
版本索引（v69 → v169）：[`docs/20-version-index.md`](docs/20-version-index.md)

## 📂 目录

- [`plugin/`](plugin/) — 各版本 PRX 与源码
- [`docs/`](docs/) — 逆向分析、实验记录、版本索引
- [`tools/`](tools/) — CPK 解析、存档解压、差异对比等脚本
- [`release/v1.0`](release) — 发布说明（二进制见 Releases）

## ❓ 常见问题

**Q：启动后仍是日文？**
检查 `GAME.TXT` 是否生效（路径大小写、行内容）、`p2cn.prx` 是否在 `ms0:/seplugins/`、
CPK 是否在 `ms0:/P2CN/P2PT_ALL.CPK`。

**Q：鉴赏室里第一个动画（96 秒开场重制版）播放被跳过或结尾缺失？**

**已修复（v1.2）**：

- 冷启动直接进入鉴赏室播放该动画现在可以**完整播放到最后一秒**；
- 同一会话内**连续重播**也正常（无需预热）；
- 修复原因：该动画存在单帧过大的问题（超过 PSP 媒体引擎单帧上限），
  已用恒定码率重新编码；插件同时修复了重播时的文件句柄问题。

详细排查记录见 [`docs/19`](docs/19-menu-translation-status.md) §52–§79。

---

**Q：装了金手指插件（CheatMaster Fusion）但游戏内按音符键呼不出菜单？**

已排查：不是 p2cn 汉化插件的问题，而是 **psplink（调试插件）与 CheatMaster 冲突**。
正常游玩时请不要在 GAME.TXT 里加载 psplink.prx；
实测 p2cn.prx + prxshot + CheatMaster.prx 可同时在游戏内正常工作。
（调试时才临时加 psplink，用完注释掉即可。）

**Q：进入游戏黑屏或卡死？**
确认使用发布包内的 CPK（原始页序），并先只保留 `p2cn.prx` 一个游戏插件测试。

**Q：通关后、进入制作人员名单时黑屏卡死？**
**已修复（v1.4）**：最终 boss（奈亚拉托提普）后最后一个结局动画播完、进入片尾制作人员名单时
此前会停在黑屏（无 BGM、按键无反应）。原因：汉化数据包中 `credit.bin` 的压缩数据流不被
游戏内 CRI 解码器接受（加载返回 status=3），改用合规编码器重压缩同一内容后加载恢复正常。
详细排查记录见 [`docs/19` §83](docs/19-menu-translation-status.md)（续106 为修复结论）。

**Q：会影响存档吗？**
不会。插件只修改运行时内存，不改 UMD 与存档，存档格式与日版一致。

## 📜 License

**禁止商业使用**（见 [`LICENSE`](LICENSE)）：可免费使用、复制、修改与非商业分发，但严禁出售、付费分发、捆绑销售或任何以盈利为目的的使用；
修改版须保留署名与本协议，并注明修改。汉化文本与数据的版权归原汉化组所有。
