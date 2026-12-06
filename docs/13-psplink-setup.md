# 13 · PSPLINK 真机调试环境

## 1. 为什么要它

前 50 多版插件一直靠"写日志 → 崩溃 → 强制关机 → 读日志"迭代，
一次 5–10 分钟，崩溃后还拿不到现场。PSPLINK 提供：

- 实时内存读写（`memdump` / `peekw` / `pokew` / `findstr`）
- 断点（`bpset`）与寄存器现场（`exprint`）
- 反汇编（`disasm`）、汇编（`asm`）
- 模块信息与导入表（`modlist` / `modinfo` / `modimp`）
- 内存导出/导入（`savemem` / `loadmem`）

## 2. 安装与连接（本机实测流程）

### PSP 端

1. 下载 <https://github.com/pspdev/psplinkusb/releases> 的 `psplink.zip`（145 KB）
2. 把 `psplink.prx`、`usbhostfs.prx`、`psplink_user.prx`、`psplink.ini`
   放到 `ms0:/seplugins/psplink/`
3. `ms0:/seplugins/GAME.TXT` 加入一行：
   `ms0:/seplugins/psplink/psplink.prx 1`

> 做成**游戏插件**（而不是独立 EBOOT）是关键：这样游戏运行时 PSPLINK 常驻内核，
> USB 调试设备一直可用。独立 EBOOT 退出后 USB 就断了，游戏运行时连不上。

### PC 端

1. 下载 `pspsh-windows.zip`（2.3 MB），解压
2. 用 [Zadig](https://zadig.akeo.ie/) 给 `"PSP" Type B (VID 054C, PID 01C9)`
   安装 **libusb-win32** 驱动
3. `usbhostfs_pc.exe -b 20000 <共享目录>`（后台运行）
4. `pspsh.exe -p 20000 -e "<命令>"`

> **端口坑**：`usbhostfs_pc` 默认用 10000 起，本机被百度网盘的
> `YunDetectService` 占用，必须用 `-b` 换端口，pspsh 用 `-p` 对应。

## 3. 用它确认的三个事实

在游戏运行中（psplink 作为 game 插件加载）实测：

### 3.1 游戏模块与导入桩

```
modinfo 0x04701D33
  Name: pspsys  Entry: 0x08804108  TextAddr: 0x08804000
  Segment 0: 0x08804000 size 0x00416060
  Segment 1: 0x08C1A080 size 0x00286964

modimp 0x04701D33  (IoFileMgrForUser)
  Entry 13 : UID 0x109F50BC, Function 0x08B95CD4   ← sceIoOpen
  Entry 4  : UID 0x6A638D83, Function 0x08B95C8C   ← sceIoRead
  Entry 7  : UID 0x810C4BC3, Function 0x08B95CA4   ← sceIoClose
  Entry 8  : UID 0x89AA9906, Function 0x08B95CAC   ← sceIoOpenAsync
```

**确认我们一直补的 `0x08B95CD4` 就是 `sceIoOpen` 的桩，没有补错。**

### 3.2 CPK 是懒加载的

在 `0x08B95CD4` 下断点，然后在游戏里**按「新游戏」**，断点命中：

```
Exception - Breakpoint
Thread  - CriThread            ← CRI 文件库的线程
Module  - pspsys
EPC     - 0x08B95CD4
a0      - 0x08EA3818           ← 路径指针
a1      - 0x00004001           ← flags
ra      - 0x08A71BA4           ← 调用者
```

`a0` 指的内容：

```
08ea3818: "disc0:/PSP_GAME/USRDIR/pack/P2PT_ALL.cpk"
```

### 3.3 结论

- CPK **不是在启动时打开**，而是在"新游戏"等加载动作时才打开
- 打开请求**确实经过** `0x08B95CD4` 这个桩，路径包含 `P2PT_ALL`
- 所以**重定向目标完全正确**，之前失败的原因在跳板一侧（匹配逻辑或补桩时机）

## 4. 下一步（全部可实时验证）

1. 启用 p2cn 插件并启动游戏，用 `disasm 0x08B95CD4` 确认桩是否被改写成跳转
2. 若已改写，在跳板地址下断点，按「新游戏」，用 `exprint` 看跳板是否执行、
   `a0` 是否到达
3. 逐步定位跳板里哪一条指令出问题（`step` / `skip` 单步）

这一整套都**不需要重启主机**。
