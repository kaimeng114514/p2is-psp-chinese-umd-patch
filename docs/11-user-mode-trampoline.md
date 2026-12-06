# 11 · 用户态跳板：CPK 重定向的可行实现

## 1. 为什么需要它

前面 48 版插件证明了两条路都堵死：

| 方案 | 失败原因 |
|---|---|
| 系统调用表钩子（v1–v16、v27–v42） | 6.60 内核不允许把插件内核函数注册成用户可调用的 syscall：分配能成功，派发必崩 |
| 驱动回调里读记忆棒（v17–v26） | UMD 驱动 / isofs 驱动的回调里重入 IoFileMgr 会死锁或损坏状态 |

用户态跳板同时绕开两者：**钩子代码本身运行在用户态**，它调用 `sceIoOpen` 是普通
系统调用，不涉及"插件函数进 syscall 表"；它也不在任何驱动回调里。

## 2. 实现原理

```
游戏代码
  jal sceIoOpen_stub          ; 原来的导入桩：jr ra; syscall N
      │
      ▼
导入桩（被改写）
  j  trampoline               ; 跳到用户内存
      │
      ▼
trampoline（用户内存，本文件提供）
  lui  t0, hi(cn_path)
  ori  t0, t0, lo(cn_path)
  lui  t9, hi(orig_stub)
  ori  t9, t9, lo(orig_stub)
  扫描 a0 指向的路径，找 "P2PT_ALL"
  找到 → a0 = ms0:/P2CN/P2PT_ALL.cpk
  jr   t9                     ; 尾跳到原桩副本
      │
      ▼
原桩副本（用户内存）
  jr   ra
  syscall N                   ; N 是原桩里的系统调用号
```

### 2.1 寄存器约束

跳板只使用 `t0`–`t3`、`t9`（全部 caller-saved），因此：

- `a0`/`a1`/`a2`（路径、flags、mode）原样到达
- `ra` 完全不被修改 → 原桩的 `jr ra` 仍然返回游戏
- 不使用栈 → 不会破坏游戏栈

### 2.2 汇编源码

`plugin/trampoline/trampoline.S`，编译后 192 字节（`trampoline.h` 内嵌为数组）。

关键片段：

```asm
	lui	$t0, 0x0000		/* 安装时填入 cn_path 地址 */
	ori	$t0, $t0, 0x0000
	lui	$t9, 0x0000		/* 安装时填入原桩副本地址 */
	ori	$t9, $t9, 0x0000
	move	$t1, $a0
find:
	lbu	$t2, 0($t1)
	beq	$zero, $t2, call_orig
	...
	move	$a0, $t0
call_orig:
	jr	$t9
	nop
```

## 3. 安装流程（插件 v48）

1. `sceKernelAllocPartitionMemory(USER, "p2cn", 0x100, 0x400, 0)`
   → `sceKernelGetBlockHeadAddr()` 取得用户地址
2. 把 `tramp_blob` 拷到块首
3. 块内 `+0x100` 放 `"ms0:/P2CN/P2PT_ALL.cpk"`
4. 块内 `+0x180` 留作原桩副本
5. 回填跳板里的两对 `lui/ori` 立即数
6. 找到游戏模块 `IoFileMgrForUser::sceIoOpen` 的导入桩：
   - 保存原两条指令到 `+0x180`
   - 写入 `j trampoline` + `nop`
7. `sceKernelDcacheWritebackAll()` + `sceKernelIcacheInvalidateAll()`

## 4. 已解决/未解决的问题

| 项目 | 状态 |
|---|---|
| 跳板汇编与机器码 | ✅ 编译通过（192 字节） |
| 安装插件 | ✅ 编译通过（v48，5,606 字节） |
| 内存分配 API | ✅ `SysMemForKernel::sceKernelAllocPartitionMemory` (0x237DBD4F) |
| 用户内存可执行性 | ⚠️ PSP 无 NX，用户内存应可执行，未实测 |
| 缓存一致性 | ⚠️ 已刷 D/I cache，未实测 |
| 桩定位 | ✅ v34 已验证可定位并改写游戏模块的 `sceIoOpen` 桩 |
| 真机行为 | ❌ 未测试（本轮为离线工作） |

## 5. 前提与风险

- **只解决数据面**。字库注入（`docs/10`）仍需另做，否则读到的汉化 CPK 也无法显示中文。
- 跳板只能重定向"路径匹配 `P2PT_ALL`"的 `sceIoOpen`。
  若游戏在插件加载前就已打开该文件（`docs/09` 的结论），则需要改为钩 `sceIoRead`
  并按 fd 判断——跳板同样适用，只是判断逻辑不同。
- 改写导入桩后若跳板有 bug，游戏会在**下一次打开文件时**崩溃；恢复方法是把
  `game.txt` 里本插件关掉。

## 6. 下一步

1. 真机测试 v48：确认 `STUB PATCHED` 日志出现，且游戏能进标题（说明没有把其他文件打开搞坏）
2. 若 `sceIoOpen` 时机太晚（CPK 已打开），改用 `sceIoRead` 版跳板
3. 数据面通了之后，再处理字库注入（`docs/10` 第 5 节的移植问题）
