# Figma 转 React + Tailwind 代码生成指南

## 目录

1. [节点到组件映射](#节点到组件映射)
2. [布局转换](#布局转换)
3. [样式转 Tailwind](#样式转-tailwind)
4. [组件组合](#组件组合)
5. [代码示例](#代码示例)

---

## 节点到组件映射

| Figma 节点 | React 元素 | 备注 |
|------------|------------|------|
| FRAME | `<div>` | 添加布局类 |
| GROUP | `<div>` | 分组元素的包装器 |
| TEXT | `<p>`、`<span>`、`<h1>`-`<h6>` | 根据语义选择 |
| RECTANGLE | `<div>` | 添加圆角、背景 |
| ELLIPSE | `<div>` | 使用 `rounded-full` |
| VECTOR/IMAGE | `<img>` 或 `<svg>` | 导出为资源 |
| COMPONENT | React 组件 | 提取为可复用组件 |
| INSTANCE | 组件调用 | 传递变体 props |

---

## 布局转换

### 自动布局 → Flexbox

| Figma 属性 | Tailwind 类 |
|------------|-------------|
| `layoutMode: HORIZONTAL` | `flex flex-row` |
| `layoutMode: VERTICAL` | `flex flex-col` |
| `itemSpacing: 8` | `gap-2` |
| `itemSpacing: 16` | `gap-4` |
| `paddingLeft/Right: 16` | `px-4` |
| `paddingTop/Bottom: 8` | `py-2` |

### 主轴对齐

| Figma | Tailwind |
|-------|----------|
| `primaryAxisAlignItems: MIN` | `justify-start` |
| `primaryAxisAlignItems: CENTER` | `justify-center` |
| `primaryAxisAlignItems: MAX` | `justify-end` |
| `primaryAxisAlignItems: SPACE_BETWEEN` | `justify-between` |

### 交叉轴对齐

| Figma | Tailwind |
|-------|----------|
| `counterAxisAlignItems: MIN` | `items-start` |
| `counterAxisAlignItems: CENTER` | `items-center` |
| `counterAxisAlignItems: MAX` | `items-end` |

### 尺寸

| Figma 属性 | Tailwind |
|------------|----------|
| 固定宽度 200px | `w-[200px]` |
| 填充容器（水平） | `flex-1` 或 `w-full` |
| 适应内容 | `w-fit` |
| 固定高度 100px | `h-[100px]` |

---

## 样式转 Tailwind

### 颜色

将 Figma RGBA 转换为 Tailwind：

```javascript
// Figma: { r: 0.2, g: 0.4, b: 0.8, a: 1 }
// → #3366cc → 最接近: blue-600

// 常用映射:
// #000000 → black
// #ffffff → white  
// #ef4444 → red-500
// #3b82f6 → blue-500
// #22c55e → green-500
// #f59e0b → amber-500
// #6b7280 → gray-500
```

对于精确颜色，使用任意值：`bg-[#3366cc]`

### 文字排版

| Figma 属性 | Tailwind |
|------------|----------|
| fontSize: 12 | `text-xs` |
| fontSize: 14 | `text-sm` |
| fontSize: 16 | `text-base` |
| fontSize: 18 | `text-lg` |
| fontSize: 20 | `text-xl` |
| fontSize: 24 | `text-2xl` |
| fontWeight: 400 | `font-normal` |
| fontWeight: 500 | `font-medium` |
| fontWeight: 600 | `font-semibold` |
| fontWeight: 700 | `font-bold` |
| lineHeight: 1.5 | `leading-normal` |
| textAlign: CENTER | `text-center` |

### 圆角

| Figma cornerRadius | Tailwind |
|--------------------|----------|
| 0 | `rounded-none` |
| 2 | `rounded-sm` |
| 4 | `rounded` |
| 6 | `rounded-md` |
| 8 | `rounded-lg` |
| 12 | `rounded-xl` |
| 16 | `rounded-2xl` |
| 9999（药丸形） | `rounded-full` |

### 阴影（外阴影）

| Figma 效果 | Tailwind |
|------------|----------|
| blur: 4, y: 2 | `shadow-sm` |
| blur: 6, y: 4 | `shadow` |
| blur: 15, y: 10 | `shadow-lg` |
| blur: 25, y: 25 | `shadow-xl` |

自定义阴影：`shadow-[0_4px_6px_rgba(0,0,0,0.1)]`

### 透明度

| Figma opacity | Tailwind |
|---------------|----------|
| 0 | `opacity-0` |
| 0.25 | `opacity-25` |
| 0.5 | `opacity-50` |
| 0.75 | `opacity-75` |
| 1 | `opacity-100` |

---

## 组件组合

### 提取可复用组件

**何时提取：**
- 节点是 Figma COMPONENT
- 模式重复 3 次以上
- 有变体（不同状态/尺寸）

**命名约定：**
- Figma: "Button/Primary/Large"
- React: `<Button variant="primary" size="lg" />`

### 从变体生成 Props

```tsx
// Figma 组件的变体:
// - Type: Primary, Secondary, Ghost
// - Size: Small, Medium, Large
// - State: Default, Hover, Disabled

interface ButtonProps {
  variant?: 'primary' | 'secondary' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  disabled?: boolean;
  children: React.ReactNode;
}

const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  size = 'md',
  disabled = false,
  children,
}) => {
  const baseClasses = 'inline-flex items-center justify-center font-medium rounded-lg';
  
  const variantClasses = {
    primary: 'bg-blue-500 text-white hover:bg-blue-600',
    secondary: 'bg-gray-100 text-gray-900 hover:bg-gray-200',
    ghost: 'bg-transparent text-gray-700 hover:bg-gray-100',
  };
  
  const sizeClasses = {
    sm: 'px-3 py-1.5 text-sm',
    md: 'px-4 py-2 text-base',
    lg: 'px-6 py-3 text-lg',
  };
  
  return (
    <button
      className={`${baseClasses} ${variantClasses[variant]} ${sizeClasses[size]} ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
      disabled={disabled}
    >
      {children}
    </button>
  );
};
```

---

## 代码示例

### 卡片组件

**Figma 结构：**
```
Frame "Card"（自动布局：垂直, padding: 16, gap: 12, cornerRadius: 8）
├── Frame "Header"（自动布局：水平, gap: 8）
│   ├── Image "Avatar"（48x48, cornerRadius: 24）
│   └── Frame "Info"（自动布局：垂直, gap: 4）
│       ├── Text "Name"（16px, semibold）
│       └── Text "Date"（14px, 灰色）
├── Text "Content"（14px）
└── Frame "Actions"（自动布局：水平, gap: 8）
    ├── Button "Like"
    └── Button "Share"
```

**React + Tailwind：**
```tsx
interface CardProps {
  avatarUrl: string;
  name: string;
  date: string;
  content: string;
}

const Card: React.FC<CardProps> = ({ avatarUrl, name, date, content }) => {
  return (
    <div className="flex flex-col gap-3 p-4 bg-white rounded-lg shadow">
      {/* 头部 */}
      <div className="flex items-center gap-2">
        <img 
          src={avatarUrl} 
          alt={name}
          className="w-12 h-12 rounded-full object-cover"
        />
        <div className="flex flex-col gap-1">
          <span className="text-base font-semibold text-gray-900">{name}</span>
          <span className="text-sm text-gray-500">{date}</span>
        </div>
      </div>
      
      {/* 内容 */}
      <p className="text-sm text-gray-700">{content}</p>
      
      {/* 操作按钮 */}
      <div className="flex gap-2">
        <button className="px-3 py-1.5 text-sm font-medium text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200">
          点赞
        </button>
        <button className="px-3 py-1.5 text-sm font-medium text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200">
          分享
        </button>
      </div>
    </div>
  );
};
```

### 导航栏

**Figma 结构：**
```
Frame "Navbar"（自动布局：水平, justify: SPACE_BETWEEN, padding: 16 24）
├── Frame "Logo" 
├── Frame "Links"（自动布局：水平, gap: 24）
│   ├── Text "首页"
│   ├── Text "关于"
│   └── Text "联系"
└── Button "登录"
```

**React + Tailwind：**
```tsx
const Navbar: React.FC = () => {
  return (
    <nav className="flex items-center justify-between px-6 py-4 bg-white border-b">
      <div className="text-xl font-bold">Logo</div>
      
      <div className="flex items-center gap-6">
        <a href="#" className="text-gray-700 hover:text-gray-900">首页</a>
        <a href="#" className="text-gray-700 hover:text-gray-900">关于</a>
        <a href="#" className="text-gray-700 hover:text-gray-900">联系</a>
      </div>
      
      <button className="px-4 py-2 text-white bg-blue-500 rounded-lg hover:bg-blue-600">
        登录
      </button>
    </nav>
  );
};
```