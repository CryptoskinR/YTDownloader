<div align="center">

```
██╗   ██╗████████╗ ██████╗  ██████╗ ██╗    ██╗███╗   ██╗██╗      ██████╗  █████╗ ██████╗ ███████╗██████╗
╚██╗ ██╔╝╚══██╔══╝ ██╔══██╗██╔═══██╗██║    ██║████╗  ██║██║     ██╔═══██╗██╔══██╗██╔══██╗██╔════╝██╔══██╗
 ╚████╔╝    ██║    ██║  ██║██║   ██║██║ █╗ ██║██╔██╗ ██║██║     ██║   ██║███████║██║  ██║█████╗  ██████╔╝
  ╚██╔╝     ██║    ██║  ██║██║   ██║██║███╗██║██║╚██╗██║██║     ██║   ██║██╔══██║██║  ██║██╔══╝  ██╔══██╗
   ██║      ██║    ██████╔╝╚██████╔╝╚███╔███╔╝██║ ╚████║███████╗╚██████╔╝██║  ██║██████╔╝███████╗██║  ██║
   ╚═╝      ╚═╝    ╚═════╝  ╚═════╝  ╚══╝╚══╝ ╚═╝  ╚═══╝╚══════╝ ╚═════╝ ╚═╝  ╚═╝╚═════╝ ╚══════╝╚═╝  ╚═╝
```

**[ MP3 / MP4 EXTRACTION UTILITY — BUILT ON YT-DLP ]**

![Python](https://img.shields.io/badge/python-3.11+-00FF41?style=flat-square&logo=python&logoColor=black&labelColor=0D0D0D)
![yt-dlp](https://img.shields.io/badge/yt--dlp-required-00FF41?style=flat-square&labelColor=0D0D0D)
![FFmpeg](https://img.shields.io/badge/ffmpeg-required-00FF41?style=flat-square&labelColor=0D0D0D)
![Deno](https://img.shields.io/badge/deno-required-00FF41?style=flat-square&labelColor=0D0D0D)
![License](https://img.shields.io/badge/license-MIT-00FF41?style=flat-square&labelColor=0D0D0D)

</div>

---

## > SYSTEM_OVERVIEW

A Python CLI tool that connects to the YouTube data stream and extracts either the full **MP4** signal (with selectable resolution) or an isolated **MP3** audio channel (with selectable bitrate).

```
[+] Download video as MP4 — choose resolution (1080p / 720p / 480p / ...)
[+] Extract audio as MP3 — choose bitrate (320 / 256 / 192 / 128 kbps)
[+] Interactive prompts — no flags to memorize
[+] Auto-handles YouTube bot-check via browser cookies or cookies.txt
```

---

## > REQUIREMENTS

| Component | Purpose |
|-|-|
| **Python 3.11+** | Runtime environment (3.10 is deprecated by yt-dlp) |
| [**yt-dlp**](https://github.com/yt-dlp/yt-dlp) `[default]` | Core extraction engine — the `[default]` extra also installs `yt-dlp-ejs`, the YouTube challenge solver |
| [**FFmpeg**](https://ffmpeg.org/) | Merges video/audio streams, converts to MP3 |
| [**Deno**](https://deno.com/) | Runs the solver for YouTube's JS "n/sig challenge" — without it, only thumbnails are reachable |

> **Note:** YouTube changes its player every few weeks. yt-dlp, `yt-dlp-ejs` and Deno must be kept up to date, or downloads will break (see TROUBLESHOOTING).

---

## > INSTALLATION

### [1] Install the Python package

```bash
pip install -U "yt-dlp[default]"
```

### [2] Install FFmpeg

```bash
# Windows
winget install ffmpeg

# macOS
brew install ffmpeg

# Linux
sudo apt install ffmpeg
```

### [3] Install Deno

```bash
# Windows (PowerShell)
irm https://deno.land/install.ps1 | iex

# macOS
brew install deno

# Linux
curl -fsSL https://deno.land/install.sh | sh
```

> Restart your terminal fully after installing Deno so the system PATH is refreshed.

### [4] Execute

```bash
python YTDownloader.py
```

### [5] Keep it updated (do this whenever downloads start failing)

```bash
pip install -U "yt-dlp[default]"
deno upgrade
```

---

## > USAGE

```
1. Run the script and paste a YouTube URL when prompted
2. Select output format  →  MP4 (video)  or  MP3 (audio)
3. Select quality        →  resolution (MP4)  or  bitrate (MP3)
4. Select destination folder, or press Enter to use the current directory
```

---

## > TROUBLESHOOTING: "Sign in to confirm you're not a bot"

YouTube occasionally flags automated requests and demands login verification. When triggered, the script offers two authentication paths:

```
[1] Browser cookies   — browser must be FULLY closed (check background processes too)
[2] cookies.txt file  — exported manually, more reliable
```

### >> Correctly exporting `cookies.txt`

YouTube rotates account cookies as a security measure -- cookies pulled from an already-open, regular browser tab may be dead on arrival. Follow this sequence exactly:

```
[1] Open a NEW private/incognito window and log into YouTube
    (use a secondary / throwaway Google account)
[2] In that SAME tab, go to https://www.youtube.com/robots.txt
    (it must be the only private tab open)
[3] Export the youtube.com cookies using an extension
    (e.g. "Get cookies.txt LOCALLY")
[4] Close the private window right away — never reopen that session
[5] Point the script to the exported cookies.txt path
```

---

## > TROUBLESHOOTING: JS CHALLENGE / "The page needs to be reloaded"

If the log shows warnings like `Error solving challenge requests using "deno" provider`, `n challenge solving failed`, or the download ends with `The page needs to be reloaded`, the problem is usually the challenge solver, not your cookies. YouTube shipped a new player that the installed solver can't handle yet.

```
[1] pip install -U "yt-dlp[default]"          # updates yt-dlp + yt-dlp-ejs together
[2] pip install -U --pre "yt-dlp[default]"    # nightly build — gets player fixes first
[3] deno upgrade                              # update the JS runtime
[4] Re-export a fresh cookies.txt (see above)
[5] The script lets yt-dlp fetch the newest solver from GitHub — make sure github.com is reachable
[6] Still failing? The fix may not be released upstream yet — wait for a new yt-dlp release
```

> Python 3.10 triggers a deprecation warning from yt-dlp. Upgrade to 3.11 or newer.

---

## > TROUBLESHOOTING: STUCK OR SILENT FAILURES

If the script seems frozen or exits with no clear reason, turn on verbose logging to see exactly where it stalls:

```
# Windows (cmd)
set YTD_DEBUG=1
python YTDownloader.py

# Windows (PowerShell)
$env:YTD_DEBUG=1; python YTDownloader.py

# macOS / Linux
YTD_DEBUG=1 python YTDownloader.py
```

> Running the `.exe` from an already-open terminal (not by double-click) keeps the window open so you can read any error.

---

## > OR Quick start:

> Don't want to set up Python? Skip the Python steps above and
> [download the latest prebuilt standalone `.exe`](https://github.com/CryptoskinR/YTDownloader/releases/latest) from the Releases page.

> FFmpeg and Deno are still required separately (see steps 2 and 3 above).

> Windows only for now.

> **⚠️ yt-dlp is frozen inside the `.exe` at build time.** When YouTube changes its player, an old `.exe` stops working until a new release is published. For the newest fixes, use the Python version and update it with `pip install -U "yt-dlp[default]"`.

> **⚠️ Windows SmartScreen may flag this file since it's unsigned and newly published ⚠️**
> Click "More info" → "Run anyway" to proceed.
> This is expected for new open-source executables and does not indicate malware.

---

## > DISCLAIMER

This project is provided for **educational and personal-use purposes only**.

* The author does not host, store, or distribute any copyrighted content.
* Users are solely responsible for ensuring they have the legal right to download
any content they access with this tool (e.g. their own uploads, public domain
material, or content explicitly licensed for download such as Creative Commons).
* Downloading copyrighted material without permission from the rights holder may
violate copyright law and/or YouTube's Terms of Service in your jurisdiction.
* This software is provided "as is", without warranty of any kind. The author is
not liable for any misuse of this tool or any consequences resulting from its use.

By using this tool, you agree that you understand and accept full responsibility
for how it is used.

---

> **Note:** Use a secondary/throwaway Google account for this process rather than your main account. Exporting and reusing session cookies carries a small risk of the account being flagged or temporarily restricted by YouTube.

---

<div align="center">

*This tool is intended for content you own or have explicit permission to download. Copyright laws and YouTube's Terms of Service vary by jurisdiction -- **use responsibly**.*

</div>

---

<table align="center">
<tr>
<td>
 
```
[ FOLLOW THE WHITE RABBIT. ]
```

</td>
</tr>
</table>

<div align="center">
 
**License:** MIT — see [`LICENSE`](./LICENSE)

</div>

