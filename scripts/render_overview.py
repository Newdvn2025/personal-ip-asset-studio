#!/usr/bin/env python3
"""Render an offline personal-IP asset overview from a local JSON manifest."""

from __future__ import annotations

import argparse
import base64
import json
from html import escape
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
from tempfile import NamedTemporaryFile


STATUSES = {
    "ready": "可使用",
    "preview": "待评审样稿",
    "pending": "待补",
    "skipped": "已跳过",
}
EMPTY_STATUSES = {"pending", "skipped"}
HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}\Z")
IMAGE_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}

STYLES = """
  * { box-sizing: border-box; }
  body { margin: 0; background: #f7f5f1; color: #22202a;
    font: 16px/1.6 system-ui, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; }
  main { width: min(1200px, calc(100% - 36px)); margin: 30px auto 50px; }
  h1, h2, h3, p, figure { margin: 0; }
  h1, h2, h3, p, figcaption, span { overflow-wrap: anywhere; }
  h1 { font-size: clamp(20px, 3vw, 28px); line-height: 1.3; }
  h2 { font-size: clamp(23px, 3vw, 31px); line-height: 1.25; }
  h3 { font-size: 18px; line-height: 1.35; }
  .mast { display: flex; justify-content: space-between; align-items: baseline;
    gap: 10px 24px; flex-wrap: wrap; padding: 0 0 14px; border-bottom: 1px solid #d9d4dc; }
  .name { font-weight: 750; }
  .hero { display: grid; grid-template-columns: 1fr; gap: 24px; align-items: center;
    margin-top: 18px; padding: clamp(24px, 5vw, 65px); border-radius: 22px;
    color: var(--on-brand); background: var(--brand); }
  .hero.has-avatar { grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr); }
  .hero-claim { font-size: clamp(27px, 4.5vw, 54px); font-weight: 820; line-height: 1.24; }
  .hero-claim::before { content: ""; display: block; width: 46px; height: 6px;
    background: var(--pop); margin-bottom: 20px; border-radius: 8px; }
  .bio { margin-top: 14px; white-space: pre-line; }
  section { margin-top: 32px; }
  .section-head { border-bottom: 1px solid #d9d4dc; padding-bottom: 10px; margin-bottom: 16px; }
  .description { color: #56515e; margin-top: 6px; white-space: pre-line; }
  .identity, .asset-grid { display: grid; gap: 15px; grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .identity { grid-template-columns: repeat(auto-fit, minmax(min(100%, 235px), 1fr)); }
  .asset-grid { align-items: start; }
  .panel, .asset { border: 1px solid #ddd8e0; border-radius: 16px; background: #fffdfa; color: #22202a; overflow: hidden; }
  .panel { padding: 18px; }
  .panel p, .caption { margin-top: 7px; color: #56515e; white-space: pre-line; }
  .asset img { display: block; width: 100%; height: auto; max-height: 430px; object-fit: contain; background: #ebe7e7; }
  .avatar { width: min(100%, 300px); margin-left: auto; }
  .avatar img { max-height: 320px; }
  .panorama img { max-height: 1450px; }
  .panorama { max-width: 820px; }
  .asset-copy { padding: 13px 15px 16px; }
  .asset-title { display: flex; justify-content: space-between; align-items: center; gap: 5px 10px; flex-wrap: wrap; }
  .status { border-radius: 5px; background: #e8e7eb; color: #413b4d; padding: 2px 7px;
    font-size: 13px; font-weight: 680; white-space: nowrap; }
  .status-ready { background: #e2efdd; color: #24442d; }
  .status-preview { background: #f8e9c7; color: #563908; }
  .swatches { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 12px; }
  .swatch { flex: 1 1 82px; min-width: 0; }
  .sample { height: 34px; background: var(--swatch); border: 1px solid #0003;
    border-radius: 6px; margin-bottom: 4px; }
  .swatch span, .swatch code { display: block; }
  .swatch code { color: #56515e; }
  @media (max-width: 820px) {
    .asset-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  @media (max-width: 560px) {
    main { width: calc(100% - 24px); margin-top: 16px; }
    .hero.has-avatar, .identity, .asset-grid { grid-template-columns: 1fr; }
    .avatar { margin-left: 0; }
  }
  @media print {
    main { width: 100%; margin: 0; }
    .asset { break-inside: avoid; }
    body { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  }
"""


def object_value(value, allowed, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label}必须是对象")
    unknown = value.keys() - allowed
    if unknown:
        raise ValueError(f"{label}有未知字段：{', '.join(sorted(unknown))}")
    return value


def field(obj, key, label, required=False):
    if key not in obj and not required:
        return ""
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}.{key}必须是非空字符串")
    return value.strip()


def array(obj, key, label):
    items = obj.get(key, [])
    if not isinstance(items, list):
        raise ValueError(f"{label}.{key}必须是数组")
    return items


def local_image(project_root, filename):
    path = PurePosixPath(filename)
    if (
        not path.parts
        or path.is_absolute()
        or PureWindowsPath(filename).drive
        or "\\" in filename
        or ":" in filename
        or ".." in path.parts
    ):
        raise ValueError("图片路径必须是项目内相对路径，不可使用 URL 或上级目录")
    file = (project_root / path).resolve(strict=True)
    if project_root not in file.parents or not file.is_file():
        raise ValueError("图片必须是项目目录内的文件")
    return file


def data_url(project_root, filename, cache):
    file = local_image(project_root, filename)
    if file in cache:
        return cache[file]
    mime = IMAGE_TYPES.get(file.suffix.lower())
    if mime is None:
        raise ValueError("只支持 PNG、JPEG 和 WebP 位图")
    data = file.read_bytes()
    signatures = {
        "image/png": data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR",
        "image/jpeg": data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"),
        "image/webp": data.startswith(b"RIFF") and data[8:12] == b"WEBP",
    }
    if not signatures[mime]:
        raise ValueError(f"图片扩展名与文件内容不一致：{file.name}")
    encoded = base64.b64encode(data).decode("ascii")
    cache[file] = f"data:{mime};base64,{encoded}"
    return cache[file]


def render_card(raw, project_root, cache, label, variant=""):
    card = object_value(raw, {"title", "image", "alt", "caption", "status"}, label)
    title = field(card, "title", label, required=True)
    filename = field(card, "image", label)
    alt = field(card, "alt", label) or title
    caption = field(card, "caption", label)
    status = field(card, "status", label) or ("ready" if filename else "")
    if status not in STATUSES:
        raise ValueError(f"{label}.status必须是 ready、preview、pending 或 skipped")
    if status in EMPTY_STATUSES:
        if filename or not caption:
            raise ValueError(f"{label}为待补或跳过时，应填写说明，图片字段需省略")
        image = ""
    else:
        if not filename:
            raise ValueError(f"{label}为可用图片或样稿时，必须提供 image")
        source = data_url(project_root, filename, cache)
        image = f'<img src="{source}" alt="{escape(alt)}">'
    description = f'<p class="caption">{escape(caption)}</p>' if caption else ""
    return (
        f'<figure class="asset {variant}">{image}<figcaption class="asset-copy">'
        f'<div class="asset-title"><h3>{escape(title)}</h3>'
        f'<span class="status status-{status}">{STATUSES[status]}</span></div>'
        f"{description}</figcaption></figure>"
    )


def color_luminance(value):
    channels = [int(value[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]
    return sum(channel * weight for channel, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


def decode_palette(items):
    colors = []
    for index, item in enumerate(items, start=1):
        label = f"配色 {index}"
        color = object_value(item, {"name", "hex"}, label)
        name = field(color, "name", label, required=True)
        value = field(color, "hex", label, required=True)
        if not HEX_COLOR.fullmatch(value):
            raise ValueError(f"{label}.hex必须使用 #RRGGBB")
        colors.append((name, value.upper()))
    return colors


def render_identity(profile, colors):
    blocks = []
    for key, heading in (("personal_dna", "Personal DNA"), ("style_dna", "Style DNA")):
        value = field(profile, key, "总览")
        if value:
            blocks.append(f'<div class="panel"><h3>{heading}</h3><p>{escape(value)}</p></div>')
    if colors:
        swatches = "".join(
            f'<div class="swatch"><div class="sample" style="--swatch:{value}"></div>'
            f'<span>{escape(name)}</span><code>{value}</code></div>'
            for name, value in colors
        )
        blocks.append(f'<div class="panel"><h3>品牌配色</h3><div class="swatches">{swatches}</div></div>')
    if not blocks:
        return ""
    return (
        '<section><header class="section-head"><h2>视觉识别</h2></header>'
        f'<div class="identity">{"".join(blocks)}</div></section>'
    )


def render_section(raw, index, project_root, cache):
    label = f"分区 {index}"
    section = object_value(raw, {"title", "description", "cards"}, label)
    title = field(section, "title", label, required=True)
    description = field(section, "description", label)
    cards = array(section, "cards", label)
    if not cards:
        raise ValueError(f"{label}.cards至少要有一项")
    content = "".join(
        render_card(card, project_root, cache, f"{label}的资产 {number}")
        for number, card in enumerate(cards, start=1)
    )
    subtitle = f'<p class="description">{escape(description)}</p>' if description else ""
    return (
        f'<section><header class="section-head"><h2>{escape(title)}</h2>{subtitle}</header>'
        f'<div class="asset-grid">{content}</div></section>'
    )


def render_overview(manifest, project_root):
    profile = object_value(
        manifest,
        {"title", "name", "positioning", "bio", "personal_dna", "style_dna", "colors",
         "avatar", "native_panorama", "sections"},
        "总览",
    )
    title = escape(field(profile, "title", "总览", required=True))
    name = field(profile, "name", "总览")
    positioning = escape(field(profile, "positioning", "总览", required=True))
    bio = field(profile, "bio", "总览")
    colors = decode_palette(array(profile, "colors", "总览"))
    brand = colors[0][1] if colors else "#261858"
    foreground = "#000000" if color_luminance(brand) > 0.179 else "#FFFFFF"
    pop = colors[1][1] if len(colors) >= 2 else foreground
    cache = {}
    avatar = render_card(profile["avatar"], project_root, cache, "头像", "avatar") if "avatar" in profile else ""
    panorama = (
        '<section><header class="section-head"><h2>原生全景海报</h2></header>'
        f'{render_card(profile["native_panorama"], project_root, cache, "原生全景", "panorama")}</section>'
        if "native_panorama" in profile else ""
    )
    sections = "".join(
        render_section(section, index, project_root, cache)
        for index, section in enumerate(array(profile, "sections", "总览"), start=1)
    )
    identity = render_identity(profile, colors)
    name_html = f'<span class="name">{escape(name)}</span>' if name else ""
    bio_html = f'<p class="bio">{escape(bio)}</p>' if bio else ""
    hero_variant = " has-avatar" if avatar else ""
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
  <title>{title}</title>
  <style>{STYLES}</style>
</head>
<body>
  <main style="--brand:{brand};--on-brand:{foreground};--pop:{pop}">
    <header class="mast"><h1>{title}</h1>{name_html}</header>
    <div class="hero{hero_variant}">
      <div><p class="hero-claim">{positioning}</p>{bio_html}</div>
      {avatar}
    </div>
    {identity}
    {sections}
    {panorama}
  </main>
</body>
</html>
"""


def write_html(output, html):
    output.parent.mkdir(parents=True, exist_ok=True)
    staged = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", suffix=".tmp", dir=output.parent, delete=False
        ) as stream:
            staged = Path(stream.name)
            stream.write(html)
        staged.replace(output)
    finally:
        if staged is not None and staged.exists():
            staged.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSON manifest, rooted at the project directory")
    parser.add_argument("output", type=Path, help="single offline .html file to write")
    args = parser.parse_args()
    try:
        manifest = args.manifest.resolve(strict=True)
        output = args.output
        if output.suffix.lower() != ".html" or output.resolve() == manifest:
            raise ValueError("输出需要一个与清单不同的 .html 文件")
        profile = json.loads(manifest.read_text(encoding="utf-8"))
        write_html(output, render_overview(profile, manifest.parent))
    except (OSError, ValueError) as error:
        parser.exit(1, f"导出失败：{error}\n")


if __name__ == "__main__":
    main()
