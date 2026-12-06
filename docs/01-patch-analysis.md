# 01 · 汉化补丁构成逆向

## 1. ISO 层

汉化 ISO：`1,629,788,160` 字节（795,795 × 2048），ISO9660，`DISC_ID = NPJH50329`。

目录树（关键项，偏移 = LBA × 2048）：

| 路径 | LBA | 偏移 | 大小 |
|---|---|---|---|
| `PSP_GAME/SYSDIR/BOOT.BIN` | 56816 | 0x06EF8000 | 6,554,584（目录项指向的区域实际为空，真实 BOOT.BIN 在 0x110000） |
| `PSP_GAME/SYSDIR/EBOOT.BIN` | 792567 | 0x60BFB800 | 6,609,736（**未加密 ELF**，被移到 ISO 末尾） |
| `PSP_GAME/PARAM.SFO` | 56512 | 0x06E60000 | 560 |
| `PSP_GAME/INSDIR/I020.DAT` | 60096 | 0x07560000 | 253,748,896（安装包） |
| `PSP_GAME/USRDIR/pack/P2PT_ALL.cpk` | 547695 | 0x42DB7800 | **253,613,232（汉化数据）** |
| `PSP_GAME/USRDIR/pack/datapack.bin` | 277904 | 0x21EC8000 | 75,440（MIG 纹理容器） |
| `PSP_GAME/USRDIR/sdata/BGMALL.BIN` | 188064 | 0x16F50000 | 183,977,984 |
| `PSP_GAME/USRDIR/sdata/VOICEALL.BIN` | 184000 | 0x16760000 | 8,296,448 |
| `PSP_GAME/SYSDIR/UPDATE/DATA.BIN` | 7872 | 0x00F60000 | 99,614,720 |

### 两份 CPK

`0x21EE0000` 处还有一份 **249,856,176 字节的 CPK**，即日版原盘 CPK 的原始位置：

- LBA `0x43DC0` = 277,952 → 偏移 `0x21EE0000`
- 大小 `0x0EE454B0` = 249,856,176
- 与汉化 ISO 内原版 CPK 完全一致

也就是说汉化 ISO = 日版 ISO + 追加汉化 CPK + 重写 ISO9660 目录 + 重新打包 EBOOT。
原版 CPK 没有被改动，仍留在原位置。

## 2. 游戏二进制里的文件表

从 EBOOT 的 `.rodata` 里提取出的 UMD 文件表（游戏内建，31 个文件）：

```
disc0:/PSP_GAME/PARAM.SFO                    disc0:/sce_lbn0xdcc0_size0x230
disc0:/PSP_GAME/ICON1.PMF                    disc0:/sce_lbn0xdcd0_size0x68800
disc0:/PSP_GAME/PIC1.PNG                     disc0:/sce_lbn0xddb0_size0x1757b
disc0:/PSP_GAME/ICON0.PNG                    disc0:/sce_lbn0xdde0_size0x3406
disc0:/PSP_GAME/SYSDIR/BOOT.BIN              disc0:/sce_lbn0xddf0_size0x64040c
disc0:/PSP_GAME/INSDIR/ICON0.PNG             disc0:/sce_lbn0xea80_size0x3ad1
disc0:/PSP_GAME/INSDIR/PIC1.PNG              disc0:/sce_lbn0xea90_size0x164cb
disc0:/PSP_GAME/INSDIR/I020.DAT              disc0:/sce_lbn0xeac0_size0xf1fe6a0
disc0:/PSP_GAME/USRDIR/sdata/VOICEALL.BIN    disc0:/sce_lbn0x2cec0_size0x7e9800
disc0:/PSP_GAME/USRDIR/sdata/BGMALL.BIN      disc0:/sce_lbn0x2dea0_size0xaf74800
disc0:/PSP_GAME/USRDIR/pack/datapack.bin     disc0:/sce_lbn0x43d90_size0x126b0
disc0:/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk     disc0:/sce_lbn0x43dc0_size0xee454b0
disc0:/PSP_GAME/USRDIR/pack/movie/F0146.pmf  disc0:/sce_lbn0x61a50_size0x6a1800
...
```

**关键点**：`P2PT_ALL.cpk` 在 UMD 上的位置是 LBA `0x43DC0`，大小 `0xEE454B0`，
与汉化 ISO 里那份"原始 CPK"完全一致 —— 说明汉化版就是基于这张盘的数据做的。

**但**：这些路径字符串在 EBOOT 里**没有任何代码引用**，只出现在一张指针重定位表里。
实测把这些字符串改成 `ms0:` 路径完全无效，游戏照旧读光盘。
游戏打开 CPK 的代码路径不在这些字符串上（推测走 CRI 的二进制文件表 + 运行时拼路径）。

## 3. EBOOT 里的汉化代码（重点）

汉化版的 EBOOT 是解密后的 ELF，节表里比原版多了 4 个节 + 4 个重定位节：

| 节 | VMA | 大小 | 内容 |
|---|---|---|---|
| `.p2linda.text` | 0x0069CA00 | 0x298 (664 B) | 文字解码/分发钩子 |
| `.p2linda.rodata` | 0x0069CC98 | 0x391E (14.6 KB) | 16 位码表（汉字映射） |
| `.qfont.text` | 0x006A05C0 | 0x4F0 (1.2 KB) | 字形渲染函数 |
| `.qfont.data` | 0x006A0AB0 | 0x8170 (33.1 KB) | `MIG.00.1PSP` 字形纹理图集 |

重定位节：

```
.rel.p2linda.hook   8 B   1 条：offset=0x000D4DF8  -> 指向 .p2linda.text
.rel.p2linda.text  24 B   3 条：0x208 / 0x288 / 0x290
.rel.qfont        168 B  22 条：0x3DC0 ... 0x3793CC
```

`.rel.p2linda.hook` 那一条是关键：它把 VMA `0x0D4DF8`（模块基址 `0x08804000` 时即
运行时地址 `0x08D4DF8`）处的一条指令改成跳转，跳到 `.p2linda.text`。

原位置是一条 `j 0x00000000`（`0x08000000`），由重定位在加载时填入真实目标。

换句话说：

> 汉化组往 EBOOT 里塞了一整套**自定义中文字库 + 渲染器**，
> 并在游戏原有的一处代码里插了一条跳转把它挂上去。
> 原版 EBOOT 没有这套东西，所以即使把 CPK 换成汉化的，也显示不出中文。

## 4. 其它发现

- `BOOT.BIN` 与 `EBOOT.BIN` 是同一份代码（前者未加密，后者是重新打包/解密版）。
- EBOOT 的 `.text` 起始 0x24，`.rodata` 0x393180，`.data` 0x416080；新增的 4 个节全部追加在 0x69CA00 之后，
  没有移动原有节 → **原版 EBOOT 与汉化 EBOOT 的前半部分布局应当一致**。
- 文件表里 `datapack.bin` 与 `I020.DAT` 的大小和汉化 ISO 目录里的一致，说明这两个文件没被改。
- 汉化 CPK 的尾部（超出原盘 extent 的 3.76 MB）不是填充数据，而是 `CpkEtocInfo`
  （含 `UpdateDateTime`、`LocalDir` 等 @UTF 表），所以**不能简单截断 CPK**。
