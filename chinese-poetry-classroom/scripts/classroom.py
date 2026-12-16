#!/usr/bin/env python3
"""Watercolor poetry classroom CLI. Only voice --online makes an external request."""
import sys

sys.dont_write_bytecode = True
import argparse, json, os, re, shutil, subprocess
from pathlib import Path
from score import (
    FF,
    FP,
    FPS,
    VOICE_ENV,
    require,
    dump,
    init,
    read_lesson,
    voice,
    requests_for,
    voice_dir,
    audio_name,
    timeline,
)
from ink import Stage, font, art
from poetry_fonts import check_lesson, lock
import output
from music import mix


def doctor():
    for binfile in [FF, FP]:
        require(shutil.which(binfile) or os.access(binfile, os.X_OK), "找不到 " + binfile)
        v = subprocess.check_output([binfile, "-version"], text=True)
        print(v.splitlines()[0])
    enc = subprocess.check_output([FF, "-hide_banner", "-encoders"], text=True)
    require("libx264" in enc and " aac " in enc, "编码器不完整")
    print(
        "字体", [(name, font(name, 40).getname()[0]) for name in ["brush", "kai", "song", "sans", "latin"]]
    )
    print("已核验字体和许可", len(lock), "份文件")
    print("豆包语音配置", "已设置" if all(os.getenv(k) for k in VOICE_ENV) else "未设置，可导入已有配音")


def cli():
    opts = argparse.ArgumentParser(description="水墨古诗课")
    commands = opts.add_subparsers(dest="cmd", required=True)
    commands.add_parser("doctor")
    p = commands.add_parser("init")
    p.add_argument("path", type=Path)
    p.add_argument("title")
    for k in ("check", "voice", "preview", "build", "verify", "recite"):
        p = commands.add_parser(k)
        p.add_argument("path", type=Path, help="lesson.json 的路径")
        if k == "voice":
            p.add_argument("--online", action="store_true", help="使用豆包合成缺失的讲稿音频")
            p.add_argument("--only", nargs="+", help="只处理指定的配音 ID")
        if k in ("preview", "build", "verify", "recite"):
            p.add_argument("--run", required=True, help="输出版本目录名")
    args = opts.parse_args()
    if args.cmd == "doctor":
        return doctor()
    if args.cmd == "init":
        return init(args.path, args.title)
    d, media = read_lesson(args.path)
    check_lesson(d)
    if args.cmd == "voice":
        return voice(d, media, args.online, args.only)
    if args.cmd == "recite":
        d["scenes"] = [s for s in d["scenes"] if s["id"] == "read"]
        d["mode"] = "recite"
        d.pop("social", None)
    if d.get("mode") == "recite":
        require(args.cmd in ("check", "voice", "recite"), "朗读项目请运行 recite")
    paths = {
        x["art"] for x in (d["scenes"] if d.get("mode") == "recite" else d["lines"] + d["scenes"])
    } | {s["reveal"] for s in d["scenes"] if "reveal" in s}
    if args.cmd == "check":
        print(d["title"], len(d["lines"]), "句", len(d["scenes"]), "段", "媒体目录", media)
        if d.get("social"):
            paths.add(d["social"]["portrait"])
        print("缺少插画", sorted(x for x in paths if not (media / x).is_file()))
        print(
            "缺少配音", [r[0] for r in requests_for(d) if not (voice_dir(media) / audio_name(r)).is_file()]
        )
        return
    require(
        re.fullmatch(r"[\w\-]{1,60}", args.run) and args.run not in ("voice", "proof"), "请给输出目录取简短版本名"
    )
    out = media / args.run
    require(not out.is_symlink(), "请使用实际项目目录")
    if args.cmd == "verify":
        record = json.loads((out / "timeline.json").read_text())
        require(json.loads((out / "lesson.snapshot.json").read_text()) == d, "课件已改动，验片请改用当时的配置或重新导出")
        return output.audit(Stage(d, media, record["events"]), out)
    require(not out.exists(), f"保留已有结果 {out}，请换一个 --run 名称")
    for p in paths:
        art(media / p)
    events, clips, marks = timeline(d, media)
    print("节奏切点", marks, flush=True)
    stage = Stage(d, media, events)
    out.mkdir(parents=True)
    dump(out / "lesson.snapshot.json", d)
    if args.cmd == "recite":
        dump(out / "timeline.json", {"events": events, "marks": marks})
        mix(events, clips, out / "课堂混音.wav", d["number"])
        dest = output.render(stage, out, True)
        report = output.inspect_movie(
            dest, round((stage.short_bounds[1] - stage.short_bounds[0]) * FPS), []
        )
        dump(out / "验片.json", [report])
        print(dest, report)
        return
    output.write_material(d, events, marks, out)
    output.preview(stage, out)
    mix(events, clips, out / "课堂混音.wav", d["number"])
    print("预览就绪", out, flush=True)
    if args.cmd == "build":
        output.render(stage, out, True)
        output.render(stage, out, False)
        output.audit(stage, out)
        output.pack(d, out)


if __name__ == "__main__":
    try:
        cli()
    except (KeyError, ValueError, OSError, TypeError, subprocess.CalledProcessError) as e:
        print("请核对输入或运行环境", e, file=sys.stderr)
        sys.exit(2)
