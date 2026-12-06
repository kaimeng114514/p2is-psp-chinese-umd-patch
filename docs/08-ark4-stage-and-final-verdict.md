# 08 · ARK-4 阶段（v37–v42）与数据面的最终判定

## 1. 安装 ARK-4

- 版本 `v42069r206`（2026-05，ARK-4 的最后一个正式版）
- 安装方式：`ARK_01234` → `ms0:/PSP/SAVEDATA/`，`ARK_Loader` → `ms0:/PSP/GAME/`，
  XMB 运行 `ARK Loader` 安装为 Live CFW
- 安装成功，PSP 3000 正常工作，`prev_handler` 从 `0x882086A8` 变为 ARK 的处理函数

## 2. ARK 上与 PRO 的差异

| 项目 | PRO-B10 | ARK-4 |
|---|---|---|
| `sceKernelQuerySystemCall(插件函数)` | 用户导出 → 号；内核导出 → -1 | **正常返回**（如 `0x2412`） |
| `sctrlHookImportByNID()` | 不存在 | 对每个模块返回 `0x8002013A` |
| `sctrlHENPatchSyscall()` | 静默无效 | **同样静默无效**（补丁后钩子一次没被调用） |

## 3. 逐版本结果

| 版本 | 做法 | 结果 |
|---|---|---|
| v37 | ARK `sctrlHookImportByNID` + 回溯扫描 | 所有模块 `ret=0x8002013A`，无 `HOOKED` |
| v38 | ARK `sctrlHENPatchSyscall` 替换表项 | `qsc(real_open)=0x2102`、`qsc(hook)=0x2412`，补丁"成功"但**钩子从未被调用**；且因日志走被钩的 `sceIoOpen` 导致递归崩溃 |
| v39 | 修掉递归（全部走内核指针） | 仍崩，钩子无调用记录 |
| v40 | 钩子入口打日志 | **游戏正常进入，但 `HOOK_OPEN`/`HOOK_READ` 一次都没出现** → 表补丁根本没生效 |
| v41 | 扫描内核 RAM 定位 syscall 表（用两个函数的索引交叉验证） | `base=0`，找不到 |
| v42 | 扩大候选（`0x0FFFFFFF` 掩码、用户别名、+1 标记位） | 仍 `base=0`；且 `qsc` 每次启动返回不同的号（`0x2102`/`0x2174`/`0x21A0`/`0x2218`/`0x221F`），说明不是固定索引 |
| v34-on-ARK | 自改导入桩 + ARK 的 `qsc` 号（`sceIoOpen`/`sceIoOpenAsync`） | 桩改对了，但游戏启动后不再调用"打开"，无触发 |
| v35-on-ARK | 自改导入桩 + 钩 `sceIoRead` | **一补就崩**，与 PRO 完全一致 |

## 4. v35-on-ARK 的日志（决定性证据）

```
=== P2CN patch v35 (read redirection) ===
cnfd=04450D75
real_open=88052ED0
real_read=88052FE0
patched_stubs=00000000
ready
PATCH pspsys
  nid=6A638D83          ← sceIoRead
  syscall=000024E2
PATCH pspsys
  nid=89AA9906
  syscall=000024E1
PATCH pspsys
  nid=109F50BC
  syscall=000024E1
（随后崩溃）
```

桩被成功改写，游戏一定会执行它（v34 证明原桩是 `jr $ra; syscall N`），
但执行后**没有进入我们的函数**而是崩溃——说明 syscall 派发到"插件导出的内核函数"这条路径
在两个 CFW 上都是坏的。

## 5. 最终判定

在 PSP 6.60 上，**把内核插件函数注册成用户可调用的 syscall** 这条路走不通：

- 分配能成功（ARK 上 `qsc` 返回合法号）
- 派发会崩溃（PRO、ARK 一致）
- 表定位不可行（`sctrlHENPatchSyscall` 无效，内存扫描找不到表，`qsc` 号每次不同）

**数据面（按文件重定向 CPK）到此确认不可行**，除非改用用户态代码方案。

## 6. 唯一剩下的技术方向：用户态跳板

原理：分配一块**用户内存**，写入一段位置无关的 MIPS 代码，把游戏调用桩直接指向它。

- 这段代码运行在用户态，所以不能被派发限制卡住
- 它需要：比较路径字符串 → 命中则把路径改成 `ms0:/P2CN/P2PT_ALL.cpk` → 调用原始桩（复制一份）
- 调用内核函数（`sceIoOpen`）在用户态是完全合法的（普通 syscall）
- 难点：要手写位置无关 MIPS、要自己复制原始桩、要保证栈和对齐

工作量估计：3–6 版插件、每版一次真机测试，成功率约一半。

## 7. 结论与建议

1. **接受 ISO 方案**（零风险，已验证可玩中文）
2. 或者做**精简 ISO**（剔除重复的日文 CPK 与 `I020.DAT`，1.5 GB → 约 700 MB）
3. 用户态跳板方案作为长期研究课题（本仓库已具备全部前置条件：找到了桩位置、
   知道桩格式、知道如何改写、有完整工具链）
