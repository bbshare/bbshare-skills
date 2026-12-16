# 运行与数据约定

以下命令在本机工作区执行。若安装到了其他目录，将 S 设为当前 SKILL.md 所在目录。内置脚本适配本机 macOS、Python 3.11、Pillow、NumPy、requests、ffmpeg 和 ffprobe。不依赖旧课脚本、编译库或其他本地视频技能。

## 开始一期

```sh
S="/path/to/chinese-poetry-classroom"
C="$S/scripts/classroom.py"
ROOT="/path/to/your/poetry-projects"
P="$ROOT/望庐山瀑布"
python3 "$C" doctor
python3 "$C" init "$P" 望庐山瀑布
```

已有项目跳过 init。命令只创建项目骨架。Codex 负责备课核对、填写 lesson.json、准备插画、撰写本期讲稿和发布内容。不要把骨架当作成品。按需对照 [七言四句样例](../assets/example.json)。样例是用已录素材制作的短课，数据完整，素材文件独立存储。本期需要新配置，保留用户对旧课的手工修改。

## 配置 lesson.json

采用 UTF-8 JSON。所有插画和音频引用均为文件名，横图与竖图在项目 media/YYYYMMDD 下，录音在该日期目录下的 voice 子目录。不要填绝对路径。文件名可含中英文、数字、空格、下划线、点和连字符。

- 基础信息为 title、era（如唐、宋）、author、grade（如六年级语文）、number（正整数）、date（上海日期八位字符串）。sources 为已查证依据数组，每项填写 name、url（直接链接或可定位页码）、note。credits 如实说明插画、声音等的来源。
- lines 每句一项。text 用原字原标点，句内不空格。pinyin 每字一个带调音节，半角空格分隔，不写标点。art 指向这一句背诵时的配图。groups 为节奏数组，五言默认 [2,3]，七言默认 [2,2,3]。cuts 可选，单位为相对去静音后句首的秒数，填写后面每组开始的位置。例如 [0.86,1.73]。换录音时删除旧 cuts，先用自动检测再核对。仅能自动查音节数量、格式和节奏结构，字音依据由 Codex 另核。
- scenes 是有序镜头数组。每镜 id 用小写英文开头，允许数字和下划线，不能重复。art 为横图，night 为深底浅字开关。chapter 非空时开启一章，首个镜头必须有章节名。gap 为语音结束后等待秒数。普通讲解镜头填写 head、board（1 至 3 行，每行不超过 16 字）、text（单次口播与字幕，最长 36 字）。需要更长讲解就用多个连续镜头，避免重复同一句。focus 可指定要着色的板书子串，accent 可用十六进制色值，seal 可写一个字。题字和朗读页的原诗从 lines 自动排版。
- 保留五个特殊镜头，按下表顺序插入。其他 id 均为讲解镜头。不要把有声讲解写进 follow 或 quiz，可在它们前面加一个普通镜头。需要开篇情境、解诗题、逐联解释、细读、情感和练习过渡时分别写入相应讲解镜头。

| id | 脚本行为 | 写作要点 |
| --- | --- | --- |
| title | 片头、标题、作者、年级 | 必须排第一，text 写导语，head 可放主问题 |
| read | 从题目作者开始，到最后一句，生成注音版 | 不必重复诗文，此处的 audio 或 say 只替代报题与作者 |
| follow | 重用分句录音并显示停顿斜线 | groups 和 cuts 随每行变化，分组高亮 |
| quiz | 逐张显示配图及前两个提示字 | art 作默认关联，逐句使用 lines.art，hold 控制每句秒数 |
| review | 最后完整原诗 | text 写核对或开放题，gap 给足回读时间 |

- 动效字段可选。motion 支持 light、river、petals、none，zoom 用 in 或 out。glow 和 ripple 为横纵坐标数组，均取 0 至 1，对准实际灯月与倒影。effect 支持 river、wind、birds、bell、none。按场景选用，避免每镜都发声。普通镜头可用 reveal 指向配对画稿，delay 从口播起点计算，duration 为揭示用秒数，两者之和应落在镜头内。提问和答案拆开写，保留猜想时间。其他需要定制的动态效果放到本期工程扩展。
- tips 为课堂提示字符串数组。完整系列填写 social，含 portrait、red_cover、dy_cover、red、douyin、pinned。portrait 使用独立竖图，两个封面副标题各不超过 15 字。red 首行标题控制在 20 字内。发布文案可加入转义换行。明确只需教学材料时可省略 social。不要虚构已发布或学员数据。
- tips、red、douyin、pinned 可写时间占位符，例如 {read}、{read_1}、{blank+4.6}、{follow_1}、{quiz_1}，按本镜配音开始时间加秒数生成分秒。自动展开的读、跟读、背诵镜头按 1 起编。暂停建议要落在实际留白里。新课不复用前期秒数。

## 配音与渲染

```sh
L="$P/lesson.json"
python3 "$C" check "$L"
python3 "$C" voice "$L"
```

check 检查结构和缺件，输出缺件清单时仍可继续备料。voice 默认仅预检。已有录音用 audio 指定文件名，解码得到 24 kHz 单声道并削去两端多余静音。新课没有录音时删去样例 audio，朗读原文与字幕保持一致。可用 say 仅调整发音与停顿，speed 支持 -50 到 50。默认报题 -18、诗句 -21、讲解 -7。take 改为新整数可以局部重录。

沿用用户配置好的豆包服务时，使用环境里的 DOUBAO_SPEECH_API_KEY、DOUBAO_RESOURCE_ID、DOUBAO_SPEAKER_ID，不显示、不记录凭据。在线调用可能消耗语音额度，仅在用户授权范围内进行。仅 voice --online 会联网，只合成缺失且未指定 audio 的片段。建议先验题目及多音字，再补齐余句。

```sh
python3 "$C" voice "$L" --online --only read read_1
python3 "$C" voice "$L" --online
python3 "$C" preview "$L" --run 试排01
python3 "$C" build "$L" --run 成片01
python3 "$C" verify "$L" --run 成片01
```

网络或额度异常先查失败片段，修正原因后复用缓存。服务拒绝或计费状态不明时停止反复请求。手工导入音频不会随讲稿变更自动更新，修改讲稿后要核对绑定。普通合成、混音与渲染不导入 faster_whisper。如需该库转写，请遵循当前 Agent 客户端的 faster-whisper 运行规范，并使用对应的 Python 启动器加载脚本。若启动器报告共享内存受限，按当前运行环境的权限流程重试。不要绕过 OpenMP 保护。

preview 和 build 各写入日期目录下独立的新版本，不覆盖旧文件。检查分镜 JPG、两张竖封面、课堂混音.wav、timeline.json 中的 marks、章节与发布时点。试听里发现多字、漏字或切点偏移，要回到句子修复。build 自带全片检测和打包，verify 用于同一配置的复检。检查报告中的 review_holds、音量、黑帧，抽看实际导出画面。ZIP 仅放本期成品，不含凭据、缓存、字体和脚本。完整发布素材放在同一目录，用户能单取文件。

只要一项时，直接复用已有成片或调用脚本中相应函数。封面由 ink.Stage.covers 生成，发布文案由 Codex 写作并可用 output.fmt 套入已知时间轴。只要注音朗读版时，直接运行 python3 "$C" recite "$L" --run 朗读01。可使用完整配置，或用 mode 设为 recite 的精简配置，只保留基础信息、sources、lines 和一个 read 镜头，lines 可省略 art。它只需要题目作者和各诗句的音频、read 底图。特殊工程不要破坏其他课的默认流程。

## 字库复核

脚本从随技能打包的 assets/fonts 读取锁定字库和许可，来源见 [字体说明](../assets/fonts/来源.md)。项目中另存脚本时一并保留 scripts/poetry_fonts.py 及相邻的 assets/fonts 目录。执行 doctor 检查哈希和字体名，执行 check 检查课题、诗文、拼音。动画朗诵独立镜头调用 brush。制作 PDF 时先用 register_worksheet() 注册字库，Canvas 指定 initialFontName='kai'，排版前调用 worksheet_role。验收时检查 PDF 的字体子集及 ZIP 内文件。旧课单独重排，即使源模板更新也不要把存量文件标成新版。
