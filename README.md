[English](README.md) · [한국어](README.ko.md) · [中文](README.zh.md)

# media-downloader-mcp

A local MCP server that exposes [model-compose](https://github.com/hanyeol/model-compose) workflows as MCP tools, so MCP clients such as Claude can save videos and audio to your machine and fetch subtitles as text from [any site yt-dlp supports](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md), including YouTube, Vimeo and SoundCloud.

## Quick Start

| Tool | Needed for | Where |
| :---: | :---: | --- |
| [uv](https://docs.astral.sh/uv/) | Always | `PATH`. |
| [Git](https://git-scm.com/) | Always | `PATH`. |
| [ffmpeg](https://ffmpeg.org/) | Always | `PATH`. |
| Google Chrome | Sites that need you to sign in | Installed, or pick another browser with `MEDIA_DOWNLOAD_BROWSER_CHANNEL`. |

Install them with the commands below, then open a new terminal so `PATH` picks them up.

```bash
# macOS
brew install uv git ffmpeg
brew install --cask google-chrome
```

```bash
# Debian and Ubuntu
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

Run the server once with empty input so uvx downloads it and its packages.

> Downloading the packages first keeps the first connection from timing out.

```bash
# macOS and Linux
uvx --from git+https://github.com/MindrLabs/media-downloader-mcp@v0.3.11 media-downloader-mcp < /dev/null
```

```powershell
# Windows
cmd /c "uvx --from git+https://github.com/MindrLabs/media-downloader-mcp@v0.3.11 media-downloader-mcp < NUL"
```

Register the server in your MCP client config.

```json
{
  "mcpServers": {
    "media-downloader-mcp": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/MindrLabs/media-downloader-mcp@v0.3.11",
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

In Claude Code, one command registers it.

```bash
claude mcp add media-downloader-mcp -e MEDIA_DOWNLOAD_DIRECTORY=~/Downloads/media -- uvx --from git+https://github.com/MindrLabs/media-downloader-mcp@v0.3.11 media-downloader-mcp
```

If the client fails with `spawn uvx ENOENT`, set `command` to the absolute path that `which uvx` prints on macOS and Linux or `where.exe uvx` prints on Windows.

To upgrade, change the tag in your client config and in the empty-input command to a newer release, then run the empty-input command again. To get the latest yt-dlp when a site stops working, quit the client, run `uv cache clean` and the empty-input command, then start the client again.

## Flow

```text
MCP client ──stdio──> model-compose (mcp-server controller)
                          │
                          ├─ download_media     → yt-dlp ──ok──> file-store (local)
                          │                          ├─sign-in needed──> open Chrome → repeat (collect cookies → yt-dlp) up to 30 times → file-store (local)
                          │                          └─other error──> retry yt-dlp → file-store (local)
                          └─ fetch_subtitles    → yt-dlp ──ok──> subtitle text
                                                     ├─sign-in needed──> open Chrome → repeat (collect cookies → yt-dlp) up to 30 times → subtitle text
                                                     └─other error──> retry yt-dlp → subtitle text
```

## Tools

| Tool | Input | Default | Example | Output |
| :---: | --- | --- | --- | --- |
| `download_media` | `url` | | | `file_url` |
| `download_media` | `format` | `mp4` | `mp4`, `webm` or `mkv` for video, `mp3`, `m4a`, `opus`, `flac` or `wav` for audio only | `file_url` |
| `fetch_subtitles` | `url` | | | `text` |
| `fetch_subtitles` | `language` | `en` | ISO 639-1 | `text` |

Files land in `MEDIA_DOWNLOAD_DIRECTORY` as `<run_id>.<extension>`, and `download_media` returns only a `file://` URL instead of the file contents.

## Environment Variables

| Environment variable | Default | Example | Description |
| :---: | :---: | --- | --- |
| `MEDIA_DOWNLOAD_DIRECTORY` | `~/Downloads/media` | | Where files are saved. |
| `MEDIA_DOWNLOAD_BROWSER_PROFILE` | ✗ | | Absolute path of a browser profile directory that keeps you signed in. When empty, the sign-in is lost when the server stops. |
| `MEDIA_DOWNLOAD_BROWSER_CHANNEL` | `chrome` | `chrome`, `msedge` and so on | Browser to open. |

## Sites That Need Signing In

Each tool first tries without a browser, and if that fails with an error saying you need to sign in, it opens the URL in a browser window. Once the window is open, the tool retries every 10 seconds, up to 30 times, with only the cookies that browser holds for the requested URL and the page it is on, so signing in there during that time lets the download go through. The tool call gets no response until then and each try adds its own download time, so set the MCP client's request timeout to 10 minutes or more.

## Notice

Many sites restrict downloads in their terms of service, and DRM-protected content cannot be downloaded. Check each site's terms and use this only for content you own or are allowed to download. This project is not affiliated with YouTube or any other supported site.
