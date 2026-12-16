"""Public lesson data, speech cache and sample-accurate timeline. No implicit networking."""
from datetime import datetime
from zoneinfo import ZoneInfo
import base64, hashlib, json, math, os, re, shutil, subprocess, uuid
import numpy as np

RATE, FPS = 24000, 24
FF = shutil.which("ffmpeg") or "ffmpeg"
FP = shutil.which("ffprobe") or "ffprobe"
VOICE_ENV = ("DOUBAO_SPEECH_API_KEY", "DOUBAO_RESOURCE_ID", "DOUBAO_SPEAKER_ID")
BUILTIN = ("title", "read", "follow", "quiz", "review")
FX = ("river", "wind", "birds", "bell", "none")


def require(ok, error):
    if not ok:
        raise ValueError(error)


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def today():
    return datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y%m%d")


def displaytime(t):
    s = int(t)
    return f"{s//60:02d}:{s%60:02d}"


def srt_time(t):
    ms = round(t * 1000)
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def safe_file(s):
    require(
        isinstance(s, str) and re.fullmatch(r"[\w .（）()\-]+", s) and s.strip() and s not in (".", ".."),
        f"文件名不合法 {s!r}",
    )
    return s


def trim(line):
    return line.rstrip("，。！？；、")


def validate(d):
    for k in ("title", "author", "era", "grade"):
        safe_file(d[k])
        require(len(d[k]) <= 16, f"{k} 过长，请另排版")
    date = d["date"]
    require(re.fullmatch("[0-9]{8}", date), "日期请用 YYYYMMDD")
    datetime.strptime(date, "%Y%m%d")
    require(isinstance(d["number"], int) and d["number"] >= 1, "期数须为正整数")
    require(
        d["sources"] and all(x.get("name") and x.get("url") and x.get("note") for x in d["sources"]),
        "请填写已核对的教材或资料、链接或页码与核对说明",
    )
    require(d.get("mode", "full") in ("full", "recite"), "请使用 full 或 recite")
    lines = d["lines"]
    require(len(lines) in (4, 8), "内置版式接受四句或八句，其他篇幅请定制")
    size = len(trim(lines[0]["text"]))
    require(size in (5, 7), "内置版式接受五言或七言")
    for n, row in enumerate(lines, 1):
        raw = trim(row["text"])
        require(
            len(raw) == size and re.fullmatch(r"[\u3400-\u9fff]+", raw) and len(row["text"]) - size <= 1,
            f"第{n}句字数或标点异常",
        )
        py = row["pinyin"].split()
        require(
            len(py) == size
            and all(re.fullmatch(r"[a-zāáǎàēéěèīíǐìōóǒòūúǔùüǖǘǚǜńňǹḿê]+", p) for p in py),
            f"第{n}句请逐字标带调小写拼音",
        )
        if d.get("mode") != "recite":
            safe_file(row["art"])
        groups = row.get("groups", [2, 3] if size == 5 else [2, 2, 3])
        require(sum(groups) == size and all(type(x) == int and x >= 1 for x in groups), f"第{n}句节奏分组有误")
        row["groups"] = groups
        if "cuts" in row:
            cuts = row["cuts"]
            require(
                len(cuts) == len(groups) - 1
                and all(isinstance(q, (int, float)) and math.isfinite(q) and q > 0 for q in cuts)
                and cuts == sorted(set(cuts)),
                f"第{n}句高亮时间有误",
            )
    scenes = d["scenes"]
    seen = set()
    for row in scenes:
        k = row["id"]
        require(
            re.fullmatch("[a-z][a-z0-9_]{0,40}", k)
            and not re.fullmatch(r"(read|follow|quiz)_\d+", k)
            and k not in seen,
            f"分镜标识非法或重复 {k}",
        )
        seen.add(k)
        if d.get("mode") != "recite":
            safe_file(row["art"])
        if "reveal" in row:
            safe_file(row["reveal"])
            require(k not in BUILTIN, "请把 reveal 用在讲解镜头上")
            require(row.get("delay", 0) >= 0 and row.get("duration", 1.7) > 0, "揭晓时间有误")
        if k in ("follow", "quiz"):
            require(not any(x in row for x in ("audio", "text", "say")), f"{k} 由脚本自动展开，请把讲解放到前一个普通镜头")
        if k not in ("read", "follow", "quiz"):
            require(
                row.get("text", "").strip() and len(row["text"]) <= 36, f"{k} 单句讲稿需要 1 至 36 字，请按意群拆分"
            )
        if k not in BUILTIN:
            require(
                row.get("head")
                and isinstance(row.get("board"), list)
                and 1 <= len(row["board"]) <= 3
                and all(0 < len(x) <= 16 for x in row["board"]),
                f"{k} 请填写小标题及一至三行板书，每行最多 16 字",
            )
        require(
            not row.get("focus") or any(row["focus"] in t for t in row.get("board", [])),
            f"{k} 的 focus 未出现在板书中",
        )
        require(row.get("effect", "none") in FX, f"{k} 音效不支持")
        require(0 <= row.get("gap", 1) <= 60 and 0 < row.get("hold", 5) <= 60, f"{k} 等待时间异常")
        require(
            len(row.get("head", "")) <= 22
            and not any("\n" in row.get(i, "") for i in ("head", "text", "chapter")),
            f"{k} 标题或字幕格式有误",
        )
        require(row.get("motion", "light") in ("light", "petals", "river", "none"), f"{k} 画面动效无效")
        for key in ["glow", "ripple"]:
            if key in row:
                require(len(row[key]) == 2 and all(0 <= v <= 1 for v in row[key]), f"{k} 坐标无效")
    if d.get("mode") == "recite":
        require([s["id"] for s in scenes] == ["read"], "单独朗读仅需 read 镜头")
    else:
        require(
            [r["id"] for r in scenes if r["id"] in BUILTIN] == list(BUILTIN)
            and scenes[0]["id"] == "title"
            and scenes[-1]["id"] == "review",
            "完整课件须依次含 title、read、follow、quiz、review",
        )
        require(scenes[0].get("chapter"), "请为片头写章节名")
    for r in lines + scenes:
        if "audio" in r:
            safe_file(r["audio"])
        require(-50 <= r.get("speed", 0) <= 50, "语速范围为 -50 至 50")
    social = d.get("social")
    if social:
        safe_file(social["portrait"])
        for k in ["red", "douyin", "pinned", "red_cover", "dy_cover"]:
            require(social.get(k, "").strip(), f"缺少 social.{k}")
        require(len(social["red"].splitlines()[0]) <= 20, "建议把本系列小红书标题缩短到 20 字以内")
        require(max(len(social[k]) for k in ["red_cover", "dy_cover"]) <= 15, "请缩短封面副标题")
    return d


def init(path, title):
    safe_file(title)
    require(not path.exists(), "目录已存在，请另取项目名或使用已有 lesson.json")
    path.mkdir(parents=True)
    day = today()
    (path / "media" / day / "voice").mkdir(parents=True)
    seed = {
        "title": title,
        "date": day,
        "number": 1,
        "grade": "",
        "author": "",
        "era": "",
        "sources": [],
        "lines": [],
        "scenes": [],
    }
    dump(path / "lesson.json", seed)
    print(path / "lesson.json")


def read_lesson(path):
    path = path.resolve()
    d = validate(json.loads(path.read_text(encoding="utf-8-sig")))
    media = path.parent / "media" / d["date"]
    return d, media


def requests_for(d):
    for s in d["scenes"]:
        k = s["id"]
        if k in ("follow", "quiz"):
            continue
        if k != "read":
            yield k, s, s["text"], s.get("say", s["text"]), s.get("speed", -7)
            continue
        title = f"{d['title']}。{d['era']}，{d['author']}。"
        yield k, s, title, s.get("say", title), s.get("speed", -18)
        for j, row in enumerate(d["lines"], 1):
            letters = trim(row["text"])
            groups = []
            a = 0
            for b in row["groups"]:
                groups.append(letters[a : a + b])
                a += b
            yield f"read_{j}", row, row["text"], row.get("say", "，".join(groups) + "。"), row.get(
                "speed", -21
            )


def audio_name(req):
    k, row, _, say, rate = req
    if row.get("audio"):
        return row["audio"]
    sig = json.dumps(
        [say, rate, os.getenv(VOICE_ENV[1]), os.getenv(VOICE_ENV[2]), row.get("take", 1)],
        ensure_ascii=False,
    )
    return k + "_" + hashlib.sha256(sig.encode()).hexdigest()[:14] + ".mp3"


def voice_dir(media):
    return media / "voice"


def decode(path):
    samples = np.frombuffer(
        subprocess.check_output(
            [
                FF,
                "-nostdin",
                "-v",
                "error",
                "-i",
                str(path),
                "-vn",
                "-ar",
                str(RATE),
                "-ac",
                "1",
                "-f",
                "f32le",
                "-",
            ]
        ),
        np.float32,
    )
    n = len(samples) // 240
    require(n >= 16, f"{path.name} 语音太短")
    power = np.mean(samples[: n * 240].reshape(n, 240) ** 2, axis=1)
    on = np.flatnonzero(power > 10**-4.7)
    require(len(on) > 5, f"{path.name} 没有有效语音")
    start = max(int(on[0]) - 6, 0)
    finish = int(on[-1]) + 10
    clip = samples[start * 240 : finish * 240].copy()
    clip[:120] *= np.linspace(0, 1, 120)
    clip[-192:] *= np.linspace(1, 0, 192)
    clip *= 0.084 / np.sqrt(np.mean(clip**2))
    return clip, power[start:finish]


def synthesize(req, path):
    import requests

    key, resource, speaker = [os.environ[k] for k in VOICE_ENV]
    body = {
        "user": {"uid": "poetrylesson"},
        "req_params": {
            "speaker": speaker,
            "text": req[3],
            "audio_params": {"format": "mp3", "sample_rate": RATE, "speech_rate": req[4]},
        },
    }
    headers = {
        "X-Api-Key": key,
        "X-Api-Resource-Id": resource,
        "X-Api-Request-Id": str(uuid.uuid4()),
        "Content-Type": "application/json",
    }
    with requests.post(
        "https://openspeech.bytedance.com/api/v3/tts/unidirectional",
        json=body,
        headers=headers,
        stream=True,
        timeout=(10, 60),
        allow_redirects=False,
    ) as resp:
        require(resp.status_code == 200, f"{req[0]} 语音服务状态码 {resp.status_code}")
        result = bytearray()
        for line in resp.iter_lines():
            if not line:
                continue
            item = json.loads(line)
            require(item.get("code") in (0, 20000000), f"{req[0]} 语音错误 {item.get('code')}")
            if item.get("data"):
                result.extend(base64.b64decode(item["data"], validate=True))
    require(len(result) > 1200, "语音响应不完整")
    tmp = path.with_suffix("." + uuid.uuid4().hex + ".mp3")
    tmp.write_bytes(result)
    decode(tmp)
    tmp.replace(path)


def voice(d, media, online=False, only=None):
    folder = voice_dir(media)
    folder.mkdir(parents=True, exist_ok=True)
    todo = list(requests_for(d))
    if only:
        require(not set(only) - {r[0] for r in todo}, "未知配音段落")
        todo = [r for r in todo if r[0] in only]
    for req in todo:
        path = folder / audio_name(req)
        if path.is_file():
            decode(path)
            print(req[0], "已校验", path.name)
            continue
        if not online:
            print(req[0], "待导入" if "audio" in req[1] else "待合成", path.name, req[3])
            continue
        require("audio" not in req[1], f"请导入 {path} 或删除 audio 后再合成")
        require(all(os.environ.get(k) for k in VOICE_ENV), "缺少豆包语音配置，未发起请求")
        synthesize(req, path)
        print(req[0], "已生成", path.name, flush=True)


def pauses(row, sound, power):
    seconds = len(sound) / RATE
    if "cuts" in row:
        require(all(v < seconds for v in row["cuts"]), row["text"] + " 高亮切点超过语音时长")
        return row["cuts"], "手动"
    x = np.diff(np.pad((power < 10**-4.1).astype(int), 1))
    gaps = [
        (a, b)
        for a, b in zip(np.where(x == 1)[0], np.where(x == -1)[0])
        if b - a >= 7 and a > 10 and b + 9 < len(power)
    ]
    ans = []
    estimated = False
    groups = row["groups"]
    for k in np.cumsum(groups)[:-1]:
        pos = float(k) / sum(groups)
        target = seconds * pos
        options = [
            (abs((a + b) / 200 - target), b)
            for a, b in gaps
            if abs((a + b) / 200 - target) < seconds * 0.105
            and b * 0.01 > (ans[-1] if ans else 0) + 0.16
        ]
        if options:
            ans.append(round(min(options)[1] / 100 - 0.04, 3))
        else:
            ans.append(round(target, 3))
            estimated = True
    require(ans == sorted(set(ans)), row["text"] + " 请手动填写 cuts")
    return ans, ("估算，需试听" if estimated else "检测，需试听")


def timeline(d, media):
    sounds = {}
    words = {}
    marks = {}
    events = []
    for req in requests_for(d):
        key, row, txt, _, _ = req
        path = voice_dir(media) / audio_name(req)
        require(path.is_file(), f"缺配音 {path.name}，请先运行 voice 或导入")
        clip, power = decode(path)
        sounds[key] = clip
        words[key] = txt
        if key.startswith("read_"):
            marks[key] = pauses(row, clip, power)
    cursor = 0

    def add(key, style, scene, audio=None, gap=1.0, idx=None):
        nonlocal cursor
        lead = (
            1.55
            if not events
            else 0.58
            if style == "read" and idx is None
            else 0.32
            if idx is None
            else 0.0
        )
        start = cursor / FPS
        play = start + round(lead * FPS) / FPS
        dur = len(sounds[audio]) / RATE if audio else 0
        cursor = math.ceil((play + dur + gap) * FPS - 1e-8)
        events.append(
            dict(
                id=key,
                kind=style,
                start=start,
                t=play,
                end=play + dur,
                stop=cursor / FPS,
                source=audio,
                text=words.get(audio, ""),
                scene=scene,
                index=idx,
                cuts=marks.get(audio, ([], ""))[0],
            )
        )

    for scene in d["scenes"]:
        k = scene["id"]
        kind = k if k in BUILTIN else "card"
        if k not in ("follow", "quiz"):
            add(k, kind, scene, k, scene.get("gap", 4.2 if k == "review" else 1.03))
        if k in ("read", "follow", "quiz"):
            for j, row in enumerate(d["lines"]):
                key = f"{k}_{j+1}"
                if k == "quiz":
                    add(
                        key,
                        k,
                        dict(scene, art=row["art"]),
                        None,
                        scene.get("hold", 4.9 if len(trim(row["text"])) == 7 else 4.0),
                        j,
                    )
                else:
                    gap = 1.35 if j == len(d["lines"]) - 1 else 0.96 if j % 2 else 0.61
                    add(key, k, scene, f"read_{j+1}", gap, j)
    for v in events:
        s = v["scene"]
        if "reveal" in s:
            require(
                v["t"] + s.get("delay", 0) + s.get("duration", 1.7) <= v["stop"],
                v["id"] + " 揭晓动画超出镜头，请增加 gap",
            )
    return events, sounds, marks
