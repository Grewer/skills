#!/usr/bin/env python3
"""
Figma API 客户端 - 获取设计数据、导出资源、提取设计 Token

特性:
    - 智能简化: 自动过滤无关属性，仅保留布局相关的关键信息
    - 减少 Token 消耗: 输出精简 JSON，节省 AI 上下文窗口
    - 图片资源下载: 支持下载图片填充和导出资源

用法:
    # 获取节点数据（默认简化输出）
    python figma_api.py fetch --file-key <FILE_KEY> [--node-id <NODE_ID>] [--raw]
    
    # 导出节点为图片
    python figma_api.py export --file-key <FILE_KEY> --node-ids <IDS> [--format png|svg|pdf] [--scale 1-4] [--download <DIR>]
    
    # 提取设计 Token
    python figma_api.py tokens --file-key <FILE_KEY> [--output <FILE>]
    
    # 下载图片资源（图片填充）
    python figma_api.py images --file-key <FILE_KEY> [--node-id <NODE_ID>] --download <DIR>

Token 配置:
    1. 优先从 skill 根目录的 .env 文件读取 FIGMA_TOKEN
    2. 其次从环境变量 FIGMA_TOKEN 读取
"""

import argparse
import json
import os
from pathlib import Path
import sys
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional, Set, Tuple

BASE_URL = "https://api.figma.com/v1"

# 获取 skill 根目录（脚本所在目录的上级）
SKILL_ROOT = Path(__file__).parent.parent

# ============================================================================
# 布局相关的关键属性（用于智能简化）
# ============================================================================
LAYOUT_KEYS = {
    # 基础信息
    "id", "name", "type",
    # 尺寸与位置
    "absoluteBoundingBox", "relativeTransform",
    "size", "minWidth", "maxWidth", "minHeight", "maxHeight",
    # Auto Layout
    "layoutMode", "layoutWrap", "primaryAxisSizingMode", "counterAxisSizingMode",
    "primaryAxisAlignItems", "counterAxisAlignItems",
    "paddingLeft", "paddingRight", "paddingTop", "paddingBottom",
    "itemSpacing", "counterAxisSpacing",
    "layoutGrow", "layoutAlign", "layoutPositioning",
    # 约束
    "constraints",
    # 样式（简化版）
    "fills", "strokes", "strokeWeight", "strokeAlign",
    "cornerRadius", "rectangleCornerRadii",
    "opacity", "visible",
    "blendMode", "effects",
    # 文本
    "characters", "style", "textAutoResize", "textAlignHorizontal", "textAlignVertical",
    # 子节点
    "children",
    # 组件相关
    "componentId", "componentProperties",
}

# 需要递归处理的节点类型
CONTAINER_TYPES = {"FRAME", "GROUP", "COMPONENT", "COMPONENT_SET", "INSTANCE", "SECTION"}


# ============================================================================
# Token 获取
# ============================================================================
def load_env_file() -> Dict[str, str]:
    """从 .env 文件加载环境变量"""
    env_file = SKILL_ROOT / ".env"
    env_vars = {}
    
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, _, value = line.partition("=")
                    env_vars[key.strip()] = value.strip()
    
    return env_vars


def get_token() -> str:
    """获取 Figma API Token（优先从 .env 文件，其次从环境变量）"""
    env_vars = load_env_file()
    token = env_vars.get("FIGMA_TOKEN")
    
    if not token or token == "your-figma-token-here":
        token = os.environ.get("FIGMA_TOKEN")
    
    if not token:
        print("错误: 未找到 FIGMA_TOKEN", file=sys.stderr)
        print(f"请配置 Token：复制 {SKILL_ROOT}/.env.example 为 .env 并填写 Token", file=sys.stderr)
        sys.exit(1)
    
    return token


# ============================================================================
# API 请求
# ============================================================================
def api_request(endpoint: str, token: str) -> Dict[str, Any]:
    """Make authenticated GET request to Figma API."""
    url = f"{BASE_URL}/{endpoint}"
    req = urllib.request.Request(url, headers={"X-Figma-Token": token})
    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        error_body = e.read().decode() if e.fp else ""
        print(f"API Error {e.code}: {error_body}", file=sys.stderr)
        sys.exit(1)


def download_file(url: str, filepath: Path) -> bool:
    """下载文件到指定路径"""
    try:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, str(filepath))
        return True
    except Exception as e:
        print(f"下载失败 {filepath.name}: {e}", file=sys.stderr)
        return False


# ============================================================================
# 智能简化：过滤无关属性
# ============================================================================
def simplify_color(color: Dict[str, Any]) -> str:
    """将 Figma 颜色对象转为 CSS 颜色字符串"""
    r = int(color.get("r", 0) * 255)
    g = int(color.get("g", 0) * 255)
    b = int(color.get("b", 0) * 255)
    a = color.get("a", 1)
    if a == 1:
        return f"#{r:02x}{g:02x}{b:02x}"
    return f"rgba({r}, {g}, {b}, {a:.2f})"


def simplify_fill(fill: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """简化填充信息"""
    if not fill.get("visible", True):
        return None
    
    fill_type = fill.get("type")
    
    if fill_type == "SOLID":
        return {
            "type": "solid",
            "color": simplify_color(fill.get("color", {})),
            "opacity": fill.get("opacity", 1),
        }
    elif fill_type == "IMAGE":
        return {
            "type": "image",
            "imageRef": fill.get("imageRef"),
            "scaleMode": fill.get("scaleMode", "FILL"),
        }
    elif fill_type in ("GRADIENT_LINEAR", "GRADIENT_RADIAL", "GRADIENT_ANGULAR", "GRADIENT_DIAMOND"):
        return {
            "type": fill_type.lower(),
            "gradientStops": [
                {"color": simplify_color(stop.get("color", {})), "position": stop.get("position")}
                for stop in fill.get("gradientStops", [])
            ],
        }
    return None


def simplify_effect(effect: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """简化效果信息"""
    if not effect.get("visible", True):
        return None
    
    effect_type = effect.get("type")
    
    if effect_type in ("DROP_SHADOW", "INNER_SHADOW"):
        return {
            "type": "shadow" if effect_type == "DROP_SHADOW" else "innerShadow",
            "color": simplify_color(effect.get("color", {})),
            "offset": effect.get("offset"),
            "radius": effect.get("radius"),
            "spread": effect.get("spread", 0),
        }
    elif effect_type == "LAYER_BLUR":
        return {"type": "blur", "radius": effect.get("radius")}
    
    return None


def simplify_text_style(style: Dict[str, Any]) -> Dict[str, Any]:
    """简化文本样式"""
    return {
        "fontFamily": style.get("fontFamily"),
        "fontSize": style.get("fontSize"),
        "fontWeight": style.get("fontWeight"),
        "lineHeight": style.get("lineHeightPx") or style.get("lineHeightPercentFontSize"),
        "letterSpacing": style.get("letterSpacing"),
        "textAlign": style.get("textAlignHorizontal", "LEFT").lower(),
    }


def simplify_bounding_box(box: Dict[str, Any]) -> Dict[str, Any]:
    """简化边界框，只保留宽高"""
    return {
        "width": round(box.get("width", 0), 1),
        "height": round(box.get("height", 0), 1),
    }


def simplify_node(node: Dict[str, Any], depth: int = 0, max_depth: int = 10) -> Optional[Dict[str, Any]]:
    """
    递归简化节点，只保留布局相关的关键信息
    
    Args:
        node: Figma 节点数据
        depth: 当前递归深度
        max_depth: 最大递归深度（防止过深嵌套）
    """
    # 跳过不可见节点
    if node.get("visible") is False:
        return None
    
    node_type = node.get("type", "")
    
    # 跳过某些不重要的节点类型
    if node_type in ("BOOLEAN_OPERATION", "SLICE"):
        return None
    
    result = {}
    
    # 基础信息 - 使用紧凑格式
    result["id"] = node.get("id")
    result["name"] = node.get("name")
    result["type"] = node_type
    
    # 尺寸信息 - 只保留宽高，使用紧凑数组格式
    if "absoluteBoundingBox" in node:
        box = node["absoluteBoundingBox"]
        w = round(box.get("width", 0))
        h = round(box.get("height", 0))
        result["size"] = [w, h]  # [width, height] 比对象更紧凑
    
    # Auto Layout 信息 - 使用紧凑格式
    if node.get("layoutMode"):
        # 使用简短的键名
        layout = {
            "dir": "h" if node["layoutMode"] == "HORIZONTAL" else "v",
        }
        # 只在非零时添加 padding
        pt = node.get("paddingTop", 0)
        pr = node.get("paddingRight", 0)
        pb = node.get("paddingBottom", 0)
        pl = node.get("paddingLeft", 0)
        if pt or pr or pb or pl:
            # 如果四边相同，用单值；否则用数组 [top, right, bottom, left]
            if pt == pr == pb == pl:
                layout["p"] = pt
            else:
                layout["p"] = [pt, pr, pb, pl]
        
        gap = node.get("itemSpacing", 0)
        if gap:
            layout["gap"] = gap
        
        # 只在非默认值时添加对齐
        main_align = node.get("primaryAxisAlignItems", "MIN")
        cross_align = node.get("counterAxisAlignItems", "MIN")
        if main_align != "MIN":
            layout["main"] = main_align
        if cross_align != "MIN":
            layout["cross"] = cross_align
        
        result["layout"] = layout
    
    # 样式 - 只保留第一个可见填充的颜色
    fills = node.get("fills", [])
    if fills:
        for fill in fills:
            if fill.get("visible", True) and fill.get("type") == "SOLID":
                result["bg"] = simplify_color(fill.get("color", {}))
                break
            elif fill.get("visible", True) and fill.get("type") == "IMAGE":
                result["bgImage"] = fill.get("imageRef")
                break
    
    # 描边 - 简化为单个值
    strokes = node.get("strokes", [])
    stroke_weight = node.get("strokeWeight")
    if strokes and stroke_weight:
        for stroke in strokes:
            if stroke.get("visible", True) and stroke.get("type") == "SOLID":
                color = simplify_color(stroke.get("color", {}))
                result["border"] = f"{stroke_weight}px {color}"
                break
    
    # 圆角 - 简化
    corner_radius = node.get("cornerRadius")
    if corner_radius:
        result["radius"] = corner_radius
    elif node.get("rectangleCornerRadii"):
        radii = node["rectangleCornerRadii"]
        # 如果四角相同，用单值
        if len(set(radii)) == 1:
            result["radius"] = radii[0]
        else:
            result["radius"] = radii
    
    # 阴影 - 只保留第一个
    effects = node.get("effects", [])
    for effect in effects:
        if effect.get("visible", True) and effect.get("type") == "DROP_SHADOW":
            offset = effect.get("offset", {})
            result["shadow"] = {
                "x": offset.get("x", 0),
                "y": offset.get("y", 0),
                "blur": effect.get("radius", 0),
                "color": simplify_color(effect.get("color", {})),
            }
            break
    
    # 透明度
    opacity = node.get("opacity")
    if opacity is not None and opacity != 1:
        result["opacity"] = round(opacity, 2)
    
    # 文本特有属性
    if node_type == "TEXT":
        text = node.get("characters", "")
        result["text"] = text
        style = node.get("style", {})
        if style:
            # 紧凑的文本样式
            ts = {}
            if style.get("fontSize"):
                ts["size"] = style["fontSize"]
            if style.get("fontWeight"):
                ts["weight"] = style["fontWeight"]
            if style.get("textAlignHorizontal") and style["textAlignHorizontal"] != "LEFT":
                ts["align"] = style["textAlignHorizontal"].lower()
            if ts:
                result["style"] = ts
    
    # 递归处理子节点
    children = node.get("children", [])
    if children and depth < max_depth:
        simplified_children = []
        for child in children:
            simplified = simplify_node(child, depth + 1, max_depth)
            if simplified:
                simplified_children.append(simplified)
        if simplified_children:
            result["children"] = simplified_children
    
    return result


# ============================================================================
# 图片资源提取
# ============================================================================
def extract_image_refs(node: Dict[str, Any], refs: Set[str]) -> None:
    """递归提取所有图片引用（imageRef）"""
    for fill in node.get("fills", []):
        if fill.get("type") == "IMAGE" and fill.get("imageRef"):
            refs.add(fill["imageRef"])
    
    for child in node.get("children", []):
        extract_image_refs(child, refs)


def fetch_image_fills(file_key: str, node_id: Optional[str] = None) -> Tuple[Dict[str, Any], Set[str]]:
    """获取文件数据并提取图片引用"""
    data = fetch_file(file_key, node_id, raw=True)
    refs = set()  # type: Set[str]
    
    document = data.get("document", {})
    if node_id:
        # 如果指定了 node_id，从 nodes 中获取
        nodes = data.get("nodes", {})
        for nid, node_data in nodes.items():
            if node_data and node_data.get("document"):
                extract_image_refs(node_data["document"], refs)
    else:
        extract_image_refs(document, refs)
    
    return data, refs


# ============================================================================
# 命令实现
# ============================================================================
def fetch_file(file_key: str, node_id: Optional[str] = None, raw: bool = False) -> Dict[str, Any]:
    """Fetch Figma file or specific node."""
    token = get_token()
    endpoint = f"files/{file_key}"
    if node_id:
        endpoint += f"?ids={node_id}"
    data = api_request(endpoint, token)
    return data


def fetch_images(file_key: str, node_ids: List[str], fmt: str = "png", scale: int = 1) -> Dict[str, Any]:
    """Get image URLs for specified nodes."""
    token = get_token()
    ids = ",".join(node_ids)
    endpoint = f"images/{file_key}?ids={ids}&format={fmt}&scale={scale}"
    return api_request(endpoint, token)


def fetch_image_fills_urls(file_key: str) -> Dict[str, str]:
    """获取文件中所有图片填充的下载 URL"""
    token = get_token()
    data = api_request(f"files/{file_key}/images", token)
    return data.get("meta", {}).get("images", {})


def find_node_by_id(node: Dict[str, Any], target_id: str) -> Optional[Dict[str, Any]]:
    """递归查找指定 ID 的节点"""
    if node.get("id") == target_id:
        return node
    
    for child in node.get("children", []):
        result = find_node_by_id(child, target_id)
        if result:
            return result
    
    return None


def cmd_fetch(args: argparse.Namespace) -> None:
    """Handle fetch command - 获取并简化节点数据"""
    data = fetch_file(args.file_key, args.node_id)
    
    if args.raw:
        # 输出原始数据
        output = json.dumps(data, indent=2, ensure_ascii=False)
    else:
        # 智能简化
        document = data.get("document", {})
        
        if args.node_id:
            # 查找指定节点
            target_node = find_node_by_id(document, args.node_id)
            if target_node:
                output_data = {
                    "name": data.get("name"),
                    "node": simplify_node(target_node),
                }
            else:
                # 如果在 document 中找不到，尝试从 nodes 结构中获取
                nodes = data.get("nodes", {})
                simplified = {}
                for nid, node_data in nodes.items():
                    if node_data and node_data.get("document"):
                        simplified[nid] = simplify_node(node_data["document"])
                output_data = {
                    "name": data.get("name"),
                    "nodes": simplified,
                }
        else:
            # 简化整个文档
            output_data = {
                "name": data.get("name"),
                "document": simplify_node(document),
            }
        
        output = json.dumps(output_data, indent=2, ensure_ascii=False)
    
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"✓ 已保存到 {args.output}")
    else:
        print(output)
    
    # 输出统计信息
    if not args.raw:
        original_size = len(json.dumps(data))
        simplified_size = len(output)
        reduction = (1 - simplified_size / original_size) * 100
        print(f"\n📊 数据简化: {original_size:,} → {simplified_size:,} 字节 (减少 {reduction:.1f}%)", file=sys.stderr)


def cmd_export(args: argparse.Namespace) -> None:
    """Handle export command - 导出节点为图片"""
    node_ids = [n.strip() for n in args.node_ids.split(",")]
    data = fetch_images(args.file_key, node_ids, args.format, args.scale)
    
    if data.get("err"):
        print(f"错误: {data['err']}", file=sys.stderr)
        sys.exit(1)
    
    images = data.get("images", {})
    
    if args.download:
        # 下载图片到指定目录
        download_dir = Path(args.download)
        download_dir.mkdir(parents=True, exist_ok=True)
        
        for node_id, url in images.items():
            if url:
                # 生成安全的文件名
                safe_name = node_id.replace(":", "-")
                filepath = download_dir / f"{safe_name}.{args.format}"
                if download_file(url, filepath):
                    print(f"✓ {filepath}")
                else:
                    print(f"✗ {node_id}: 下载失败")
            else:
                print(f"✗ {node_id}: 无可用 URL")
    else:
        # 仅输出 URL
        for node_id, url in images.items():
            print(f"{node_id}: {url}")


def cmd_tokens(args: argparse.Namespace) -> None:
    """Handle tokens command - 提取设计 Token"""
    data = fetch_file(args.file_key)
    tokens = extract_tokens(data)
    output = json.dumps(tokens, indent=2, ensure_ascii=False)
    
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"✓ 已保存到 {args.output}")
    else:
        print(output)


def cmd_images(args: argparse.Namespace) -> None:
    """Handle images command - 下载图片填充资源"""
    # 获取所有图片填充的 URL 映射
    image_urls = fetch_image_fills_urls(args.file_key)
    
    if not image_urls:
        print("未找到图片填充资源")
        return
    
    print(f"找到 {len(image_urls)} 个图片资源")
    
    if args.download:
        # 下载到指定目录
        download_dir = Path(args.download)
        download_dir.mkdir(parents=True, exist_ok=True)
        
        for ref, url in image_urls.items():
            # 从 URL 推断扩展名
            ext = "png"
            if ".jpg" in url or ".jpeg" in url:
                ext = "jpg"
            elif ".svg" in url:
                ext = "svg"
            elif ".webp" in url:
                ext = "webp"
            
            filepath = download_dir / f"{ref}.{ext}"
            if download_file(url, filepath):
                print(f"✓ {filepath.name}")
            else:
                print(f"✗ {ref}: 下载失败")
    else:
        # 仅输出 URL 列表
        for ref, url in image_urls.items():
            print(f"{ref}: {url}")


def extract_tokens(file_data: Dict[str, Any]) -> Dict[str, Any]:
    """Extract design tokens from file data."""
    document = file_data.get("document", {})
    
    colors = set()  # type: Set[str]
    typography = []  # type: List[Dict[str, Any]]
    spacing = set()  # type: Set[int]
    
    extract_colors(document, colors)
    extract_typography(document, typography)
    extract_spacing(document, spacing)
    
    # Deduplicate typography
    unique_typography = []
    seen = set()  # type: Set[Tuple[Any, ...]]
    for t in typography:
        key = (t["fontFamily"], t["fontWeight"], t["fontSize"])
        if key not in seen:
            seen.add(key)
            unique_typography.append(t)
    
    return {
        "colors": sorted(list(colors)),
        "typography": sorted(unique_typography, key=lambda x: (x["fontFamily"] or "", x["fontSize"] or 0)),
        "spacing": sorted(list(spacing)),
    }


def extract_colors(node: Dict[str, Any], colors: Set[str]) -> None:
    """Recursively extract colors from node tree."""
    for fill in node.get("fills", []):
        if fill.get("type") == "SOLID" and fill.get("visible", True):
            colors.add(simplify_color(fill.get("color", {})))
    
    for stroke in node.get("strokes", []):
        if stroke.get("type") == "SOLID" and stroke.get("visible", True):
            colors.add(simplify_color(stroke.get("color", {})))
    
    for child in node.get("children", []):
        extract_colors(child, colors)


def extract_typography(node: Dict[str, Any], typography: List[Dict[str, Any]]) -> None:
    """Recursively extract typography styles from node tree."""
    style = node.get("style", {})
    if style and style.get("fontFamily"):
        typography.append({
            "fontFamily": style.get("fontFamily"),
            "fontWeight": style.get("fontWeight"),
            "fontSize": style.get("fontSize"),
            "lineHeight": style.get("lineHeightPx"),
            "letterSpacing": style.get("letterSpacing"),
        })
    
    for child in node.get("children", []):
        extract_typography(child, typography)


def extract_spacing(node: Dict[str, Any], spacing: Set[int]) -> None:
    """Extract spacing values from node tree."""
    for key in ("paddingLeft", "paddingRight", "paddingTop", "paddingBottom", "itemSpacing"):
        val = node.get(key)
        if val is not None and val > 0:
            spacing.add(int(val))
    
    for child in node.get("children", []):
        extract_spacing(child, spacing)


# ============================================================================
# 主入口
# ============================================================================
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Figma API 客户端 - 智能获取设计数据",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 获取节点数据（自动简化，减少 Token 消耗）
  python figma_api.py fetch --file-key ABC123 --node-id 123:456
  
  # 获取原始数据（不简化）
  python figma_api.py fetch --file-key ABC123 --node-id 123:456 --raw
  
  # 导出节点为 PNG 并下载
  python figma_api.py export --file-key ABC123 --node-ids 123:456,789:012 --download ./images
  
  # 下载文件中所有图片填充资源
  python figma_api.py images --file-key ABC123 --download ./assets
        """
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # fetch command
    fetch_parser = subparsers.add_parser("fetch", help="获取文件/节点数据（默认智能简化）")
    fetch_parser.add_argument("--file-key", required=True, help="Figma 文件 key")
    fetch_parser.add_argument("--node-id", help="指定节点 ID（可选）")
    fetch_parser.add_argument("--output", "-o", help="输出文件路径")
    fetch_parser.add_argument("--raw", action="store_true", help="输出原始数据（不简化）")
    
    # export command
    export_parser = subparsers.add_parser("export", help="导出节点为图片")
    export_parser.add_argument("--file-key", required=True, help="Figma 文件 key")
    export_parser.add_argument("--node-ids", required=True, help="节点 ID，逗号分隔")
    export_parser.add_argument("--format", choices=["png", "svg", "pdf"], default="png", help="图片格式")
    export_parser.add_argument("--scale", type=int, choices=[1, 2, 3, 4], default=1, help="缩放倍数")
    export_parser.add_argument("--download", metavar="DIR", help="下载图片到指定目录")
    
    # tokens command
    tokens_parser = subparsers.add_parser("tokens", help="提取设计 Token（颜色/字体/间距）")
    tokens_parser.add_argument("--file-key", required=True, help="Figma 文件 key")
    tokens_parser.add_argument("--output", "-o", help="输出文件路径")
    
    # images command
    images_parser = subparsers.add_parser("images", help="下载图片填充资源")
    images_parser.add_argument("--file-key", required=True, help="Figma 文件 key")
    images_parser.add_argument("--download", metavar="DIR", help="下载图片到指定目录")
    
    args = parser.parse_args()
    
    if args.command == "fetch":
        cmd_fetch(args)
    elif args.command == "export":
        cmd_export(args)
    elif args.command == "tokens":
        cmd_tokens(args)
    elif args.command == "images":
        cmd_images(args)


if __name__ == "__main__":
    main()
