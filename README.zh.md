[English](README.md) · [한국어](README.ko.md) · [中文](README.zh.md)

# media-downloader-mcp

一个本地 MCP 服务器，把 [model-compose](https://github.com/hanyeol/model-compose) 工作流暴露为 MCP 工具，让 Claude 等 MCP 客户端把 YouTube、Vimeo、SoundCloud 等 [yt-dlp 支持的网站](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)上的视频和音频保存到你的电脑上，并以文本形式获取字幕。

## 快速开始

| 工具 | 何时需要 | 位置 |
| :---: | :---: | --- |
| [uv](https://docs.astral.sh/uv/) | 始终 | `PATH`。 |
| [Git](https://git-scm.com/) | 始终 | `PATH`。 |
| [ffmpeg](https://ffmpeg.org/) | 始终 | `PATH`。 |
| Google Chrome | 需要登录的网站 | 安装即可，也可用 `MEDIA_DOWNLOAD_BROWSER_CHANNEL` 选择其他浏览器。 |

用下面的命令安装，然后打开新终端让 `PATH` 生效。

```bash
# macOS
brew install uv git ffmpeg
brew install --cask google-chrome
```

```bash
# Debian 和 Ubuntu
curl -LsSf https://astral.sh/uv/install.sh | sh
sudo apt update && sudo apt install git ffmpeg
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo apt install ./google-chrome-stable_current_amd64.deb
```

```powershell
# Windows
winget install astral-sh.uv
winget install Git.Git
winget install Gyan.FFmpeg
winget install Google.Chrome
```

先用空输入运行一次服务器，让 uvx 下载服务器及其依赖包。

> 提前下载好依赖包，首次连接才不会超时。

```bash
# macOS 和 Linux
uvx --from git+https://github.com/MindrLabs/media-downloader-mcp@v0.3.10 media-downloader-mcp < /dev/null
```

```powershell
# Windows
cmd /c "uvx --from git+https://github.com/MindrLabs/media-downloader-mcp@v0.3.10 media-downloader-mcp < NUL"
```

在 MCP 客户端配置中注册服务器。

```json
{
  "mcpServers": {
    "media-downloader-mcp": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/MindrLabs/media-downloader-mcp@v0.3.10",
        "media-downloader-mcp"
      ],
      "env": {
        "MEDIA_DOWNLOAD_DIRECTORY": "~/Downloads/media",
        "MEDIA_DOWNLOAD_BROWSER_PROFILE": "/absolute/path/to/browser-profile"
      }
    }
  }
}
```

在 Claude Code 中用一条命令即可注册。

```bash
claude mcp add media-downloader-mcp -e MEDIA_DOWNLOAD_DIRECTORY=~/Downloads/media -- uvx --from git+https://github.com/MindrLabs/media-downloader-mcp@v0.3.10 media-downloader-mcp
```

如果客户端报错 `spawn uvx ENOENT`，就把 `which uvx`（macOS 和 Linux）或 `where.exe uvx`（Windows）输出的绝对路径填进 `command`。

升级时把客户端配置和空输入运行命令中的标签换成新版本，再运行一次空输入运行命令。网站改版后需要最新的 yt-dlp 时，先退出客户端，运行 `uv cache clean` 和空输入运行命令，再重新启动客户端。

## 流程

```text
MCP 客户端 ──stdio──> model-compose (mcp-server 控制器)
                          │
                          ├─ download_media     → yt-dlp ──成功──> file-store (local)
                          │                          ├─需要登录──> 打开 Chrome → 重复（收集 Cookie → yt-dlp）最多 30 次 → file-store (local)
                          │                          └─其他错误──> 重试 yt-dlp → file-store (local)
                          └─ fetch_subtitles    → yt-dlp ──成功──> 字幕文本
                                                     ├─需要登录──> 打开 Chrome → 重复（收集 Cookie → yt-dlp）最多 30 次 → 字幕文本
                                                     └─其他错误──> 重试 yt-dlp → 字幕文本
```

## 工具

| 工具 | 输入 | 默认值 | 示例 | 输出 |
| :---: | --- | --- | --- | --- |
| `download_media` | `url` | | | `file_url` |
| `download_media` | `format` | `mp4` | 视频为 `mp4`、`webm` 或 `mkv`，仅音频为 `mp3`、`m4a`、`opus`、`flac` 或 `wav` | `file_url` |
| `fetch_subtitles` | `url` | | | `text` |
| `fetch_subtitles` | `language` | `en` | ISO 639-1 | `text` |

文件以 `<run_id>.<扩展名>` 的名字保存在 `MEDIA_DOWNLOAD_DIRECTORY` 中，`download_media` 只返回 `file://` URL，不返回文件内容。

## 环境变量

| 环境变量 | 默认值 | 示例 | 说明 |
| :---: | :---: | --- | --- |
| `MEDIA_DOWNLOAD_DIRECTORY` | `~/Downloads/media` | | 文件保存位置。 |
| `MEDIA_DOWNLOAD_BROWSER_PROFILE` | ✗ | | 用于保持登录状态的浏览器配置目录的绝对路径。留空时服务器停止后登录状态也会丢失。 |
| `MEDIA_DOWNLOAD_BROWSER_CHANNEL` | `chrome` | `chrome`、`msedge` 等 | 要打开的浏览器。 |

## 需要登录的网站

工具会先在不打开浏览器的情况下下载，如果因需要登录的错误而失败，就在浏览器窗口中打开该 URL。窗口打开后，工具每 10 秒用该浏览器中属于所请求 URL 和当前所在页面的 Cookie 重新下载，最多 30 次，所以在此期间在该窗口登录，下载就会自动继续。在此期间工具调用不会返回响应，每次尝试还会加上下载时间，因此请把 MCP 客户端的请求超时设为 10 分钟以上。

## 注意

许多网站在服务条款中限制下载内容，受 DRM 保护的内容也无法下载。请查看各网站的条款，只用于你拥有权利或被允许下载的内容。本项目与 YouTube 及其他任何受支持的网站均无关联。
