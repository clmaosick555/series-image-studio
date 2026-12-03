# 系列图工坊（Series Image Studio）

把一段母版提示词、一组参考图或品牌素材，扩成一组**风格统一但变量清晰**的系列图片。

这是一个 Agent Skill（智能体技能包），遵循 Agent Skills 标准目录结构：`SKILL.md` 作为入口，详细规则拆到 `references/` 按需加载。

## 两个版本

| 版本 | 目录 | 定位 | 适用环境 |
|---|---|---|---|
| 忠实文档版 | `series-image-studio/` | 原样还原设计文档，工具名为抽象代号 | 提供 `text2image` / `image2image` 等标准工具的创作平台 |
| 本地适配版 | `series-image-studio-local/` | 映射为真实可调用工具，附本地抠图/放大脚本 | WorkBuddy 环境（`ImageGen` / `AskUserQuestion` / `WebSearch`） |

两版的业务逻辑、分析框架、质检规则完全一致，区别只在工具层。详细差异见各目录的 `references/toolchain.md`。

## 目录结构

```
.
├── series-image-studio/            # 忠实文档版
│   ├── SKILL.md                    # 入口：角色、核心原则、总流程、资源导航
│   └── references/
│       ├── core-principles.md      # 三大原则 / 禁令 / 暂停点 / 成功标准
│       ├── toolchain.md            # 抽象工具规范与工具链
│       ├── workflow.md             # 标准流程 / 任务判断 / Series Lock 与变量矩阵
│       ├── internal-agents.md      # 5 个内部 Agent 提示词
│       ├── cards.md                # 6 类交互卡字段定义
│       ├── scenarios.md            # 9 条输入场景链路
│       └── quality-and-delivery.md # 质检 / 重试 / 交付
├── series-image-studio-local/      # 本地适配版（多 scripts/）
│   ├── SKILL.md
│   ├── references/                 # 同上，工具名已映射
│   └── scripts/
│       ├── segment.py              # 本地抠图（rembg，需 pip install rembg）
│       └── upscale.py              # 本地放大（Pillow LANCZOS）
├── LICENSE                         # MIT
└── README.md
```

## 安装

把对应版本的**整个目录**放进你的 agent 的 skills 目录（不要只放 `SKILL.md`，`references/` 是按需加载的必需资源）。

- **WorkBuddy / CodeBuddy**：`~/.codebuddy/skills/`
- **DeepSeek Harness**：项目根 `/.dsh/skills/` 或用户级 `~/.dsh/skills/`（注意：DSH 不递归扫描，skill 必须是根目录的直属子目录）
- **Claude Code**：`~/.claude/skills/`
- **其它支持 Agent Skills 标准的 agent**：放到其声明的 skills 根目录

安装后重启 agent 或刷新 skills 列表。也可以用 `/series-image-studio-local` 显式调用。

> 若目标环境不提供适配版所需的工具，请改装忠实文档版，并按目标平台的工具做一次映射（参考本地适配版的 `references/toolchain.md`）。

## 使用

直接描述你的系列图需求即可，例如：

- "把这个提示词扩成一组图，换三种不同角色和动作"
- "根据这几张参考图，做一组统一风格的产品海报"
- "同一套视觉语言，出 6 张二十四节气系列图"

触发后技能会依次完成：母版分析 → 风格锁定 → 配置确认（多轮交互卡）→ 系列变量矩阵 → 提示词预览 → 逐图生成 → 质检重试 → 高清交付。

除非你明确说"只要提示词，不生成图片"，否则默认交付图片。

## 依赖

- **忠实文档版**：依赖目标平台提供 `text2image`、`image2image`、`generate_form_for_info_collection` 等抽象工具
- **本地适配版**：依赖 WorkBuddy 的 `ImageGen`（图片生成，有 credit 消耗）、`AskUserQuestion`、`WebSearch`；两个本地脚本依赖 Python 3 的 `rembg`（首次运行需联网下载模型）与 `Pillow`

## 许可证

MIT — 可自由使用、修改、商用，保留版权声明即可。详见 [LICENSE](LICENSE)。
