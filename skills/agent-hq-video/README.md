# Agent总部 · 10个AI员工模拟经营办公室 + 派活短视频一键制作

把 10 个 AI 变成一家公司的员工：黄小鸡队长 Muse、蓝鲸鱼 DeepSeek、橙螃蟹 Claude Code、熊猫 WorkBuddy……先建一间能 360° 逛的真 3D 办公室，给每位员工填额度、派一个秀专业能力又好笑的主任务，再把全过程做成竖屏短视频 + 封面 + 各平台发布包，直接发抖音/小红书/B站。

![封面预览](assets/cover-preview.jpg)

## 安装（一键）

```bash
git clone https://github.com/chen13326428293-cpu/claude-skills-jc.git
# Claude Code 用户：
cp -r claude-skills-jc/skills/agent-hq-video ~/.claude/skills/
# Muse 用户：
cp -r claude-skills-jc/skills/agent-hq-video ~/workspace/custom-skills/
```

装好后对你的 AI 代理说一句即可触发，例如：

> 用 agent-hq-video 技能做一个 Agent总部：10个AI员工今晚8点联手上线一款像素小游戏，填好额度派好活，再做成竖屏视频和发布包。

也可以只用脚本自己渲染默认成片：

```bash
cd ~/.claude/skills/agent-hq-video   # 或 ~/workspace/custom-skills/agent-hq-video
pip install -r requirements.txt      # Pillow、numpy；另需系统装 ffmpeg 与 CJK 字体（如 Noto Sans CJK）
python3 scripts/render.py --mode cover --out out/    # 先出封面验证环境
python3 scripts/render.py --mode video --out out/    # 渲染无声视频 1080×1920/59.5s
python3 scripts/make_audio.py --out out/             # 合成 BGM+音效
```

旁白：按 `assets/lines.txt` 逐句合成（edge-tts 在线，或 Piper 离线中文音色），再用 ffmpeg 与画面、BGM 混音，命令示例见 `SKILL.md` 阶段三。

## 你能得到什么

1. **Agent总部空间**：真 3D 办公室（四面墙装饰各就位、轨道相机 360°/缩放/巡查、前墙自动透明），10 位不同物种员工状态机走动（开会/接水/串门/回工位打字），可拎起拖动、轻点开详情派活；成员名单三栏（进度环头像、下次/上次/预告、周/5h%，DeepSeek 余额/今日，WorkBuddy/豆包 ∞）；底部弹层派活（真实模型下拉、推理强度、快速开关）。
2. **派活实况**：每人额度 + 一段专业分工任务，状态进行中，办公室动起来。
3. **竖屏视频**：1080×1920、约 60 秒、中文旁白 + 硬字幕，老板下令→额度亮起→逐个派活→职场小剧场→危机→倒计时上线→评论区互动。
4. **封面与发布包**：9:16 / 3:4 / 16:9 封面，各平台标题/文案/标签/置顶评论直接复制。

## 自定义成员 / 数值 / 任务

- **改数值与任务（脚本）**：复制 `assets/config.example.json` 改成员的 `quota`（额度文案）、`pct`（进度环百分比）、`task`、`gag`（职场梗）、`act`（名牌活动），渲染时加 `--config config.json`。成员 id：`muse/deepseek/gemini/grok/claude/chatgpt/workbuddy/doubao/codex/agy`。
- **改旁白**：编辑 `assets/lines.txt`，格式 `场景id|台词`，短句、口语化。
- **换阵容/换主任务**：直接在触发指令里说清（如「换成 6 人，主任务是今晚把奶茶店救活」），代理按 `SKILL.md` 流程与 `references/` 表格适配；新成员务必给不同物种形象。
- **真实额度**：空间里额度初始待填、不编数字；填你各账号真实值后倒计时每秒跳。视频里用演示值时画面会标注「模拟经营演示」。

## 目录

```
agent-hq-video/
├── SKILL.md                        # 给 AI 代理的完整流程与验收清单
├── README.md                       # 本文件
├── requirements.txt                # Pillow / numpy（另需 ffmpeg + CJK 字体）
├── scripts/
│   ├── render.py                   # PIL 逐帧渲染：--mode video|cover|stills --out --config
│   └── make_audio.py               # 程序合成 BGM+音效（无版权歌曲）
├── assets/
│   ├── lines.txt                   # 旁白稿（场景id|台词）
│   ├── config.example.json         # 成员数值/任务覆盖示例
│   └── cover-preview.jpg           # 封面预览（540×960）
└── references/
    ├── roster-and-models.md        # 10成员物种/模型/专业分工/职场梗表
    └── storyboard.md               # 视频分镜时间轴
```

## 注意

- 发布视频时在各平台发布页勾选「AI生成内容」标识，不勾可能被限流。
- 额度演示值不要当真实数据宣传；换真实值或保留「模拟经营演示」标注。
- 在线 TTS 可能被网络拦截，离线 Piper 是备选；没有旁白时用 BGM+硬字幕并如实说明。
