#!/usr/bin/env python3
"""本地图片放大工具（对应文档中的 image_super_resolution）。

基于 Pillow LANCZOS 高质量重采样：只提升分辨率，不改变内容/构图/颜色/主体，不添加文字或水印。
说明：这是分辨率提升，不是 AI 细节生成。若需真实 AI 超分细节，请用 ImageGen 图生图 + 高保真重绘。

用法：
  python3 upscale.py --input img.png --output img_hd.png --scale 2
  python3 upscale.py --input img.png --output img_hd.png --width 2048
  python3 upscale.py --input img.png --output img_hd.png --height 2732
  python3 upscale.py --input-dir ./imgs --output-dir ./hd --scale 2
"""

import argparse
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError as e:
    print(f"[错误] 缺少依赖：{e}", file=sys.stderr)
    sys.exit(2)


def collect_inputs(args) -> list[Path]:
    items: list[Path] = []
    exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"}
    for p in args.input or []:
        path = Path(p)
        if path.is_dir():
            items.extend(sorted(x for x in path.iterdir() if x.suffix.lower() in exts))
        else:
            items.append(path)
    if args.input_dir:
        d = Path(args.input_dir)
        items.extend(sorted(x for x in d.iterdir() if x.suffix.lower() in exts))
    return items


def main():
    ap = argparse.ArgumentParser(description="本地图片放大（Pillow LANCZOS）")
    ap.add_argument("--input", action="append", help="输入图片文件或目录，可重复")
    ap.add_argument("--input-dir", help="输入目录（批量）")
    ap.add_argument("--output", help="单张输出路径")
    ap.add_argument("--output-dir", help="批量输出目录")
    ap.add_argument("--scale", type=float, default=2.0, help="放大倍数，如 2（默认 2）")
    ap.add_argument("--width", type=int, help="目标宽度（优先级高于 scale）")
    ap.add_argument("--height", type=int, help="目标高度（优先级高于 scale）")
    ap.add_argument("--format", help="输出格式，如 PNG/JPEG；默认跟随输入")
    args = ap.parse_args()

    inputs = collect_inputs(args)
    if not inputs:
        ap.error("请提供 --input 或 --input-dir")

    outdir = Path(args.output_dir) if args.output_dir else None
    if outdir:
        outdir.mkdir(parents=True, exist_ok=True)

    for src in inputs:
        if not src.exists():
            print(f"[跳过] 不存在：{src}", file=sys.stderr)
            continue
        if args.output and len(inputs) == 1:
            dst = Path(args.output)
            dst.parent.mkdir(parents=True, exist_ok=True)
        elif outdir:
            dst = outdir / f"{src.stem}_hd.{args.format.lower() if args.format else src.suffix.lstrip('.')}"
        else:
            suffix = args.format.lower() if args.format else src.suffix.lstrip(".")
            dst = src.with_name(f"{src.stem}_hd.{suffix}")

        with Image.open(src) as img:
            w, h = img.size
            if args.width or args.height:
                if args.width and args.height:
                    nw, nh = args.width, args.height
                elif args.width:
                    nw = args.width
                    nh = round(h * (nw / w))
                else:
                    nh = args.height
                    nw = round(w * (nh / h))
            else:
                nw, nh = round(w * args.scale), round(h * args.scale)

            resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
            save_kwargs = {}
            fmt = args.format or img.format or "PNG"
            if fmt.upper() in {"JPEG", "JPG"} and resized.mode in {"RGBA", "LA", "P"}:
                resized = resized.convert("RGB")
            if fmt.upper() == "JPEG":
                save_kwargs["quality"] = 95
            resized.save(dst, fmt, **save_kwargs)
        print(f"[完成] {src} ({w}x{h}) -> {dst} ({nw}x{nh})")

    print(f"共处理 {len(inputs)} 张。")


if __name__ == "__main__":
    main()
