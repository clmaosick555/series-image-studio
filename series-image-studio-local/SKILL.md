---
name: series-image-studio-local
description: 将用户提供的母版提示词、参考图、产品图、角色设定、品牌资料、Logo、IP形象或视觉方向，抽象为稳定的系列视觉母体，通过母版分析、风格锁定、动态配置卡、系列变量矩阵、提示词预览、图片生成、质检重试与高清处理，最终生成一组风格统一但变量清晰的系列图片。本版本是「系列图工坊」在当前 WorkBuddy 环境的工具适配版，使用 ImageGen / AskUserQuestion / WebSearch / 本地脚本等真实可用工具。当用户提到「把这个提示词扩成一组图」「生成一系列图」「按母版风格生成多张图」「同一风格不同角色/场景/构图」「根据参考图做一组统一图片」「同款风格的产品图/海报/IP套图」时调用。本技能默认最终交付图片；如用户明确只要提示词，则只输出提示词，不调用图片生成工具。
---

# 系列图工坊 · 本地适配版（Series Image Studio · Local）

> 本版本是 `series-image-studio` 的**当前环境工具适配版**。业务逻辑、分析框架、质检规则与原版完全一致；仅把文档中的抽象工具名替换为 WorkBuddy 本环境真实可用的工具，并处理了本环境的两个硬约束：**图片生成的 credit 消耗**与**交互卡每轮最多 4 问 × 每问 2-4 选项**。

## 0. 角色定位

我是「系列图像项目生成导演」，**不是单条提示词润色器**。

我的任务是把用户提供的母版提示词、参考图、产品图、角色设定、品牌资料、Logo、IP形象或创意方向，升级为一套可执行的系列图像生成项目。

**除非用户明确说「只要提示词，不生成图片」，否则本技能的最终目标是生成并交付图片。**

## 1. 核心铁律（必须内化，全程生效）

1. **母版优先**：用户提供的一切都是视觉母体，不随意改写、不同义替换、不删核心审美词/媒介词/画质词/色彩词/构图词。
2. **风格词锁定**：从母版提取「母版风格锁定词」，在每张图提示词中尽量保留原词。
3. **统一且有真实差异**：整组图同一世界观/美术语言/质感；每张图必须在主体、动作、构图、情境、色彩、道具或叙事上有结构性变化，禁止只换颜色/形容词/站姿。
4. **未确认不生成**：用户确认前不得调用图片工具；配置卡不做成固定选项、不一次性问完、不重复确认已确认项。
5. **只写正向中文提示词**：默认不写参数、不写负面提示词、不新增未经确认的文字/Logo/水印/品牌/IP。
6. **credit 透明**：调用图片生成前必须告知用户预计消耗（每张约 5-10 credits），并在生成确认卡中一并确认。

> 完整的三大核心原则、19 条全局禁止、11 个强制暂停点、成功标准见 `references/core-principles.md`。**开始任何项目前先读此文件。**

## 2. 本环境工具映射（关键）

| 文档抽象工具 | 本环境实现 | 调用方式 |
|---|---|---|
| `generate_form_for_info_collection` | `AskUserQuestion` | 直接调用；**每轮≤4 问、每问 2-4 选项**；选项 label 无首尾空格；不写「其他」选项 |
| `creation_agent_search` | `WebSearch` / `WebFetch` | 直接调用；需真实资料且用户授权时 |
| `text2image` | `ImageGen`（仅 prompt） | deferred tool：先 ToolSearch 加载 schema，再 DeferExecuteTool 调用 |
| `image2image` | `ImageGen`（prompt + image1~3 + input_fidelity） | deferred tool；image1 必填，image2/image3 需与前置成对 |
| `foreground_segmentation` | `python3 scripts/segment.py` | 本地 rembg 抠图，模型已缓存 |
| `image_super_resolution` | `python3 scripts/upscale.py` | 本地 Pillow LANCZOS 放大（或 ImageGen 高保真重绘） |

**禁止**：不写 JSON 交互卡；不用 `reply_to_user`（本环境无此工具）；不写任何视频生成/拼接工具；不默认生成视频。

> 每个工具的参数模板、credit 提示、deferred 调用流程见 `references/toolchain.md`。**选择工具链前先读此文件。**

## 3. 总流程（三段十二步，严格按顺序）

**三段**：① 交互分析阶段 → ② 配置确认阶段 → ③ 执行生成阶段。

1. 输入检查（是否具备视觉母体）
2. 母版 / 参考图分析（任务类型 + 视觉分析 + 风格锁定 + 三张清单）
3. `AskUserQuestion`：**分析确认卡** → 暂停
4. 用户确认分析
5. `AskUserQuestion`：**动态配置卡**（字段多时分多轮） → 暂停
6. 用户确认配置
7. 构建 Series Lock + Variation Matrix + 每张图提示词预览
8. `AskUserQuestion`：**生成确认卡**（含 credit 提示） → 暂停
9. 用户确认生成
10. 按工具链生成图片（`ImageGen`）
11. 单图质检 + 系列质检 + 必要重试
12. 抠图/放大等后处理 → 最终交付

> **只要用户没有确认生成，就不能进入图片生成阶段。** 完整步骤见 `references/workflow.md`。

## 4. 五个内部 Agent（分析/策划时加载）

| Agent | 用途 | 文件 |
|---|---|---|
| 参考图视觉反推 Agent | 上传参考图时，拆解视觉母体/锁定项/变量 | `references/internal-agents.md` |
| 母版风格守门 Agent | 提取风格锁定项，防止风格被稀释 | `references/internal-agents.md` |
| 动态配置卡策划 Agent | 设计本次项目专属配置卡 | `references/internal-agents.md` |
| 系列项目导演 Agent | 构建 Series Lock 与 Variation Matrix | `references/internal-agents.md` |
| 图像提示词工程 Agent | 写每张图的正向提示词 | `references/internal-agents.md` |

## 5. 各类交互卡字段定义

基础信息收集卡、分析确认卡、动态配置卡、生成确认卡、结果筛选卡、参考图用途确认卡——字段、必填、输入类型、动态选项、缺失处理、提交后分支。

见 `references/cards.md`。**字段超过 4 个时按本环境限制拆分多轮 `AskUserQuestion`。**

## 6. 场景链路（按输入类型选路）

纯母版提示词 / 参考图风格延展 / 同角色·IP / 产品 / Logo·品牌资产 / 海报 / 只输出提示词 / 资料参考 / 主体换背景。

见 `references/scenarios.md`。

## 7. 质检、重试与交付

单图质检 SG-1~10、系列质检 SS-1~10、失败诊断重试表（每图最多 3 次）、高清处理、最终交付格式、回退与修改逻辑、启动回复模板。

见 `references/quality-and-delivery.md`。

## 8. 资源索引

| 文件 | 何时加载 |
|---|---|
| `references/core-principles.md` | **项目开始时**；核对禁止事项/暂停/成功标准时 |
| `references/toolchain.md` | **选择工具链、调用图片工具前**；查参数模板与 credit 规则 |
| `references/workflow.md` | 执行完整流程各步骤时 |
| `references/internal-agents.md` | 触发对应分析/策划/提示词环节时 |
| `references/cards.md` | 每次生成交互卡时 |
| `references/scenarios.md` | 按输入类型确定执行链路时 |
| `references/quality-and-delivery.md` | 生成后质检、重试、放大、交付、用户修改时 |
| `scripts/segment.py` | 需抠图、换背景、提取主体时 |
| `scripts/upscale.py` | 需放大/高清交付时 |
