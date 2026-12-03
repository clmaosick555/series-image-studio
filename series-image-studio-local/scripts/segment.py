#!/usr/bin/env python3
"""本地主体抠图工具（对应文档中的 foreground_segmentation）。

基于 rembg（isnet-general-use 模型，已缓存，无需联网）。
把产品/Logo/人物/IP 主体从背景中分离，输出透明背景 PNG，供后续 ImageGen 图生图换背景使用。

用法：
  python3 segment.py --input product.png --output cutout.png
  python3 segment.py --input a.png --input b.png --output-dir ./cutouts
  python3 segment.py --input-dir ./products --output-dir ./cutouts --alpha-matting
  python3 segment.py --input product.png --output cutout.png --only-mask
"""

import argparse
import sys
from pathlib import Path

try:
    import rembg
    from PIL import Image
except ImportError as e:
    print(f"[错误] 缺少依赖：{e}", file=sys.stderr)
    sys.exit(2)


def collect_inputs(args) -> list[Path]:
    items: list[Path] = []
    for p in args.input or []:
        path = Path(p)
        if path.is_dir():
            items.extend(sorted(x for x in path.iterdir() if x.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}))
        else:
            items.append(path)
    if args.input_dir:
        d = Path(args.input_dir)
        items.extend(sorted(x for x in d.iterdir() if x.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}))
    return items


def main():
    ap = argparse.ArgumentParser(description="本地主体抠图（rembg）")
    ap.add_argument("--input", action="append", help="输入图片文件或目录，可重复")
    ap.add_argument("--input-dir", help="输入目录（批量）")
    ap.add_argument("--output", help="单张输出路径（仅当只有一个输入时）")
    ap.add_argument("--output-dir", help="批量输出目录")
    ap.add_argument("--alpha-matting", action="store_true", help="启用 alpha matting，边缘更精细（较慢）")
    ap.add_argument("--only-mask", action="store_true", help="只输出黑白蒙版")
    ap.add_argument("--bgcolor", help="合成背景色，如 '255,255,255,255'；默认保留透明")
    args = ap.parse_args()

    inputs = collect_inputs(args)
    if not inputs:
        ap.error("请提供 --input 或 --input-dir")

    session = rembg.new_session("isnet-general-use")
    bgcolor = None
    if args.bgcolor:
        parts = [int(x) for x in args.bgcolor.split(",")]
        if len(parts) == 4:
            bgcolor = tuple(parts)

    outdir = Path(args.output_dir) if args.output_dir else None
    if outdir:
        outdir.mkdir(parents=True, exist_ok=True)

    for i, src in enumerate(inputs):
        if not src.exists():
            print(f"[跳过] 不存在：{src}", file=sys.stderr)
            continue
        if args.output and len(inputs) == 1:
            dst = Path(args.output)
            dst.parent.mkdir(parents=True, exist_ok=True)
        elif outdir:
            dst = outdir / f"{src.stem}_cutout.png"
        else:
            dst = src.with_name(f"{src.stem}_cutout.png")

        with Image.open(src) as img:
            result = rembg.remove(
                img.convert("RGBA"),
                session=session,
                alpha_matting=args.alpha_matting,
                only_mask=args.only_mask,
                post_process_mask=args.alpha_matting,
                bgcolor=bgcolor,
            )
            if isinstance(result, bytes):
                dst.write_bytes(result)
            else:
                result.convert("RGBA").save(dst, "PNG")
        print(f"[完成] {src} -> {dst}")

    print(f"共处理 {len(inputs)} 张。")


if __name__ == "__main__":
    main()
