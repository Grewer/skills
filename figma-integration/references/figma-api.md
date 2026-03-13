# Figma API 参考文档

## 目录

1. [认证](#认证)
2. [文件接口](#文件接口)
3. [图片接口](#图片接口)
4. [节点类型](#节点类型)
5. [常用属性](#常用属性)
6. [速率限制](#速率限制)

---

## 认证

所有请求需要携带 `X-Figma-Token` 请求头：

```http
GET /v1/files/:file_key
X-Figma-Token: your-personal-access-token
```

### 获取 Token

1. 打开 Figma → 设置（头像菜单）→ 账户
2. 滚动到「个人访问令牌」
3. 点击「创建新令牌」
4. 复制并安全存储

---

## 文件接口

### GET /v1/files/:file_key

获取完整文件数据，包括文档树。

**参数：**
- `ids`（可选）：逗号分隔的节点 ID，用于获取特定节点
- `depth`（可选）：正整数，限制树的深度
- `geometry`（可选）：设为 `paths` 可包含矢量数据
- `plugin_data`（可选）：逗号分隔的插件 ID

**响应示例：**
```json
{
  "name": "文件名",
  "lastModified": "2024-01-15T10:30:00Z",
  "thumbnailUrl": "https://...",
  "version": "123456789",
  "document": {
    "id": "0:0",
    "name": "Document",
    "type": "DOCUMENT",
    "children": [...]
  },
  "components": {...},
  "styles": {...}
}
```

### GET /v1/files/:file_key/nodes

获取特定节点的完整渲染信息。

**参数：**
- `ids`（必填）：逗号分隔的节点 ID

### GET /v1/files/:file_key/styles

获取所有已发布的样式。

**响应示例：**
```json
{
  "meta": {
    "styles": [
      {
        "key": "abc123",
        "name": "Primary/Blue",
        "style_type": "FILL",
        "description": "主品牌色"
      }
    ]
  }
}
```

---

## 图片接口

### GET /v1/images/:file_key

将节点渲染为图片。

**参数：**
- `ids`（必填）：逗号分隔的节点 ID
- `scale`（可选）：0.01 到 4，默认 1
- `format`（可选）：`jpg`、`png`、`svg`、`pdf`
- `svg_include_id`（可选）：在 SVG 中包含节点 ID
- `svg_simplify_stroke`（可选）：简化 SVG 描边
- `use_absolute_bounds`（可选）：使用完整尺寸

**响应示例：**
```json
{
  "images": {
    "1:2": "https://figma-image-url...",
    "3:4": "https://figma-image-url..."
  }
}
```

**注意：** 图片 URL 会在 14 天后过期。

---

## 节点类型

| 类型 | 说明 |
|------|------|
| `DOCUMENT` | 根节点 |
| `CANVAS` | 页面/画布 |
| `FRAME` | 框架容器 |
| `GROUP` | 分组元素 |
| `COMPONENT` | 可复用组件 |
| `INSTANCE` | 组件实例 |
| `RECTANGLE` | 矩形 |
| `ELLIPSE` | 椭圆/圆形 |
| `LINE` | 线条 |
| `TEXT` | 文本元素 |
| `VECTOR` | 矢量路径 |
| `BOOLEAN_OPERATION` | 布尔运算形状 |

---

## 常用属性

### 布局（自动布局）

```json
{
  "layoutMode": "HORIZONTAL" | "VERTICAL",
  "primaryAxisSizingMode": "FIXED" | "AUTO",
  "counterAxisSizingMode": "FIXED" | "AUTO",
  "primaryAxisAlignItems": "MIN" | "CENTER" | "MAX" | "SPACE_BETWEEN",
  "counterAxisAlignItems": "MIN" | "CENTER" | "MAX",
  "paddingLeft": 16,
  "paddingRight": 16,
  "paddingTop": 8,
  "paddingBottom": 8,
  "itemSpacing": 12
}
```

### 填充

```json
{
  "fills": [
    {
      "type": "SOLID",
      "visible": true,
      "opacity": 1,
      "color": { "r": 0.2, "g": 0.4, "b": 0.8, "a": 1 }
    }
  ]
}
```

**填充类型：** `SOLID`（纯色）、`GRADIENT_LINEAR`（线性渐变）、`GRADIENT_RADIAL`（径向渐变）、`GRADIENT_ANGULAR`（角度渐变）、`GRADIENT_DIAMOND`（菱形渐变）、`IMAGE`（图片）

### 描边

```json
{
  "strokes": [...],
  "strokeWeight": 2,
  "strokeAlign": "INSIDE" | "CENTER" | "OUTSIDE"
}
```

**描边对齐：**
- `INSIDE`：内描边
- `CENTER`：居中描边
- `OUTSIDE`：外描边

### 效果

```json
{
  "effects": [
    {
      "type": "DROP_SHADOW",
      "visible": true,
      "radius": 4,
      "offset": { "x": 0, "y": 2 },
      "color": { "r": 0, "g": 0, "b": 0, "a": 0.25 }
    }
  ]
}
```

**效果类型：**
- `INNER_SHADOW`：内阴影
- `DROP_SHADOW`：外阴影
- `LAYER_BLUR`：图层模糊
- `BACKGROUND_BLUR`：背景模糊

### 文字样式（Text 节点）

```json
{
  "style": {
    "fontFamily": "Inter",
    "fontWeight": 500,
    "fontSize": 16,
    "lineHeightPx": 24,
    "letterSpacing": 0,
    "textAlignHorizontal": "LEFT" | "CENTER" | "RIGHT" | "JUSTIFIED",
    "textAlignVertical": "TOP" | "CENTER" | "BOTTOM"
  }
}
```

### 约束

```json
{
  "constraints": {
    "horizontal": "LEFT" | "RIGHT" | "CENTER" | "SCALE" | "LEFT_RIGHT",
    "vertical": "TOP" | "BOTTOM" | "CENTER" | "SCALE" | "TOP_BOTTOM"
  }
}
```

**水平约束：**
- `LEFT`：左对齐
- `RIGHT`：右对齐
- `CENTER`：水平居中
- `SCALE`：缩放
- `LEFT_RIGHT`：左右拉伸

**垂直约束：**
- `TOP`：顶部对齐
- `BOTTOM`：底部对齐
- `CENTER`：垂直居中
- `SCALE`：缩放
- `TOP_BOTTOM`：上下拉伸

---

## 速率限制

- **标准版：** 每分钟 50 次请求
- **企业版：** 更高配额
- **建议：**
  - 尽可能缓存响应结果
  - 使用 `ids` 参数仅获取需要的节点
  - 批量导出图片（每次请求最多 100 个节点 ID）
