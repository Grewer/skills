# 设计 Token 参考文档

## 目录

1. [颜色 Token](#颜色-token)
2. [文字排版 Token](#文字排版-token)
3. [间距 Token](#间距-token)
4. [效果 Token](#效果-token)
5. [Tailwind 配置生成](#tailwind-配置生成)

---

## 颜色 Token

### Figma 到 Hex 转换

```javascript
// Figma 存储颜色为 RGBA 浮点数（0-1）
function figmaToHex(color) {
  const r = Math.round(color.r * 255);
  const g = Math.round(color.g * 255);
  const b = Math.round(color.b * 255);
  return `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`;
}

// 带透明度
function figmaToRgba(color) {
  const r = Math.round(color.r * 255);
  const g = Math.round(color.g * 255);
  const b = Math.round(color.b * 255);
  return `rgba(${r}, ${g}, ${b}, ${color.a.toFixed(2)})`;
}
```

### 命名约定

按语义分组颜色：

```json
{
  "colors": {
    "primary": {
      "50": "#eff6ff",
      "100": "#dbeafe",
      "500": "#3b82f6",
      "600": "#2563eb",
      "900": "#1e3a8a"
    },
    "gray": {
      "50": "#f9fafb",
      "100": "#f3f4f6",
      "500": "#6b7280",
      "900": "#111827"
    },
    "success": "#22c55e",
    "warning": "#f59e0b",
    "error": "#ef4444"
  }
}
```

---

## 文字排版 Token

### 字号比例

| Token | 大小 (px) | Tailwind |
|-------|-----------|----------|
| `text-xs` | 12 | `text-xs` |
| `text-sm` | 14 | `text-sm` |
| `text-base` | 16 | `text-base` |
| `text-lg` | 18 | `text-lg` |
| `text-xl` | 20 | `text-xl` |
| `text-2xl` | 24 | `text-2xl` |
| `text-3xl` | 30 | `text-3xl` |
| `text-4xl` | 36 | `text-4xl` |

### 字重比例

| Token | 字重 | Tailwind |
|-------|------|----------|
| `font-light` | 300 | `font-light` |
| `font-normal` | 400 | `font-normal` |
| `font-medium` | 500 | `font-medium` |
| `font-semibold` | 600 | `font-semibold` |
| `font-bold` | 700 | `font-bold` |

### 行高

| Figma lineHeightPx / fontSize | Tailwind |
|-------------------------------|----------|
| 1.0 | `leading-none` |
| 1.25 | `leading-tight` |
| 1.375 | `leading-snug` |
| 1.5 | `leading-normal` |
| 1.625 | `leading-relaxed` |
| 2.0 | `leading-loose` |

### 文字排版 Token 结构

```json
{
  "typography": {
    "heading-1": {
      "fontFamily": "Inter",
      "fontSize": 32,
      "fontWeight": 700,
      "lineHeight": 1.25,
      "letterSpacing": -0.5
    },
    "heading-2": {
      "fontFamily": "Inter",
      "fontSize": 24,
      "fontWeight": 600,
      "lineHeight": 1.3
    },
    "body": {
      "fontFamily": "Inter",
      "fontSize": 16,
      "fontWeight": 400,
      "lineHeight": 1.5
    },
    "caption": {
      "fontFamily": "Inter",
      "fontSize": 12,
      "fontWeight": 400,
      "lineHeight": 1.4
    }
  }
}
```

---

## 间距 Token

### 基于 4 的比例（推荐）

| Token | 值 (px) | Tailwind |
|-------|---------|----------|
| `spacing-0` | 0 | `0` |
| `spacing-1` | 4 | `1` |
| `spacing-2` | 8 | `2` |
| `spacing-3` | 12 | `3` |
| `spacing-4` | 16 | `4` |
| `spacing-5` | 20 | `5` |
| `spacing-6` | 24 | `6` |
| `spacing-8` | 32 | `8` |
| `spacing-10` | 40 | `10` |
| `spacing-12` | 48 | `12` |
| `spacing-16` | 64 | `16` |

### 从 Figma 提取间距

```javascript
// 提取所有唯一的间距值
function extractSpacing(node, spacing = new Set()) {
  // 内边距
  ['paddingLeft', 'paddingRight', 'paddingTop', 'paddingBottom'].forEach(prop => {
    if (node[prop] > 0) spacing.add(Math.round(node[prop]));
  });
  
  // 间隙
  if (node.itemSpacing > 0) spacing.add(Math.round(node.itemSpacing));
  
  // 绝对定位
  if (node.x) spacing.add(Math.round(node.x));
  if (node.y) spacing.add(Math.round(node.y));
  
  // 递归处理子节点
  (node.children || []).forEach(child => extractSpacing(child, spacing));
  
  return spacing;
}
```

---

## 效果 Token

### 阴影 Token

```json
{
  "shadows": {
    "sm": "0 1px 2px 0 rgba(0, 0, 0, 0.05)",
    "base": "0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px -1px rgba(0, 0, 0, 0.1)",
    "md": "0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -2px rgba(0, 0, 0, 0.1)",
    "lg": "0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1)",
    "xl": "0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.1)"
  }
}
```

### Figma 到 CSS 阴影

```javascript
function figmaShadowToCss(effect) {
  const { offset, radius, color } = effect;
  const r = Math.round(color.r * 255);
  const g = Math.round(color.g * 255);
  const b = Math.round(color.b * 255);
  const a = color.a.toFixed(2);
  
  return `${offset.x}px ${offset.y}px ${radius}px rgba(${r}, ${g}, ${b}, ${a})`;
}
```

### 圆角 Token

```json
{
  "borderRadius": {
    "none": "0px",
    "sm": "2px",
    "base": "4px",
    "md": "6px",
    "lg": "8px",
    "xl": "12px",
    "2xl": "16px",
    "full": "9999px"
  }
}
```

---

## Tailwind 配置生成

### 完整 Token 到配置

```javascript
// 生成 tailwind.config.js 的 extend 部分
function generateTailwindConfig(tokens) {
  return {
    theme: {
      extend: {
        colors: tokens.colors,
        fontFamily: {
          sans: [tokens.typography.body?.fontFamily || 'Inter', 'sans-serif'],
        },
        fontSize: Object.fromEntries(
          Object.entries(tokens.typography).map(([key, val]) => [
            key,
            [`${val.fontSize}px`, { lineHeight: String(val.lineHeight) }]
          ])
        ),
        spacing: Object.fromEntries(
          tokens.spacing.map(val => [val, `${val}px`])
        ),
        boxShadow: tokens.shadows,
        borderRadius: tokens.borderRadius,
      }
    }
  };
}
```

### 输出示例

```javascript
// tailwind.config.js
module.exports = {
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#eff6ff',
          100: '#dbeafe',
          500: '#3b82f6',
          600: '#2563eb',
          900: '#1e3a8a',
        },
        gray: {
          50: '#f9fafb',
          100: '#f3f4f6',
          500: '#6b7280',
          900: '#111827',
        },
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
      },
      boxShadow: {
        'card': '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
        'modal': '0 20px 25px -5px rgba(0, 0, 0, 0.15)',
      },
    },
  },
};
```
