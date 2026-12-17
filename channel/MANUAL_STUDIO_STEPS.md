# MANUAL STUDIO STEPS — API 代劳不了 / 必须人工拍板

> 一页纸清单。脚本（`src/publish_youtube.py`）只做离线校验、dry-run 预览与（授权后的）上传；
> 下面每一条都要人在浏览器 / Studio 里完成。**未完成前不要把视频从 Private 切 Public。**

## A. 一次性准备（只做一次）

1. **GCP 项目**：开通 *YouTube Data API v3*，创建 OAuth 客户端（Desktop app），下载 client secret。
   放到 `~/.config/tubeforge/youtube_client_secret.json`（或用环境变量 `TUBEFORGE_YOUTUBE_CLIENT_SECRET` 覆盖），
   并 `chmod 600`。**密钥永不进仓库 / argv / 日志。**
2. **手机号验证频道**：YouTube 要求账号完成手机号验证才能上传自定义封面；未验证时 `thumbnails.set` 会失败。
3. **频道身份**：频道名、`@handle`、头像（`channel/avatar_800x800.png`）、横幅（`channel/banner_2560x1440.png`）
   在 Studio 手动填 / 上传（handle 可用性只有 Studio 能查）。
4. **频道简介 / 关键词 / 默认语言 / 国家**：Studio 手动填（文案见 `channel/channel_profile.md`）；
   `--apply-channel-branding` 默认只打印 diff，本机无本地 discovery schema 时拒绝写入。

## B. 每期上传后（EP01 现在就差这些）

5. **授权**：`python3 src/publish_youtube.py --episode <EP> --auth`（浏览器授权，token 落
   `~/.config/tubeforge/youtube_token.json`，0600，脚本不打印内容）。
6. **上传**：`python3 src/publish_youtube.py --episode <EP> --upload --privacy private`
   （默认 private；断点续跑自动跳过已完成步骤；同 MD5 已上传会拒绝重复建视频）。
7. **Content ID / 版权检查**：Studio → *Checks*，确认 BGM（CC0，Wikimedia Commons）**没有 Content ID claim**；
   若有，按 EP01 `publish_kit.md` 的预案换曲或 `--no-bgm` 重渲。
8. **AI 披露开关**：Studio → *Altered or synthetic content* 手动勾选。
   （脚本**不盲写** `status.containsSyntheticMedia`：本机没有已安装的 discovery schema，无法确认字段是否存在。）
9. **片尾卡片 / 结束画面**：API 无法创建结束画面，必须在 Studio 里手动加（EP01 片尾已预告 EP02）。
10. **字幕取舍**：是否上传 `subtitles.srt` 由人决定（`--upload-captions`）。EP01 画面**未烧录**字幕
    （只有一条 mov_text 软字幕轨），上传 SRT 不会双层重叠；上传前请自行复核。
11. **广告适宜性 / 儿童内容**：Studio 的 ad-suitability 与「是否为儿童设计」最终由人确认
    （脚本固定 `selfDeclaredMadeForKids=false`，不替人勾选儿童内容）。

## C. 发布决策（只有人能拍板）

12. **何时从 Private 切 Public**：脚本永不默认 public；切换时机、是否定时发布由用户决定。
13. **播放列表归属与可见性**：系列播放列表（`channel_profile.md` §5）建好后，确认 EP01 是否进「Math of Money: Visual Simulations」。

---

**离线已核实（本次 dry-run）**：视频 1920×1080 / h264 + aac / 527.8 s / MD5 `03c37263bc64c6a668ae69d4caf8e212`；
标题 68 字符；简介 1777 B；标签估算 208/500；章节 8 条；封面 16:9 且 < 2 MB；SRT 135 条无重叠。
**未核实**：categoryId 映射、quota 单位、handle 规则、内嵌字幕轨是否被 YouTube 自动导入、`containsSyntheticMedia` 可写性。
