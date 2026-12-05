#!/usr/bin/env python3
"""Create a personal IP project skeleton while preserving existing files."""

import argparse
import json
from pathlib import Path


DIRECTORIES = (
    "00-账号定位",
    "01-形象与头像",
    "02-主页横幅",
    "03-内容配图",
    "04-介绍卡",
    "05-平台交付",
    "06-制作复盘",
    "07-生产工作台",
)


def write_new(path: Path, content: str) -> None:
    try:
        with path.open("x", encoding="utf-8") as file:
            file.write(content)
    except FileExistsError:
        if path.is_file():
            return
        raise


def pending(title: str, caption: str) -> dict:
    return {"title": title, "status": "pending", "caption": caption}


def initialize(root: Path, name: str, positioning: str) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for directory in DIRECTORIES:
        path = root / directory
        if path.is_symlink():
            raise ValueError(f"项目目录不能是符号链接：{path}")
        path.mkdir(exist_ok=True)

    overview = {
        "name": name,
        "title": "个人 IP 数字资产总览",
        "positioning": positioning,
        "avatar": pending("主页头像", "待制作身份候选并检查圆形裁切。"),
        "native_panorama": pending("原生全景海报", "待基于人物与第一批资产独立生成。"),
        "sections": [
            {"title": "人物和场景", "cards": [
                pending("角色与工作场景", "待锁定本轮头像和基准造型。"),
            ]},
            {"title": "第一批视觉资产", "cards": [
                pending("主页背景", "待确定本轮适用的主页构图。"),
                pending("平台封面", "待制作首发平台封面。"),
                pending("正文插画", "待选择需要解释的观点。"),
                pending("信息图", "待挑选可视化关系。"),
                pending("数据图", "待整理数据来源或模拟说明。"),
                pending("介绍卡", "待确认单一行动入口。"),
            ]},
        ],
    }
    write_new(root / "overview-manifest.json", json.dumps(overview, ensure_ascii=False, indent=2) + "\n")
    write_new(
        root / "00-账号定位" / "一句话定位.md",
        f"# {name} · 账号定位\n\n{positioning}\n",
    )
    write_new(
        root / "README.md",
        "# 个人 IP 制作项目\n\n"
        "首轮从账号定位和本人身份开始。进度与可公开文件登记在 `overview-manifest.json`。\n\n"
        "人物识别规则放入 `01-形象与头像/Personal-DNA.md`，画法与配色放入根目录 `visual-rules.md`。\n"
        "完成后的原生全景海报与离线 HTML 放入 `05-平台交付/`。\n",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--positioning", required=True)
    args = parser.parse_args()
    name, positioning = args.name.strip(), args.positioning.strip()
    if not name or not positioning:
        parser.error("--name 和 --positioning 都需要内容")
    try:
        initialize(args.project, name, positioning)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"初始化失败：{exc}\n")
    print(args.project.resolve())


if __name__ == "__main__":
    main()
