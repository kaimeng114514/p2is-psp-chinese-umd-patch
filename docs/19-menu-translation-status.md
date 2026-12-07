# 系统菜单汉化：现状与工具链（2026-12-07 夜）

## 1. 已确认的事实

1. **汉化组做了设置菜单**：用 PPSSPP 运行汉化 ISO（`女神异闻录2罪_完成版_20261116_11.iso`），
   Config 菜单完全中文：文字信息速度、声音、BGM音量、效果音音量、语音音量、
   光标位置记忆、特写演出、镜头操作反转、动画尺寸、难易度变更、使用安装记录。
2. 汉化 ISO 的 `EBOOT.BIN` 是**未加密 ELF**（6,609,736 B），`P2PT_ALL.cpk` 与本地 CN CPK
   哈希一致，`datapack.bin` 与 UMD 版**逐字节相同**。
3. CN EBOOT 与零售 EBOOT 对比：`.text` **0 差异**、`.data` **0 差异**，
   差异只在 `.rodata`（0x3D246C 起 18KB）和新增的 `.p2linda`/`.qfont` 段。
4. 补丁的实际挂载点由**重定位表**决定（`.rel.p2linda.*`、`.rel.qfont`），
   例如 `.p2linda` 挂钩 VMA `0xD4DF8`，`.qfont` 还涉及 `0x8F6C`、`0x3793CC` 等。

## 2. UMD 移植的进展与阻碍

| 版本 | 内容 | 结果 |
|---|---|---|
| v69 | CPK 路径重定向 | ✅ 标题中文、剧情中文 |
| v82 | seg1 菜单字符串表（15 项） | 无变化 |
| v84 | CN 码表写入 `.data 0x41CD20` | 无变化 |
| v85/v86 | `.p2linda` 钩子移植 + CN `.rodata` 块 | 无变化 |
| v87 | 强制 `.p2linda` 中文路径 | 无变化 |
| v70/v89/v90 | `.qfont` 绘制钩子全开（各种变体） | ❌ 启动即崩溃 |

结论：`.qfont` 钩子在零售 EBOOT 上移植后必然崩溃（日志显示补丁全部安装成功，
钩子首次被绘制调用即崩），原因待查（栈/引擎状态/重定位差异）。

## 3. 新工具链（已跑通）

从 PPSSPP 抓 CN 运行时内存：

1. PPSSPP（1.17.1）加载 ISO → 按 **F2** 保存即时存档：
   `memstick/PSP/PPSSPP_STATE/NPJH50329_1.01_0.ppst`（7 MB）；
2. 存档为 zstd 流：用 **7-Zip 25.01** 从偏移 `0xB0` 解压出 41,400,444 字节原始数据；
3. 在解压数据中已能搜到 CN 的 `.rodata` 码表块与设置菜单字符串表。

待完成：PPSSPP 存档的 chunk 结构解析，得到精确 RAM 映像后，
与零售运行时（`retail_seg0.bin`/`retail_seg1.bin`）对比，列出汉化版真正改写的全部位置。

## 4. 关键文件

- 汉化 ISO：`C:\Users\凯梦\Downloads\女神异闻录2罪_完成版_20261116_11\*.iso`
- CN EBOOT（ELF）：`p2umd/work/iso_eboot.bin`（= `p2umd/extract/EBOOT.BIN`）
- 零售运行时 dump：`p2umd/work/retail_seg0.bin`、`retail_seg1.bin`
- 工具脚本：`p2umd/state_decompress.py`、`p2umd/search_state.py`、`p2umd/compare_runtime.py`、
  `p2umd/extract_iso_files.py`、`p2umd/extract_iso_datapack.py`
- 插件源码：`p2umd/plugin/main_v69..v90.c` + 各 `build_*.py`（生成 `*_blob.h`、`*_table.h`）
