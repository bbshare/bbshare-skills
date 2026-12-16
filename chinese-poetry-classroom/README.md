# chinese-poetry-classroom：水墨古诗课堂 AI Skill

`chinese-poetry-classroom` 是一个面向 Claude Code、Codex 和其他 AI Agent 的
小学语文古诗课堂视频制作 Skill。它将古诗备课、注音范读、逐句讲解、课堂互动、
节奏跟读、看图背诵、字幕、封面和发布文案组织成一套可复用的内容生产流程。

## 能做什么

- 制作 1080p 横版水墨古诗课堂视频
- 生成独立的注音朗读版和跟读练习内容
- 支持五言、七言四句和八句古诗的标准版式
- 根据 lesson.json 自动生成时间轴、字幕、课堂讲稿和使用说明
- 生成小红书、抖音发布文案、封面文案和置顶评论
- 使用随技能提供的中文字体和许可文件进行稳定排版
- 支持导入已有配音，也支持通过环境变量配置的豆包语音服务合成配音
- 生成课堂混音、分镜预览、成片校验报告和交付压缩包

适用场景包括小学古诗课件、古诗朗读视频、语文教学短视频、亲子共读内容、
教师备课材料和古诗词知识内容生产。

## 快速安装

将技能目录复制到你的 Agent 技能目录：

```bash
git clone https://github.com/bbshare/bbshare-skills.git
cd bbshare-skills

# Codex
mkdir -p ~/.codex/skills
cp -R chinese-poetry-classroom ~/.codex/skills/

# Claude Code
mkdir -p ~/.claude/skills
cp -R chinese-poetry-classroom ~/.claude/skills/
```

安装后可以直接提出类似请求：

```text
请用 chinese-poetry-classroom 制作一期《望庐山瀑布》水墨古诗课，附注音朗读版、封面和两平台文案。
```

## 公开案例

仓库提供了三组可直接查看的古诗课堂视频案例，媒体采用开源字体版输出，并附带字幕、讲稿和课堂使用说明。点击封面即可打开完整视频。

### 《悯农（其二）》

[![《悯农（其二）》水墨古诗课堂视频](./examples/minong-qier/media/20261216/cover.jpg)](./examples/minong-qier/media/20261216/classroom.mp4)

[课堂版](./examples/minong-qier/media/20261216/classroom.mp4) · [注音朗读](./examples/minong-qier/media/20261216/phonetic-reading.mp4) · [动画朗诵](./examples/minong-qier/media/20261216/animated-recitation.mp4) · [案例说明](./examples/minong-qier/README.md)

### 《枫桥夜泊》

[![《枫桥夜泊》水墨古诗课堂视频](./examples/fengqiao-yebo/media/20261216/cover.jpg)](./examples/fengqiao-yebo/media/20261216/classroom.mp4)

[课堂版](./examples/fengqiao-yebo/media/20261216/classroom.mp4) · [注音朗读](./examples/fengqiao-yebo/media/20261216/phonetic-reading.mp4) · [水墨动画朗诵](./examples/fengqiao-yebo/media/20261216/ink-recitation.mp4) · [案例说明](./examples/fengqiao-yebo/README.md)

### 《泊船瓜洲》

[![《泊船瓜洲》水墨古诗课堂视频](./examples/bochuan-guazhou/media/20261216/cover.jpg)](./examples/bochuan-guazhou/media/20261216/classroom.mp4)

[课堂版](./examples/bochuan-guazhou/media/20261216/classroom.mp4) · [注音朗读](./examples/bochuan-guazhou/media/20261216/phonetic-reading.mp4) · [案例说明](./examples/bochuan-guazhou/README.md)

## 依赖

基础渲染需要：

- Python 3.11 或更高版本
- Pillow
- NumPy
- ffmpeg 和 ffprobe

以下功能按需使用：

- `requests`：在线调用豆包语音服务
- `reportlab`：生成带嵌入字体的练习单或 PDF 教学材料
- 本地已有配音：可跳过在线语音服务

安装 Python 依赖：

```bash
python3 -m pip install pillow numpy requests reportlab
```

确认外部工具：

```bash
ffmpeg -version
ffprobe -version
```

脚本会从系统 PATH 查找 ffmpeg 和 ffprobe。`doctor` 命令可以检查运行环境、
字体完整性和可选语音配置。

## 基本工作流

将 `S` 设置为当前 Skill 的实际目录，将 `ROOT` 设置为你自己的古诗项目工作区：

```bash
S="/path/to/chinese-poetry-classroom"
C="$S/scripts/classroom.py"
ROOT="/path/to/your/poetry-projects"
P="$ROOT/望庐山瀑布"

python3 "$C" doctor
python3 "$C" init "$P" 望庐山瀑布
python3 "$C" check "$P/lesson.json"
python3 "$C" preview "$P/lesson.json" --run 试排01
python3 "$C" build "$P/lesson.json" --run 成片01
python3 "$C" verify "$P/lesson.json" --run 成片01
```

`init` 只创建项目骨架。完成备课后，按照 `references/workflow.md` 填写
`lesson.json`、准备图片和配音，再运行预览、渲染和验收命令。

只制作注音朗读版时：

```bash
python3 "$C" recite "$P/lesson.json" --run 朗读01
```

在线合成缺失配音前，需要在当前 shell 中设置以下环境变量：

```bash
export DOUBAO_SPEECH_API_KEY="your-api-key"
export DOUBAO_RESOURCE_ID="your-resource-id"
export DOUBAO_SPEAKER_ID="your-speaker-id"
python3 "$C" voice "$P/lesson.json" --online
```

请勿将真实凭据写入 lesson.json、脚本、日志或 Git 仓库。在线语音调用可能产生
费用和额度消耗，请先确认服务账户和使用范围。

## 输入和输出

每一期古诗使用一个独立项目目录，核心输入是 `lesson.json`。图片和配音放在：

```text
项目目录/
├── lesson.json
└── media/
    └── YYYYMMDD/
        ├── *.png
        └── voice/
            └── *.mp3
```

渲染后的版本目录包含视频、字幕、时间轴、讲稿、课堂使用说明、封面、发布文案
和验片报告。项目媒体按日期保存，方便保留旧版本和复查来源。

## 文档入口

- [`SKILL.md`](./SKILL.md)：触发条件、课堂结构、制作规则和验收标准
- [`references/workflow.md`](./references/workflow.md)：lesson.json 字段、命令和完整流程
- [`references/teaching.md`](./references/teaching.md)：教学互动、画面设计和发布建议
- [`assets/example.json`](./assets/example.json)：七言古诗配置示例
- [`assets/fonts/来源.md`](./assets/fonts/来源.md)：字体来源、授权和校验说明

## 字体授权

仓库内的字体来自 Google Fonts 相关项目，包含 SIL Open Font License 1.1 文本：

- Zhi Mang Xing，志莽行书
- Ma Shan Zheng，马善政毛笔楷书
- Noto Sans SC
- Poetry Sans SC，由随附的 Noto Sans SC 文件生成，用于 PDF 排版

字体文件、许可文本和哈希清单需要成套保留。详细来源和授权边界请查看
[`assets/fonts/来源.md`](./assets/fonts/来源.md)。

## 发布注意事项

- 原诗、作者、朝代、教材版本和拼音需要在交付前核对
- 史实、传说和艺术演绎需要明确区分
- 合成语音和合成图像需要按发布平台要求进行声明
- 样例项目中的来源链接应保持可追溯
- 不要将配音服务凭据、Cookie、登录态、原始音轨或临时缓存提交到仓库

## License

本 Skill 的脚本、文档和原创流程按仓库根目录的许可证发布。随附字体遵循各自的
SIL Open Font License 1.1 文本，字体授权与本 Skill 的代码授权相互独立。
