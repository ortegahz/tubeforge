---
name: youtube-upload
description: |
  在 tubeforge 工程里把一期视频真正上传到 YouTube 的规程：发布前强校验（manifest）→ 离线 --dry-run → OAuth 授权 →
  断点续传上传 → 封面 / 播放列表 / 字幕补传 → 幂等与人工放行闸门，以及代理、手机号验证、AI 披露字段等常见坑。
  Load this skill whenever the user says 上传到 YouTube / 传视频 / 补封面 / 建播放列表 / OAuth 授权 / dry-run 跑一遍上传 /
  为什么被 403 / 会不会重复上传, or asks to run, debug, or extend src/publish_youtube.py or src/generate_channel_art.py.
  Do NOT use it to decide the channel niche / name / handle (user-owned facts kept in manu/memory), to call paid generation
  APIs, to render or download media, or to change git remotes / credentials.
---

# youtube-upload —— YouTube Data API v3 上传规程

> **定位**：本 skill 讲「**怎么传**」。
> 「频道定位 / 平台规则 / 上次传了什么」属**事实层** ⇒ 写 `manu/memory/`（尤其 `records/<YYYYMMDD>.md`），**不写在这里**。
> 不可协商约束见 `manu/memory/rules.md`（本文件只引用条目号，不复制铁律原文）。

---

## 1. 适用 / 不适用

| 适用 | 不适用 |
|:--|:--|
| 把一期成片传上 YouTube（视频 / 封面 / 播放列表 / 字幕） | 决定频道名 / `@handle` / 赛道 / 变现（用户决定） |
| 上传前强校验 ＋ `--dry-run` 预览 payload 与 quota | 生成 / 渲染 / 下载媒体（走 `yt-video-producer` 与外部 skill） |
| OAuth 授权、token 刷新、代理排障 | 改 git 远端 / 凭据管理（用户侧） |
| 断点续跑、幂等、防重复上传 | 复盘取数（无 analytics 授权） |

## 2. 前置（缺一项就别开始）

1. **凭证**（不入库；文件 600 / 目录 700）：
   - `~/.config/tubeforge/youtube_client_secret.json` —— GCP **桌面应用** OAuth 客户端（顶层键 `installed`）
   - `~/.config/tubeforge/youtube_token.json` —— `--auth` 生成（Testing 状态约 7 天过期，失效重跑 `--auth`）
   - 可用环境变量覆盖：`TUBEFORGE_YOUTUBE_CLIENT_SECRET` / `TUBEFORGE_YOUTUBE_TOKEN`
   - **绝不打印 / 贴出内容**；报告里只写路径与 `exists=True/False`。
2. **依赖**（只在 `--auth` / `--upload` / `--update-metadata-only` / `--apply-channel-branding` 需要）：
   `python3 -m venv .venv-upload && .venv-upload/bin/pip install -r requirements-upload.txt`
   系统 python 无 `ensurepip` 时：`python3 -m venv --without-pip .venv-upload` ＋ 外部 `pip --python .venv-upload/bin/python install -r requirements-upload.txt`。
   **不升级渲染依赖**；`--build-manifest` / `--dry-run` 零 Google 依赖。
3. **代理**：本机需 `https_proxy`（例 `http://127.0.0.1:10808`）；`no_proxy` 必含 `localhost,127.0.0.0/8`（OAuth 本地回调不能走代理）。
   🔴 **httplib2 走代理必须装 `PySocks`**：`ProxyInfo.isgood()` 依赖 `socks` 模块，缺它时**不报错、静默直连并超时**。
4. **账号**：手机号验证（Studio → 设置 → 频道 → 功能使用资格 → 中级功能），否则 `thumbnails.set` 403。
5. **episode 目录**：`--episode` **必填**且用**绝对路径**（EP01 在仓库外：`cache/ep01_sequence_risk`）。

## 3. 标准流程（每步可复制）

```bash
cd tubeforge
EP=/abs/path/to/cache/ep01_sequence_risk

# 0) 只校验 + 生成 manifest（离线；不写 upload_state.json）
.venv-upload/bin/python src/publish_youtube.py --episode "$EP" --build-manifest --dry-run

# 1) 首次授权（浏览器；选测试用户；未验证应用点 高级 → 前往）
.venv-upload/bin/python src/publish_youtube.py --episode "$EP" --auth

# 2) 人工放行后上传（默认 private；resumable 断点续传）
.venv-upload/bin/python src/publish_youtube.py --episode "$EP" --upload --privacy private

# 3) 只改元数据 / 封面（不重传视频、**不改动可见性**）
.venv-upload/bin/python src/publish_youtube.py --episode "$EP" --video-name ep02_final.mp4 --upload --update-metadata-only

# 4) 需要时才传外挂字幕（默认关闭）
.venv-upload/bin/python src/publish_youtube.py --episode "$EP" --upload --upload-captions
```

**放行闸门**：`--upload` 前必须把 dry-run 的 payload 摘要贴给用户并拿到明确「可以上传」；无凭证就停在 dry-run，**不伪造成功**。

## 4. 硬约束（对应 `rules.md` 条目号）

- **上传前须先过成片多 agent 审核闸门**（`yt-video-producer` §6.1 ＋ `references/multi-agent-review.md`）：
  `MiniMax-M4` / `MiniMax-M3.1-Flash` / `DeepSeek-Flash` 三方独立审同一份交付件，主 M4 综合裁定；
  **三方全 PASS 且无阻断项才放行**；任一方 FAIL ⇒ 修完 ＋ 块级重渲后**第二轮复审**。
- 默认 `privacyStatus=private`，只接受 `private|unlisted`，**禁止默认 public**（三）。
- 黑名单：文件名含 `_nobgm` / `_v1` / `draft` / `tmp` 的视频一律拒绝（防误传旧版）。
- 幂等：`upload_state.json` 记录 md5 / `video_id` / privacy / 各步骤 done / 时间戳；同 MD5 已有 `video_id` ⇒ **拒绝新建**（`--force-new-video` 才新建），但允许续跑封面 / 字幕 / 播放列表。
- `--build-manifest` / `--dry-run` **不写** `upload_state.json`。
- **改已上线视频的外包装（标题 / 简介 / 标签 / 封面）⇒ 只发 snippet，不动可见性、不重传视频**：
  `--upload --update-metadata-only`（该路径不写 `status.privacyStatus`，改完回读线上可见性写进 `upload_state.json`）；
  封面上传走 `thumbnails.set`，覆盖同一 video_id，不新建视频。
- 密钥永不进 argv / 日志 / 仓库 / memory / 文档（七）；`.gitignore` 已屏蔽 `*client_secret*.json` / `*token*.json` / `secrets/` / `*.pem`。
- 不 commit / push / 改 git 配置（十一）。

## 4.1 简介按期定制（多期共用一个上传脚本）

简介里的「如实说明」「画面工具链」两句**不要写死在脚本里**：

* `publish_kit.md` 新增两个**可选**小节：`## Chart note`（该期画面与叙述不一致时如实标注）、`## Visuals`（画面工具链，如「HTML/CSS/SVG + Canvas 2D」）；
* 缺省时脚本回落到 EP01 的原文 ⇒ **EP01 的简介输出逐字节不变**（回归验证过）；
* EP01 专属的「必须出现 S&P 500 / Damodaran / Minneapolis 来源」这组硬要求，**只在该期确实引用历史行情数据时生效**
  （按 kit 文本判定）⇒ 不引用历史行情的一期（纯数学模拟）不会被迫写假声明。
* 纯数学 / 模拟类一期 ⇒ `## Chart note` 里如实说明「哪段是模拟、哪段是假设情景」，别让免责声明变成空话。

## 5. manifest 强校验（`--build-manifest` 逐条报 ok / error / warn）

视频存在 ＋ 文件名 ＋ `ffprobe`（分辨率 / 时长 / 编码 / 音频轨）＋ 整文件 MD5；title ≤ 100 字符（A/B 备选只在 `title_alternatives`，**不进上传字段**）；description ≤ 5000 **字节**（前两行钩子 ＋ 章节 ＋ 数据来源 ＋ BGM 归属 ＋ 免责 / AI 披露）；章节从 `00:00` 起、≥ 3 个、升序、间隔 ≥ 10 s、末章 < 总时长；tags 去重 / 去 `#` / 合计 ≤ 500；`categoryId`（27 或 28，理由写进 manifest）；`defaultLanguage` / `defaultAudioLanguage` / `selfDeclaredMadeForKids`；封面 16:9 且 < 2 MB（超出自动压成 `thumbnail_upload.jpg`）；SRT UTF-8、无空轴 / 倒序 / 重叠；播放列表规划。

## 6. 常见坑（按踩过的顺序）

| 现象 | 原因 | 处理 |
|:--|:--|:--|
| `captions.insert` 报 403 `insufficient authentication scopes`（视频 / 封面 / 播放列表都正常） | `captions.insert` 只接受 `youtube.force-ssl` / `youtubepartner` scope（见 youtube.v3 discovery），而老 token 只授了 `youtube.upload` + `youtube` | 脚本 `SCOPES` 已含 `youtube.force-ssl`；**老 token 必须重新 `--auth` 一次**（浏览器点授权）拿到新 scope 的 token，再 `--upload --upload-captions`（幂等：只补字幕，不重传视频）|
| 只读调用 `TimeoutError: timed out`（栈里 `sock.connect((host, 443))`） | httplib2 缺 `socks` ⇒ 静默直连、绕过代理 | 装 `PySocks`（已写进 `requirements-upload.txt`）；用 `channels.list(mine=True)` 只读验证 |
| `thumbnails.set` 403 `doesn't have permissions to upload and set custom video thumbnails` | 账号未做手机号验证 | Studio 验证后重跑 `--upload`（会跳过视频，只补封面 / 播放列表）；或 Studio 手工传 |
| `status.containsSyntheticMedia` 回读不到 | API 不回显该字段 | 以 Studio「Altered or synthetic content」开关为准；不要因为读不到就反复 update |
| 未审核的 OAuth 项目 | 上传被锁 `private` | 传完进 Studio 手动改可见性 |
| 封面 / 播放列表在 Studio 手工做完后，脚本状态仍显示未完成 | `upload_state.json` 不会自动感知 | 手工完成后把对应步骤标记 done；否则再跑 `--upload` 会把视频**重复**加入播放列表 |
| episode 目录只读（后台会话沙箱） | 只有 workdir 可写 | 用 `--manifest-out` 落到可写目录，或在主会话跑 |
| `--episode` 报路径不存在 | EP01 在仓库外 | 用绝对路径 |
| **只改元数据后，线上可见性被改回 private** | 旧实现把 `status.privacyStatus` 一并写回，而 `--privacy` 默认 private | 2026-12-22 起该路径**只发 snippet**（不写 status）并回读线上可见性；用 `--update-metadata-only` 即可，**不要**手写 `part="snippet,status"` |
| 刷新 token 报 `invalid_scope: Bad Request` | 旧 token 的 scope 与脚本 `SCOPES` 不一致 | 换用带三 scope 的 `youtube_token_v2.json`（或 `export TUBEFORGE_YOUTUBE_TOKEN=~/.config/tubeforge/youtube_token_v2.json`） |

## 7. 频道包装资产（`src/generate_channel_art.py`）

```bash
python3 src/generate_channel_art.py --name 'Math of Money' --outdir ../cache/tubeforge/channel_art/final
python3 src/generate_channel_art.py --name 'Math of Money' --initials '' --outdir ../cache/tubeforge/channel_art/final_logo   # 不印首字母
```

- 产物：`avatar_800x800.png` / `avatar_circle_preview.png` / `banner_2560x1440.png` / `banner_safe_area_preview.png`；自检会打印头像内容最大半径（安全 340 / 裁切 400）与横幅内容 bbox 是否落在 1546×423 安全区。
- 频道名 / `@handle` / 头像 / 横幅 / 简介 **API 改不了或需人工拍板** ⇒ 清单见 `channel/MANUAL_STUDIO_STEPS.md`；`--apply-channel-branding` 默认只打印 diff，需 `--confirm-channel-write` 才写，且本机无本地 discovery schema 时 fail-closed。
- 名称 / 标识名 **14 天内各只能改 2 次** ⇒ 定名前不发布。
- 头像首字母要过一遍语义（例：`Math of Money` → MOM），不合适就用 `--initials ''` 的纯图形版。
- 🔴 **图片不入库**（rules 六）：PNG 一律渲染到 `cache/`（本工程 `<workspace>/cache/tubeforge/channel_art/`，gitignored），
  仓库内只留 `channel/ASSETS.md`（尺寸 / 校验数值 / 现存路径 / 重渲命令）与文本源；**不保存图片本身**。

## 8. 验收 / 自检

```bash
python3 -m unittest discover -s tests                # 含上传脚本 59 条
python3 manu/tools/check_memory.py                   # memory / skill / 零数据闸门
bash manu/skills/install_project_skills.sh --check   # skill 双部署 md5
```

## 9. 边界

- 不替用户决定频道名 / handle / 赛道 / 是否公开；不打印任何 token / secret / PAT。
- 不改 git 远端与凭据；不 pip install 到系统环境（只进 `.venv-upload`）。
- 真实上传后，事实写 `manu/memory/records/<YYYYMMDD>.md`（上传当时的元数据快照、`video_id`、隐私、未核实项），**不写进本 skill**。
