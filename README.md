# Persona 2: Innocent Sin (PSP) — UMD 直读汉化补丁研究

> **目标**：让**正版日版 UMD**在从光盘启动游戏的同时显示中文汉化内容。
> 汉化内容来源：民间"完成版"汉化 ISO（基于日服下载版 NPJH50329）。
>
> **当前状态（2026-12-08）**
>
> | 内容 | 状态 |
> |---|---|
> | 标题画面 | ✅ 中文 |
> | 剧情 / 对话 | ✅ 中文，字形正确 |
> | 设置菜单（Config） | ✅ **全部中文**（v114 起） |
> | 鉴赏室 | ✅ **全部中文**（v122 起） |
> | 读档界面 | 🔶 仍日文（v127 待测） |
>
> 可用配置：插件 **v122**（`plugin/p2cn_v122.prx`，设置菜单+鉴赏室中文）
> 或 `p2cn_v69.prx`（仅剧情中文）+ 原始 CN CPK（`ms0:/P2CN/P2PT_ALL.CPK`）
> + `GAME.TXT` 启用。核心机制见 `docs/19` §26。

---

## 一句话结论

汉化补丁**不是纯数据补丁**：它把 CPK 换成汉化版，同时往 EBOOT 增加 4 个节
（`.p2linda.text/rodata`、`.qfont.text/data`）并用**重定位**改写少量代码
（绘制入口、排版入口、码表引用）。因此 UMD 直读需要同时解决
**数据重定向**（已完成）与**文本/字体链路替换**（菜单部分进行中）。

---

## 已达成（UMD 实机）

- **CPK 路径重定向**：插件在 `pspsys` 启动回调里改写启动前数据字符串
  `disc0:/PSP_GAME/USRDIR/pack/%s` → `ms0:/P2CN/%s`，使游戏第一次打开 CPK
  （含字体加载）就走记忆棒；
- 使用**原始 CN CPK（页序不重排）**后，标题/剧情/对话均为中文且字形正确；
- 反例记录：页序重排（V1/V2）会破坏排版（文字消失），已废弃。

## 系统菜单汉化（进行中）

**已证实**：汉化 ISO 的 Config 菜单是中文（PPSSPP 实拍），汉化组做了这部分。

**静态分析已破解**（详见 `docs/19`）：

- 用 PPSSPP 即时存档 + 7-Zip 解 zstd 取得 CN 运行时内存
  （映射：`state_offset = ram_addr - 0x08800000 + 0x800048`）；
- CN 运行时 vs 零售运行时（seg0）共 **5408 处** 32 位差异：
  - 39 处代码（2 处跳进新增段，37 处码表引用改为 `.rodata` 的 CN 码表）；
  - 4946 处 `.rodata` 数据（CN 码表/数据块）；
  - 423 处过渡区索引；`.data` **0 处**。
- 新增段在运行时是**已重定位**的（`jal` 目标、13 项返回地址表），
  必须使用运行时字节而非 EBOOT 文件字节。

**实机实验结论**：

| 版本 | 做法 | 结果 |
|---|---|---|
| v93/v94 | 全量差异 / 文件字节镜像 | 崩溃或跳过 |
| v95 | 运行时镜像 + 固定地址分配 | 分配器忽略提示，模块基址被顶走 → 跳过 |
| v96/v97 | 晚分配 + 动态重定向 | 补丁全部应用，但**黑屏** |
| **v98** | 只应用 39 处代码差异 + 运行时段镜像 | ✅ 能启动；对话乱码（码表引用指向未填充的 `.rodata`） |
| **v99** | v98 + 只补 CN 码表区（`0x3D246C`，0x2000 字节） | ✅ **对话恢复中文**；菜单仍日文 |
| v100 | 在 `.qfont` 钩子入口加计数器 | 已构建，待实机验证 |

**关键教训**：`.rodata` 不能整体覆盖（零售与 CN 的 `.rodata` 布局不同，
覆盖后黑屏）；只补码表区是安全的。

**下一步**：v100 计数器判断 `.qfont` 绘制钩子是否被调用
（计数 0 → 菜单绘制不走该钩子；计数 >0 → 钩子内部纹理替换逻辑需修正）。

---

## 目录

```
docs/
  01-patch-analysis.md              汉化补丁构成逆向
  02-io-architecture-and-redirect.md  PSP I/O 分层与 UMD 驱动拦截
  03-experiment-log.md              v1 → v21 插件实验全记录
  04-eboot-injection-plan.md        字库注入方案
  05-build-environment.md           无 devkitPro 的 PRX 构建
  06-isofs-stage-and-conclusion.md  isofs 阶段实验与结论
  07-import-stub-hooking.md         导入桩钩子方案
  08-ark4-stage-and-final-verdict.md ARK-4 阶段与 syscall 派发判定
  09-retail-vs-cn-eboot.md          零售版 vs CN 版 EBOOT 对比
  10-cn-patch-algorithm.md          汉化补丁算法（p2linda/qfont）
  11-user-mode-trampoline.md        用户态跳板
  12-retail-function-search.md      零售版函数搜索
  13-psplink-setup.md               PSPLINK 真机调试环境
  14-umd-redirect-success.md        UMD 直读汉化成功（数据面）
  15-umd-codetable-investigation.md 码表定位（一）
  16-static-analysis-final.md       静态分析收尾
  17-umd-boot-redirect.md           开机重定向突破 + .qfont 机制
  18-final-solution.md              最终可用方案（v69 + 原始 CN CPK）
  19-menu-translation-status.md     系统菜单汉化：现状、工具链、运行时差异破解
plugin/
  p2cn_v69.prx                      当前可用插件（CPK 路径重定向）
  p2cn_v9x.prx                      菜单汉化实验插件（v93–v100）
  sources/                          插件 C 源码与生成脚本
  imports*/                         导入桩
  build*.sh                         构建脚本
tools/                              逆向/分析脚本（CPK、存档解压、差异对比等）
```

## 环境与复现

- PSP：6.60 PRO / ARK-4，psplink 作为游戏插件；
- 构建：WSL + pspsdk（`plugin/sources/build.sh`）；
- 记忆棒布局：
  ```
  ms0:/P2CN/P2PT_ALL.CPK       原始 CN CPK（253,613,232 B）
  ms0:/SEPLUGINS/p2cn.prx      v69
  ms0:/SEPLUGINS/GAME.TXT      ms0:/seplugins/p2cn.prx 1
  ```

## 参考

- 外部研究项目（字库格式、编码公式、工具）：
  `Lazusion/persona2-innocent-sin-cn-hanization-ai-research`
  （MIT；本仓库 `docs/19` 记录了其要点与可复用工具）。
