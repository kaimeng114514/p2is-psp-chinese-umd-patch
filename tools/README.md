# tools

对汉化 ISO 做结构分析的 Python 脚本。全部使用 Python 3，无第三方依赖。

**所有脚本都需要你自己拥有正版游戏，并把脚本顶部的 `ISO` 常量改成你本地的路径。**
脚本不会下载任何东西。

| 脚本 | 作用 |
|---|---|
| `iso_probe.py` | 解析 ISO9660：卷信息、完整目录树、LBA/偏移/大小、ELF/CPK 魔数扫描 |
| `scan_iso.py` | 全盘扫描关键魔数（`PSAR`/ELF/`disc0:`/`CPK `/`CRILAYLA` 等）的偏移 |
| `probe2.py` | 提取 PARAM.SFO / BOOT.BIN / datapack.bin 并做字符串分析 |
| `boot_strings.py` | 扫描 `PSP_GAME/SYSDIR` 里的 ELF，列出 `disc0:` 与 `sce_lbn` 路径表 |
| `boot_vs_eboot.py` | 对比 BOOT.BIN 与 EBOOT.BIN 的 `sce_lbn` 表，确认是否被改过 |
| `extract_cpk.py` | 从 ISO 中按偏移+大小抽出两份 CPK（原版 / 汉化版） |
| `diff_cpk.py` | 两份 CPK 的分块差异统计 + CpkInfo 字符串表 |
| `cpk_probe.py` / `cpk_v2.py` | CRI CPK（@UTF 表）解析尝试，含正确的大端字段布局 |
| `analyze_eboot.py` | EBOOT ELF 的段/节布局、路径字符串所在 VMA、指针引用 |
| `find_open_stub.py` | 解析 `.lib.stub` 找到 `sceIoOpen` 导入桩地址并列出调用点 |
| `find_table_xref.py` | 找引用"文件表"的代码（lui/addiu 模式匹配） |
| `fmt_refs.py` | 找路径格式化模板（`disc0:/PSP_GAME/USRDIR/%s`）的代码引用 |
| `disasm_table.py` | 反汇编文件表附近的代码 |
| `prx_imports.py` | 解析任意 PSP PRX 的导入库名与 NID 列表（用来对照已知可用插件） |
| `cmp_ab.py` | 两份 CPK 区域的哈希/扇区级对比 |
| `xrange.py` | 从 ISO 里按偏移截取一段到文件 |

## 典型用法

```bash
python tools/iso_probe.py  "P2PT_ALL 所在 ISO"
python tools/scan_iso.py
python tools/boot_strings.py
python tools/analyze_eboot.py
python tools/prx_imports.py E:/seplugins/pspstates_kai.prx
```

## 说明

`cpk_probe.py` / `cpk_v2.py` 里对 CRI CPK 的 @UTF 表结构做了逆向：
表头是大端，列描述符 `flags(1B) + name_offset(4B)`，`num_columns` 在 0x18、
`row_length` 在 0x1A、`num_rows` 在 0x1C（相对表头）。本项目没有走到完整解包 CPK 这一步，
这两个脚本可以当作继续研究的起点。
