# Yabo Diagram Skin

本文件是 `yabo_platform_note/调研/diagram-design/` 的有效皮肤说明。它不是 diagram-design 的全局 profile；如果以后要让其他项目复用，可把同样的 token 保存为 `~/.diagram-design/profiles/yabo.md`。

## 品牌来源

- 平台主色：Odoo `$o-brand-primary` = `#1677ff`（`showroom_backend_theme/static/src/scss/primary_variables.scss`）。
- 强调色：`#0b5ed7`。这是 `#1677ff` 的加深版本，用作文字、描边和箭头时对 `#f7f8fa` 的对比度约 5.4:1，满足 WCAG 4.5:1；原始 `#1677ff` 只有约 3.8:1，不直接当文字色。
- 中性色沿用蓝灰 editorial 体系，避免把 Odoo 后台的亮蓝铺满整张图。

## 语义 token

| Role | Value | 用途 |
|---|---|---|
| `paper` | `#f7f8fa` | 页面与 SVG 背景 |
| `paper-2` | `#eef1f5` | 图框、外部来源节点 |
| `ink` | `#1f2933` | 主文字、主描边 |
| `muted` | `#52606d` | 次级文字、默认箭头 |
| `soft` | `#67707c` | 工具名、脚注、边界标签 |
| `rule` | `rgba(31,41,51,0.12)` | 细分割线 |
| `rule-solid` | `#cbd2d9` | 强边框 |
| `accent` | `#0b5ed7` | 1–2 个焦点元素、模块交接箭头 |
| `accent-tint` | `#eef4ff` | 焦点节点填充 |
| `link` | `#0f62d6` | HTTP/API 或外部链接（本组图未用） |

焦点规则：每张图最多一个焦点元素（流程图的节点/步骤，爆炸图的部件）。不要给“所有重要节点”都上蓝色。

## 字体

| Role | Family | Size | Weight | 用途 |
|---|---|---|---|---|
| `title` | Instrument Serif + Noto Serif SC | 28px | 400 | 页面 H1 |
| `node-name` | Geist + Noto Sans SC | 12px | 600 | 节点名 |
| `part-name` | Geist + Noto Sans SC | 16px | 600 | 爆炸图部件名 |
| `sublabel` | Geist + Noto Sans SC | 12px | 400 | 中文说明（汉字不低于 12px） |
| `tool` | Geist Mono | 9px | 400 | 模型/向导/菜单等英文技术名 |
| `eyebrow` | Geist Mono | 7–8px | 500–600 | 角色标签、模块名 |
| `data-chip` | Geist Mono | 5px | 700 | 数据类型缩写 |
| `legend` | Geist + Noto Sans SC | 12px | 400/600 | 图例 |

汉字不使用 9px 以下的 mono 字体；技术名保持英文，中文说明用 sans 12px。

## 节点处理

| 类型 | Fill | Stroke | 说明 |
|---|---|---|---|
| 普通节点 | `#ffffff` | `ink @ 0.25` | 默认 |
| 焦点节点 | `#eef4ff` | `accent` 1.4 | 只给一个 |
| 外部来源 | `#eef1f5` | `ink @ 0.35` 虚线 `5,4` | 来自另一个模块的输入 |
| 角色标签 | `ink @ 0.12` / `accent @ 0.18` | 无 | 28×12，rx=2 |
| 泳道 tint | `#f3f4f6` | 无 | 只给奇数泳道 |

## 爆炸轴测（Exploded axonometric）

- 2:1 dimetric；用 `iso(x, y, z, ox, oy)` 投影，不手放坐标，不用 CSS 3D。
- 三块等尺寸板：战略在上、指标在中、操作在下；板厚 28，间距 100，尖角（r=0）。
- 面：顶面 `#fbfbfc`，左面 `#f2f3f5`，右面 `#e6e8ec`；轮廓 `ink` 1.2；顶面前沿 `ink @ 0.55` 0.8。
- 焦点板（指标层）：顶面 `#eef4ff`，左面 `#e3edfd`，右面 `#d5e3fb`；标签点/引线/副标用 `accent`。
- 顶面可放 2–6 个扁平的 inset 矩形，白底 + `ink @ 0.45` 细边；不要在上面写斜排文字。
- 右侧一列标签：部件名 16px 600，副标 12px；引线水平、不交叉；底部部件最后画。
- 极淡虚线贯穿上下板的左右极值，表示对齐；不画箭头、不加编号。

## 说明页结构

- 页头：标题 + 一句主张 + 一条版本/来源行 + 四个锚点。
- 三块 board：每块 eyebrow、标题、一句 caption、图；指标 board 内附一张指标特性表。
- 指标特性表：4 列（维度 / 类型 / 怎么工作 / 对流程的影响），1px `rule` 外框、`paper-2` 表头、无阴影；窄屏容器横向滚动。
- 页尾：三个交接点 pills（1px `rule`、6px 圆角、白底）+ 来源/日期。
- 正文最大宽度 70–74ch；图在容器内横向滚动；打印 A4 横向。

## 数据类型

| Code | Color | 含义 |
|---|---|---|
| `LS` | `#5f7350` | 清单 / 分配 / 待办 |
| `DB` | `#4e6b8a` | 指标数据 / 记录 |
| `TB` | `#8f6528` | 期间指标 / 汇总表 |
| `FL` | 未用 | 看板 / 报表（本组图末节点不画输出 chip） |

Chip 固定在节点底部：输入在左、输出在右。起点节点不画输入，终点节点不画输出。每个 chip 16×8，白字 5px。

## 连线

- 只允许正交折线：同泳道横线；跨泳道“先横后竖”，拐角 `r=8`。
- 箭头从节点右侧出，进入目标节点的左/上/下边；禁止对角线、禁止左侧进入。
- 同泳道节点水平间距 24px；跨泳道节点垂直间距 24px。
- 默认箭头 `muted` 1.0；模块交接 `accent` 1.4；外部输入虚线 `4,3`。
- 箭头标签如需添加，必须有不透明 `paper` 底 mask，且与线保持 6–10px 间距。本组图不使用箭头标签，靠 chip 和节点说明表达数据。

## 画布

- 4px 网格：节点 148×92，步宽 172，泳道高 116，左侧标签列 132，外边距 32。
- `min-width` 必须等于 SVG viewBox 宽度；外层 `.diagram-container` 单独横向滚动。
- 打印时释放滚动并把 `min-width` 归零，让整张图缩到纸上。
- 图例固定在底部横条，不浮在节点区。
