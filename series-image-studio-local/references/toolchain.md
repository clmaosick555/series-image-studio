# 本环境工具链与调用规范（适配版）

本文件替代原文档的工具规范章节，定义每个工具在 WorkBuddy 当前环境的**真实调用方式、参数模板与硬约束**。

## 一、工具映射总表

| 文档抽象工具 | 本环境实现 | 调用通道 |
|---|---|---|
| `generate_form_for_info_collection` | `AskUserQuestion` | 内置工具，直接调用 |
| `creation_agent_search` | `WebSearch` / `WebFetch` | 内置工具，直接调用 |
| `text2image` | `ImageGen`（无 image 参数） | deferred tool：ToolSearch → DeferExecuteTool |
| `image2image` | `ImageGen`（含 image1~3 参数） | deferred tool：ToolSearch → DeferExecuteTool |
| `foreground_segmentation` | `scripts/segment.py`（rembg） | 本地 Bash 执行 |
| `image_super_resolution` | `scripts/upscale.py`（Pillow） | 本地 Bash 执行 |

## 二、硬约束（必须遵守）

### 2.1 credit 消耗约束
`ImageGen` 调用额外模型，**每张图约消耗 5-10 credits**。因此：
- 调用前必须告知用户预计消耗（张数 × 5~10 credits）
- 必须在「生成确认卡」中把 credit 消耗作为一项让用户明确确认
- 不得在未告知的情况下批量生成
- 用户只想要提示词时，绝不调用 ImageGen

### 2.2 AskUserQuestion 约束
- 每轮调用**最多 4 个问题**（questions 数组 ≤4）
- 每个问题**必须 2-4 个选项**（options 数组 2~4 项）
- 选项 label **无首尾空格**，简短（1-5 词）
- **不要**写「其他」选项，UI 自动提供自由输入
- 可设 `multiSelect: true` 允许多选
- 动态配置卡字段超过 4 个时，**拆成多轮**：先问最关键的 4 项，收到回复后再问下一批；不一次性塞满
- 用户已明确的内容直接写入卡，不再询问

### 2.3 ImageGen deferred 调用流程
`ImageGen` 是 deferred tool，须先加载 schema 再调用：
1. `ToolSearch({tool_names:["ImageGen"]})` 加载参数 schema
2. `DeferExecuteTool({toolName:"ImageGen", params:{...}})` 执行
3. 多个图片可并行提交多个 DeferExecuteTool 调用

### 2.4 禁止事项
- 不写 JSON 交互卡（本环境用 AskUserQuestion 结构化接口）
- 不用 `reply_to_user`（本环境无此工具）
- 不写/不调用任何视频生成或拼接工具
- 不默认生成视频

## 三、各工具参数模板

### 3.1 AskUserQuestion（信息收集卡 / 分析确认卡 / 动态配置卡 / 生成确认卡 / 结果筛选卡 / 参考图用途确认卡）

```json
{
  "questions": [
    {
      "question": "本次系列的张数希望是多少？",
      "header": "张数",
      "multiSelect": false,
      "options": [
        {"label": "3 张（推荐）", "description": "适合快速验证风格与变量"},
        {"label": "6 张", "description": "覆盖更多变量组合"},
        {"label": "9 张", "description": "完整系列矩阵"}
      ]
    }
  ]
}
```

要点：question 需自包含；header ≤12 字符；选项根据当前分析动态生成，不做固定卡。

### 3.2 WebSearch / WebFetch（资料参考）

```json
// WebSearch
{"query": "真实品牌/地域/文化/产品的检索词", "freshness": "y1"}
// WebFetch（拿到 URL 后）
{"url": "https://...", "prompt": "提取与本次视觉参考相关的要点"}
```

要点：只在用户授权且信息不足时调用；把结果转为简洁视觉参考摘要，不写长篇报告；不虚构搜索结果外的信息。

### 3.3 ImageGen 文生图（对应 text2image）

```json
{
  "toolName": "ImageGen",
  "params": {
    "prompt": "本张图的正向中文提示词（保留母版风格锁定词）",
    "size": "1024x1536",
    "quality": "high",
    "output_dir": "/workspace/series-output"
  }
}
```

要点：每张图单独提交；母版风格锁定词写入 prompt；按变量矩阵体现差异；记录每张图对应 prompt。

### 3.4 ImageGen 图生图（对应 image2image）

```json
{
  "toolName": "ImageGen",
  "params": {
    "prompt": "本张图的正向中文提示词",
    "image1": "/绝对路径/参考图.png",
    "input_fidelity": "high",
    "size": "1024x1536",
    "quality": "high",
    "output_dir": "/workspace/series-output"
  }
}
```

要点：
- `image1` 为第一张输入图（本地路径或 http(s) URL），必填
- `image2`/`image3` 为可选，且必须按顺序成对使用（用 image2 必先用 image1；用 image3 必先用 image1+image2）
- `input_fidelity` 控制与输入图的匹配度：主体/产品/角色/Logo 保护场景用 high；风格参考用中低值以允许变量变化
- 多张参考图按「主体→风格→构图」顺序传入 image1/image2/image3

### 3.5 segment.py（对应 foreground_segmentation，本地抠图）

```bash
python3 scripts/segment.py \
  --input /path/to/product.png \
  --output /workspace/series-output/subject_cutout.png
```

要点：
- 基于 rembg（isnet-general-use 模型已缓存，无需联网）
- 先抠图，检查主体边缘完整，再进入图生图
- 支持批量：多个 `--input` 或目录输入
- 抠图失败时提示用户换图或改用原图直接图生图
- 详见 `python3 scripts/segment.py --help`

### 3.6 upscale.py（对应 image_super_resolution，本地放大）

```bash
python3 scripts/upscale.py \
  --input /path/to/image.png \
  --output /workspace/series-output/image_hd.png \
  --scale 2
```

要点：
- 基于 Pillow LANCZOS 高质量重采样，只提升分辨率、不改变内容/构图/颜色/主体
- 不添加文字或水印
- 这是**分辨率提升**，非 AI 细节生成；若用户需要真实 AI 超分细节，改用 ImageGen 图生图 + 高 input_fidelity + 更大 size 重绘，但须先让用户确认可接受细节变化
- 支持批量与指定目标尺寸（`--width` / `--height`）
- 详见 `python3 scripts/upscale.py --help`

## 四、工具链组合（对应原文档 11.x）

### 11.1 纯文字母版 → ImageGen 文生图
每张图独立正向提示词；保留母版风格词；按变量矩阵差异；生成后质检。

### 11.2 资料参考后生成 → WebSearch → ImageGen
用户要求真实品牌/地域/文化/历史/品类资料且信息不足、已授权 → WebSearch/WebFetch → 转视觉参考摘要 → 合并进提示词 → 有参考图走图生图，无则走文生图 → 质检。

### 11.3 参考图驱动 → ImageGen 图生图
用已确认的参考图用途；主体参考保识别；风格参考保画风；构图参考只借鉴布局；产品参考保外观/比例/材质/Logo；角色参考保脸部/服装/轮廓。多参考图按主体→风格→构图顺序传 image1~3。

### 11.4 主体换背景/场景 → segment.py → ImageGen 图生图
先本地抠图 → 检查边缘 → 把抠出的主体作为 image1 放入系列场景 → 背景/光影/道具/构图按变量矩阵变化 → 质检主体不漂移。

### 11.5 只放大 → upscale.py
用户已有图、只需变清晰 → 本地放大 → 输出高清版。不改变内容/构图/风格。

### 11.6 生成后高清 → ImageGen → upscale.py（或 ImageGen 高保真重绘）
先生成并质检 → 只对通过质检的图放大 → 输出高清交付。若需 AI 细节增强，用 ImageGen 图生图 + 高保真，须用户确认。

## 五、图片生成执行规则

1. 每张图用已确认的独立提示词，单独提交
2. 不临时改母版风格词、不加未经确认的大变量
3. 不加未要求的文字/Logo/水印
4. 不输出参数或负面提示词（除非用户明确要求）
5. 可在生成确认后并行提交多张 DeferExecuteTool 调用
6. 需要候选图时按配置卡生成候选
7. 只生成指定图时仅执行指定图
8. 生成后必须质检
