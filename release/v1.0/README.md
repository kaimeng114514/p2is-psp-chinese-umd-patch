# 发布版 1.0（Release v1.0）

**女神异闻录2 罪（PERSONA 2 INNOCENT SIN）正版日版 UMD 汉化补丁**

> 适用：PSP 自制系统（6.60 PRO-B10 等 PRO 系列）+ 正版日版 UMD（ULJM-05759）

## 发布内容

| 文件 | 说明 |
|---|---|
| [`p2cn.prx`](p2cn.prx) | 汉化插件 1.0（387,966 字节） |
| [`GAME.TXT`](GAME.TXT) | 插件启用配置 |
| [`使用说明.txt`](使用说明.txt) | 安装步骤与常见问题 |

校验值：

```
p2cn.prx      SHA256 6294D5712188909BA640991005CA463E5A6FC4B8F94D6379A62FD339EB0A5F80
P2PT_ALL.CPK  SHA256 490D6C6CAD878C9CFD39DA421C546BDF3149A026095F956FD5841DD457B28DC6
```

## 重要：汉化数据包 P2PT_ALL.CPK（253,613,232 字节）

由于单个文件超过 GitHub 的 100MB 限制，**CPK 未包含在本仓库中**。
请从汉化 ISO（`女神异闻录2罪_完成版_20261116_11.iso`）中提取：

- ISO 内偏移：`0x42DB7800`
- 长度：`253,613,232` 字节
- 文件头应为 ASCII `CPK `

可使用仓库脚本一键提取：

```bash
python tools/extract_cn_cpk.py "<汉化ISO路径>" "P2PT_ALL.CPK"
```

提取后请用上面的 SHA256 校验，确认与本发布版一致。

## 安装（三步）

1. `p2cn.prx` → `ms0:/seplugins/p2cn.prx`
2. `P2PT_ALL.CPK` → `ms0:/P2CN/P2PT_ALL.CPK`（文件名不可改，页序不可重排）
3. `GAME.TXT` → `ms0:/seplugins/GAME.TXT`（若已有，**追加**一行 `ms0:/seplugins/p2cn.prx 1`）
4. 插入 UMD，从光盘启动

## 效果

| 界面 | 状态 |
|---|---|
| 标题 / 剧情 / 对话 | ✅ 中文 |
| 设置菜单 / 鉴赏室 | ✅ 中文 |
| 读档 / 存档对话框 | ✅ 中文 |
| 取名确认框 | ✅ 是 / 否 |
| 地图帮助图例 | ✅ 全中文 |
| 教室 / 中庭 / 楼层切换 | ✅ 正常 |

## 技术说明

插件在 `pspsys` 启动回调中完成：

1. CPK 路径重定向（`pack/%s` → `ms0:/P2CN/%s`）；
2. 39 处代码差异（码表引用/新增段跳转）；
3. `.rodata` 码表 16KB、选框字符串（`0x3F9EBC/0x3F9EC4`）、剩余差异 14 段 3.6KB；
4. `.data` 文本表移植（指针位置保留零售值）；
5. 图例块 `0x49B800` 文本中文 + 零售指针，另有 2 段 240 字节精确修正；
6. memset 返回钩子设置系统对话框语言为中文（读档/存档界面）。

完整分析过程见 [`docs/19`](../../docs/19-menu-translation-status.md) §31–§37，
版本索引见 [`docs/20`](../../docs/20-version-index.md)。
