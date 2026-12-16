"""One timeline drives both videos, SRT, teacher material, covers and publication copy."""
import json, math, re, subprocess, zipfile
from PIL import Image
from score import FF, FP, FPS, displaytime, srt_time, require, dump
from ink import text, W, H, INK


def label_keys(d):
    return [d["title"] + "_" + x + ".mp4" for x in ("课堂版", "注音朗读")]


def timing(events):
    return {r["id"]: r for r in events}


def chapters(events):
    return [
        (r["start"], r["scene"]["chapter"])
        for r in events
        if r["scene"].get("chapter")
        and (r["index"] == None or (r["kind"] in ("follow", "quiz") and r["index"] == 0))
    ]


def fmt(txt, events):
    table = timing(events)

    def expand(m):
        entry = table[m[1]]
        pt = entry["t"] + float(m[2] or 0)
        require(entry["start"] <= pt < entry["stop"], f"文案时间超出镜头 {m[1]}")
        return displaytime(pt)

    result = re.sub(r"\{([a-z][a-z_0-9]*)([+-]\d+(?:\.\d+)?)?\}", expand, txt)
    require("{" not in result and "}" not in result, "请检查文案中的时间锚点")
    return result


def write_material(d, events, marks, out):
    def save(name, s, encoding="utf-8"):
        (out / name).write_text(s + "\n", encoding=encoding)

    title = d["title"]
    base = "《" + title + "》"
    srt = []
    script = []
    guide = [f"# {base}课堂使用说明", d["grade"] + "　〔" + d["era"] + "〕" + d["author"]]
    for v in events:
        if v["source"]:
            srt.append(f"{len(srt)+1}\n{srt_time(v['t'])} --> {srt_time(v['end'])}\n{v['text']}")
            script.append(displaytime(v["t"]) + "　" + v["text"])
    save(title + ".srt", "\n\n".join(srt), "utf-8-sig")
    save("讲稿.md", "# " + base + "课堂讲稿\n\n" + "\n\n".join(script))
    cs = chapters(events)
    guide += ["## 播放指引"] + [displaytime(t) + "　" + n for t, n in cs]
    guide += ["## 课堂提示"] + [fmt(x, events) for x in d.get("tips", [])]
    guide += ["## 核对原诗", "  \n".join(r["text"] for r in d["lines"])]
    guide += ["## 备课依据"]
    for x in d["sources"]:
        source = (
            f"[{x['name']}]({x['url']})"
            if x["url"].startswith("https://")
            else x["name"] + "　" + x["url"]
        )
        guide.append(source + "　" + x["note"])
    if d.get("credits"):
        guide.append(d["credits"])
    save("课堂使用说明.md", "\n\n".join(guide))
    meta = [";FFMETADATA1", "title=" + title]
    for (start, s), (end, _) in zip(cs, cs[1:] + [(events[-1]["stop"], "")]):
        esc = re.sub(r"([\\#;=])", r"\\\1", s)
        meta.extend(
            [
                "[CHAPTER]",
                "TIMEBASE=1/1000",
                "START=" + str(round(start * 1000)),
                "END=" + str(round(end * 1000)),
                "title=" + esc,
            ]
        )
    save("chapters.ffmeta", "\n".join(meta))
    dump(out / "timeline.json", {"events": events, "marks": marks})
    if d.get("social"):
        memo = ["# " + base + "发布文案"]
        for k, n in [("red", "小红书"), ("douyin", "抖音"), ("pinned", "置顶评论")]:
            body = fmt(d["social"][k], events)
            memo += ["## " + n, body]
            if k != "pinned":
                save(n + "文案.txt", body)
        save("发布文案.md", "\n\n".join(memo))


def preview(stage, out):
    d = stage.d
    sheet = []
    for i, e in enumerate(stage.events):
        if e["kind"] == "follow" and e["index"] not in (0, len(d["lines"]) - 1):
            continue
        pt = min(e["stop"] - 0.32, max(e["t"] + 0.23, (e["t"] + e["end"]) / 2))
        if e["kind"] == "quiz":
            pt = (e["start"] + e["stop"]) / 2
        if "reveal" in e["scene"]:
            s = e["scene"]
            a = e["t"] + s.get("delay", 0)
            b = a + s.get("duration", 1.7)
            sheet.extend([max(e["start"] + 0.35, a - 0.05), (a + b) / 2, min(e["stop"] - 0.32, b + 0.2)])
        else:
            sheet.append(pt)
    render_sheet(stage, out, sheet, proofs=True)
    stage.frame(1.0).save(out / (d["title"] + "_封面.jpg"), quality=95)
    stage.covers(out)


def render_sheet(stage, out, samples, proofs=False, movie=None):
    for start in range(0, len(samples), 12):
        ts = samples[start : start + 12]
        im = Image.new("RGB", (1536, math.ceil(len(ts) / 3) * 318), "#FFF6E6")
        for n, pt in enumerate(ts):
            if movie:
                buf = subprocess.check_output(
                    [
                        FF,
                        "-v",
                        "error",
                        "-nostdin",
                        "-ss",
                        f"{pt:.4f}",
                        "-i",
                        str(movie),
                        "-frames:v",
                        "1",
                        "-vf",
                        "scale=508:286",
                        "-pix_fmt",
                        "rgb24",
                        "-f",
                        "rawvideo",
                        "-",
                    ]
                )
                tile = Image.frombytes("RGB", (508, 286), buf)
            else:
                tile = stage.frame(pt).resize((508, 286), Image.Resampling.LANCZOS)
            x = n % 3 * 512
            y = n // 3 * 318
            im.paste(tile, (x, y))
            e = stage.events[stage.index(pt)]
            title = e["scene"].get("head") or e["scene"].get("chapter") or "课堂讲解"
            label = displaytime(pt) + "    " + (e["id"] if proofs else title)
            text(im, x + 9, y + 300, label, "sans", 18, INK)
        name = "分镜%02d" % (start // 12 + 1) if proofs else stage.d["title"] + "_课堂预览"
        im.save(out / (name + ".jpg"), quality=94, subsampling=0)


def render(stage, out, short):
    d = stage.d
    file = out / label_keys(d)[int(short)]
    a, b = stage.short_bounds if short else (0.0, stage.events[-1]["stop"])
    n = round((b - a) * FPS)
    cmd = [
        FF,
        "-nostdin",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-ss",
        str(a),
        "-t",
        str(n / FPS),
        "-i",
        str(out / "课堂混音.wav"),
    ]
    if short:
        cmd += [
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-af",
            f"afade=t=in:d=0.4,afade=t=out:st={n/FPS-.69}:d=0.67",
            "-metadata",
            "title=" + d["title"] + " · 注音朗读",
        ]
    else:
        cmd += [
            "-i",
            str(out / "chapters.ffmeta"),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map_metadata",
            "2",
            "-map_chapters",
            "2",
        ]
    cmd += [
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-c:v",
        "libx264",
        "-threads",
        "6",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-g",
        "48",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(file),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for i in range(n):
                frame = stage.frame(a + i / FPS, short)
                proc.stdin.write(frame.tobytes())
                if i % 480 == 0:
                    print(file.name, i, n, flush=True)
        finally:
            proc.stdin.close()
    require(proc.returncode == 0, "编码未完成")
    return file


def inspect_movie(file, frames, chapterlist):
    report = json.loads(
        subprocess.check_output(
            [
                FP,
                "-v",
                "error",
                "-show_streams",
                "-show_chapters",
                "-show_format",
                "-of",
                "json",
                str(file),
            ]
        )
    )
    v = next(r for r in report["streams"] if r["codec_type"] == "video")
    a = next(r for r in report["streams"] if r["codec_type"] == "audio")
    require(
        (v["width"], v["height"], v["codec_name"], v["pix_fmt"], v["r_frame_rate"])
        == (1920, 1080, "h264", "yuv420p", "24/1"),
        "画面规格异常",
    )
    require(a["codec_name"] == "aac" and a["channels"] == 2 and int(a["sample_rate"]) == 48000, "声音规格异常")
    require(
        int(v["nb_frames"]) == frames and abs(float(v["duration"]) - float(a["duration"])) < 0.045,
        "音画时长不一致",
    )
    cs = report.get("chapters", [])
    require(
        len(cs) == len(chapterlist)
        and all(
            abs(float(r["start_time"]) - start) < 0.01 and r["tags"]["title"] == title
            for r, (start, title) in zip(cs, chapterlist)
        ),
        "章节异常",
    )
    res = subprocess.run(
        [
            FF,
            "-nostdin",
            "-hide_banner",
            "-nostats",
            "-xerror",
            "-i",
            str(file),
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-vf",
            "scale=480:270,freezedetect=n=-58dB:d=1.5,blackdetect=d=0.3:pic_th=0.98",
            "-af",
            "ebur128=peak=true:framelog=verbose",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    log = res.stderr
    file.with_suffix(".check.txt").write_text(log, encoding="utf-8")
    peak = re.findall(r"Peak:\s+([\d.\-]+) dBFS", log)
    loud = re.findall(r"I:\s+([\d.\-]+) LUFS", log)
    holds = re.findall(r"freeze_start: ([\d.]+)", log)
    require(
        "black_start:" not in log
        and peak
        and loud
        and float(peak[-1]) < 0
        and -26 < float(loud[-1]) < -8,
        "请检查黑帧、静音、响度或峰值 " + str(file),
    )
    return dict(
        name=file.name,
        frames=frames,
        seconds=frames / FPS,
        chapters=len(cs),
        LUFS=loud[-1],
        peak_dBFS=peak[-1],
        review_holds=holds,
    )


def audit(stage, out):
    reports = []
    for short, file in enumerate(label_keys(stage.d)):
        a, b = stage.short_bounds if short else (0.0, stage.events[-1]["stop"])
        reports.append(
            inspect_movie(out / file, round((b - a) * FPS), [] if short else chapters(stage.events))
        )
    dump(out / "验片.json", reports)
    print(reports, flush=True)
    pts = [1 + i * (stage.events[-1]["stop"] - 2) / 11 for i in range(12)]
    for i, sample in enumerate(pts):
        event = stage.events[stage.index(sample)]
        pts[i] = min(event["stop"] - 0.35, max(sample, event["start"] + 0.68))
    for e in stage.events:
        if "reveal" in e["scene"]:
            t = e["t"] + e["scene"].get("delay", 0) + e["scene"].get("duration", 1.7) * 0.55
            pts[min(range(len(pts)), key=lambda j: abs(t - pts[j]))] = t
    render_sheet(stage, out, pts, movie=out / label_keys(stage.d)[0])


def pack(d, out):
    stem = d["title"]
    files = [*label_keys(d), stem + ".srt", stem + "_封面.jpg", stem + "_课堂预览.jpg", "讲稿.md", "课堂使用说明.md"]
    if d.get("social"):
        files += (
            ["发布文案.md"]
            + [n + "文案.txt" for n in ["小红书", "抖音"]]
            + [stem + "_" + n + "封面.jpg" for n in ["小红书", "抖音"]]
        )
    for name in files:
        require((out / name).stat().st_size > 0, "空文件 " + name)
    dest = out / (stem + "_课堂与发布素材.zip")
    with zipfile.ZipFile(dest, "x", compression=zipfile.ZIP_STORED) as z:
        for filename in files:
            z.write(out / filename, stem + "/" + filename)
    with zipfile.ZipFile(dest) as z:
        require(z.testzip() == None, "ZIP 校验失败")
    print(dest, flush=True)
