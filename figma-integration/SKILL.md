---
name: figma-integration
description: |
  与 Figma API 集成，用于提取设计信息、导出资源、生成 React + Tailwind CSS 代码。
  适用场景：
  (1) 获取 Figma 文件/Frame/节点结构和元数据
  (2) 导出设计稿为 PNG/SVG/PDF 图片
  (3) 提取设计 Token（颜色、字体、间距、阴影）
  (4) 将 Figma 设计转换为 React + Tailwind CSS 代码
  (5) 分析设计系统规范
  触发词: "Figma", "设计稿转代码", "提取颜色", "导出 Figma", "Figma API"
---

# Figma 集成

## 特性概览

| 特性 | 说明 |
|------|------|
| 🔍 获取 Figma 数据 | 通过 Figma 文件/节点链接提取设计信息 |
| 🧹 智能简化 | 自动简化复杂的 Figma API 响应，仅保留布局相关的关键信息 |
| 📉 减少 Token 消耗 | 过滤掉与代码生成无关的元数据，节省 AI 上下文窗口 |
| 🖼️ 图片资源下载 | 获取 Figma 文件中的图片填充和导出资源 |

## Token 检测规则

**在执行任何 Figma 操作前，按以下顺序检测 Token：**

1. 检查 skill 根目录下的 `.env` 文件是否存在
2. 如果存在，检查 `FIGMA_TOKEN` 值是否有效（非空且不是占位符 `your-figma-token-here`）
3. **Token 有效** → 直接执行操作，无需询问用户
4. **Token 无效或不存在** → 询问用户提供 Token，并保存到 `.env` 文件

```python
# Token 检测伪代码
env_file = SKILL_ROOT / ".env"
token = None

if env_file.exists():
    token = parse_env_file(env_file).get("FIGMA_TOKEN")

if token and token != "your-figma-token-here":
    # 直接执行操作
    proceed_with_figma_api(token)
else:
    # 询问用户
    token = ask_user("请提供 Figma API Token")
    save_to_env_file(token)
    proceed_with_figma_api(token)
```

## 从 Figma URL 解析参数

当用户提供 Figma 链接时，自动解析：

| URL 格式 | 提取方式 |
|----------|----------|
| `https://www.figma.com/file/{FILE_KEY}/...` | File Key = `{FILE_KEY}` |
| `https://www.figma.com/design/{FILE_KEY}/...` | File Key = `{FILE_KEY}` |
| `...?node-id=X-Y...` | Node ID = `X:Y`（将 `-` 替换为 `:`） |

**示例：**
```
URL: https://www.figma.com/design/Ij2pFs7EUo4y07dTQIIfRd/Untitled?node-id=395-3280
→ File Key: Ij2pFs7EUo4y07dTQIIfRd
→ Node ID: 395:3280
```

## 核心工作流

### 1. 获取设计信息（默认智能简化）

```bash
# 获取节点数据 - 自动简化，减少 Token 消耗
python scripts/figma_api.py fetch --file-key <FILE_KEY> --node-id <NODE_ID>

# 获取原始数据（不简化）
python scripts/figma_api.py fetch --file-key <FILE_KEY> --node-id <NODE_ID> --raw

# 保存到文件
python scripts/figma_api.py fetch --file-key <FILE_KEY> --node-id <NODE_ID> -o output.json
```

**智能简化特性：**
- 只保留布局相关的关键属性（尺寸、Auto Layout、填充、描边、圆角等）
- 颜色值自动转为 CSS 格式（`#ffffff` 或 `rgba()`）
- 过滤不可见元素和无用元数据
- 输出数据量通常减少 50-80%

**简化后的数据结构示例：**
```json
{
  "id": "395:3280",
  "name": "Left Panel",
  "type": "FRAME",
  "size": [240, 600],
  "layout": {
    "dir": "v",
    "p": [12, 0, 12, 0],
    "gap": 8
  },
  "bg": "#f2f3f5",
  "radius": 8,
  "children": [...]
}
```

**紧凑格式说明：**
| 简化键名 | 原始键名 | 说明 |
|----------|----------|------|
| `size` | `absoluteBoundingBox` | `[width, height]` 数组 |
| `layout.dir` | `layoutMode` | `"h"` 或 `"v"` |
| `layout.p` | `padding*` | 单值或 `[top, right, bottom, left]` |
| `layout.gap` | `itemSpacing` | 间距 |
| `bg` | `fills[0].color` | 背景色 |
| `radius` | `cornerRadius` | 圆角 |

### 2. 导出节点为图片

```bash
# 导出为 PNG（默认）
python scripts/figma_api.py export --file-key <FILE_KEY> --node-ids <NODE_IDS>

# 导出为 SVG，2x 缩放，并下载到本地
python scripts/figma_api.py export --file-key <FILE_KEY> --node-ids 123:456,789:012 \
    --format svg --scale 2 --download ./images
```

### 3. 提取设计 Token

```bash
python scripts/figma_api.py tokens --file-key <FILE_KEY> --output tokens.json
```

生成结构化 JSON，包含：
- 颜色（填充色、描边色）
- 字体样式（字体、大小、字重）
- 间距值（内边距、外边距、间隙）

### 4. 下载图片填充资源

```bash
# 列出所有图片资源
python scripts/figma_api.py images --file-key <FILE_KEY>

# 下载所有图片到指定目录
python scripts/figma_api.py images --file-key <FILE_KEY> --download ./assets
```

## 简化输出对比

| 属性类型 | 原始 API | 简化后 |
|----------|----------|--------|
| 颜色 | `{ "r": 0.95, "g": 0.95, "b": 0.96, "a": 1 }` | `"#f2f3f5"` |
| 尺寸 | `absoluteBoundingBox: { x, y, width, height }` | `size: { width, height }` |
| Auto Layout | 多个分散属性 | 整合为 `layout` 对象 |
| 填充 | 完整 fill 对象 | 简化为 `type` + `color` |
| 不可见元素 | 包含 | 自动过滤 |
| 组件元数据 | 完整继承链 | 仅保留 `componentId` |

## 生成 React + Tailwind 代码

参考 [references/code-generation.md](references/code-generation.md)：
- 节点到组件的映射模式
- 布局转换（Auto Layout → Flexbox）
- 样式到 Tailwind class 的映射
- 组件组合策略

## 参考文档

| 文档 | 说明 |
|------|------|
| [figma-api.md](references/figma-api.md) | Figma REST API 完整文档（认证、端点、响应格式、速率限制） |
| [code-generation.md](references/code-generation.md) | Figma → React + Tailwind 代码生成指南 |
| [design-tokens.md](references/design-tokens.md) | 设计 Token 提取与转换（颜色、字体、间距、Tailwind 配置生成） |

## 目录结构

```
figma-integration/
├── SKILL.md              # 本文件
├── .env.example          # Token 配置模板
├── .env                  # 实际 Token（gitignore）
├── scripts/
│   └── figma_api.py      # CLI 工具（fetch/export/tokens/images）
└── references/
    ├── figma-api.md      # API 文档
    ├── code-generation.md # 代码生成指南
    └── design-tokens.md  # Token 参考
```

---

**Any unneeded directories can be deleted.** Not every skill requires all three types of resources.