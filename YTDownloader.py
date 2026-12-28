#!/usr/bin/env python3
"""
YTDownloader with MP3 / MP4 format and quality selection
Requires: yt-dlp[default], ffmpeg, deno
"""

import atexit
import os
import shutil
import sys
import tempfile
import traceback

try:
    import yt_dlp
except ImportError as e:
    # Show the REAL import error: a broken/partial install (or a bad PyInstaller
    # build) raises the same ImportError as a missing package.
    print(f"Could not import yt-dlp: {e}")
    print('Install / update it with:  pip install -U "yt-dlp[default]"')
    input("Press Enter to exit...")
    sys.exit(1)


MAX_COOKIE_ATTEMPTS = 2   # hard cap: no endless cookie retries
SESSION = {"browser": None, "file": None}   # cookies that worked, reused for next links
_TEMP_FILES = []


def _cleanup_temp():
    for p in _TEMP_FILES:
        try:
            os.remove(p)
        except OSError:
            pass


atexit.register(_cleanup_temp)


def check_tools():
    if not shutil.which("ffmpeg"):
        print("[!] FFmpeg not found in PATH - merging / MP3 conversion will fail.")
    if not shutil.which("deno"):
        print("[!] Deno not found in PATH - YouTube challenge solving will fail.")
        print("    Install it and restart your terminal.")


def short_error(e):
    text = str(e).strip()
    return text[:500] if text else repr(e)


def needs_login(err_text):
    t = err_text.lower()
    markers = (
        "sign in", "not a bot", "login_required", "log in", "cookies",
        "page needs to be reloaded", "confirm your age", "age-restricted",
    )
    return any(m in t for m in markers)


def get_base_opts(cookies_browser=None, cookies_file=None):
    """Shared base options for info-fetching and downloading"""
    opts = {
        "quiet": True,
        # Allow yt-dlp to download the EJS challenge-solver script from GitHub.
        # Required for YouTube's JS "n challenge" (needed to get real video/audio
        # formats instead of just thumbnail images). See: yt-dlp/yt-dlp wiki/EJS
        "remote_components": {"ejs:github"},
        # A link like ...&list=RD... downloads only that single video
        "noplaylist": True,
        # Timeouts so a bad network / stuck solver can't hang forever
        "socket_timeout": 30,
        "retries": 2,
        "extractor_retries": 1,
        # Safer filenames on Windows (illegal characters, very long titles)
        "windowsfilenames": True,
        "trim_file_name": 150,
    }
    # Troubleshooting: set YTD_DEBUG=1 to see exactly where it stalls
    if os.environ.get("YTD_DEBUG"):
        opts["quiet"] = False
        opts["verbose"] = True
    if cookies_file:
        opts["cookiefile"] = cookies_file
    elif cookies_browser:
        opts["cookiesfrombrowser"] = (cookies_browser,)
    return opts


def get_video_info(url, cookies_browser=None, cookies_file=None):
    """Fetch video info and available formats"""
    with yt_dlp.YoutubeDL(get_base_opts(cookies_browser, cookies_file)) as ydl:
        info = ydl.extract_info(url, download=False)
    return info


def choose_cookies_method():
    print("\nYouTube sometimes requires login verification to block automated downloads.")
    print("If you're hitting 'Sign in to confirm you're not a bot', you have two options:\n")
    print("  1) Use cookies directly from a browser (the browser must be FULLY closed, check Task Manager too)")
    print("  2) Provide the path to a cookies.txt file you exported yourself (more reliable)")
    print("  3) Skip this step\n")
    method = input("Choice (1/2/3): ").strip()

    if method == "1":
        browsers = ["chrome", "firefox", "edge", "brave", "opera", "vivaldi", "safari"]
        for i, b in enumerate(browsers, 1):
            print(f"  {i}) {b}")
        choice = input("Browser number: ").strip()
        try:
            return browsers[int(choice) - 1], None
        except (ValueError, IndexError):
            print("Invalid choice.")
            return None, None

    elif method == "2":
        for _ in range(3):
            raw = input("Enter the full path to your cookies.txt file (Enter to cancel): ").strip()
            raw = raw.strip('"').strip("'")   # Windows "Copy as path" adds quotes
            if not raw:
                return None, None
            path = os.path.abspath(os.path.expanduser(raw))
            if os.path.isfile(path):
                # Work on a temp COPY so yt-dlp never rewrites your original file
                fd, tmp = tempfile.mkstemp(suffix=".txt", prefix="ytd_cookies_")
                os.close(fd)
                shutil.copyfile(path, tmp)
                _TEMP_FILES.append(tmp)
                return None, tmp
            print(f"File not found: {path}")
        print("Too many invalid paths.")
        return None, None

    return None, None


def fetch_info(url):
    """Returns (info, cookies_browser, cookies_file) or (None, None, None).
    Cookie retries are capped, so this can never loop forever."""
    browser, cfile = SESSION["browser"], SESSION["file"]
    try:
        return get_video_info(url, browser, cfile), browser, cfile
    except Exception as e:
        print(f"\nError fetching video info: {short_error(e)}")
        if not needs_login(str(e)):
            return None, None, None

    print("\nYouTube is requesting login verification.")
    for attempt in range(1, MAX_COOKIE_ATTEMPTS + 1):
        browser, cfile = choose_cookies_method()
        if not (browser or cfile):
            print("Cannot continue without cookies.")
            return None, None, None

        print("\nRetrying with cookies (this can take a little while)...")
        try:
            info = get_video_info(url, browser, cfile)
            SESSION["browser"], SESSION["file"] = browser, cfile
            return info, browser, cfile
        except Exception as e2:
            print(f"Error fetching video info (with cookies): {short_error(e2)}")
            print("\nIf using browser cookies, make sure the browser is FULLY closed")
            print("(check Task Manager for leftover processes) - or use cookies.txt.")
            print("\nIf using cookies.txt, export it from a NEW private window:")
            print("log in, open youtube.com/robots.txt in the SAME tab, export,")
            print("then close the window right away.")
            if attempt < MAX_COOKIE_ATTEMPTS:
                again = input("\nTry another cookie option? (y/n): ").strip().lower()
                if again not in ("y", "yes"):
                    break

    print("Could not authenticate. Giving up on this link.")
    return None, None, None


def list_video_qualities(info):
    """Extract available video qualities (formats that include video)"""
    heights = set()
    for f in info.get("formats", []):
        if f.get("vcodec") != "none" and f.get("height"):
            heights.add(f["height"])
    return sorted(heights, reverse=True)


def is_writable(folder):
    try:
        fd, tmp = tempfile.mkstemp(dir=folder, prefix=".ytd_write_test_")
        os.close(fd)
        os.remove(tmp)
        return True
    except OSError:
        return False


def choose_output_folder():
    folder = input("Destination folder to save the file (press Enter for current folder): ").strip()
    folder = folder.strip('"').strip("'")
    folder = os.path.abspath(os.path.expanduser(folder)) if folder else os.getcwd()
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        pass

    if not is_writable(folder):
        print(f"\n[!] Cannot write to: {folder}")
        print("    (protected folder, 'Run as administrator' start folder like System32,")
        print("     or Windows 'Controlled folder access' blocking this program)")
        fallback = os.path.join(os.path.expanduser("~"), "Downloads")
        try:
            os.makedirs(fallback, exist_ok=True)
        except OSError:
            pass
        if is_writable(fallback):
            print(f"    Using fallback folder instead: {fallback}\n")
            return fallback
        print("    Fallback folder is not writable either.")
    return folder


def run_download(url, ydl_opts):
    """Runs a download; returns True on success, False on failure (never raises)."""
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        return True
    except Exception as e:
        print(f"\nDownload failed: {short_error(e)}")
        if "permission denied" in str(e).lower():
            print("\nPermission problem - check:")
            print("  - the same file is open in a player / another program")
            print("  - leftover .part / .ytdl files from a previous run (delete them)")
            print("  - the folder is protected (Program Files, System32, OneDrive sync lock)")
            print("  - antivirus or Windows 'Controlled folder access' is blocking the app")
            print("  Try a simple folder like C:\\Users\\<you>\\Downloads")
        return False


def download_mp4(url, height, out_folder, cookies_browser=None, cookies_file=None):
    ydl_opts = get_base_opts(cookies_browser, cookies_file)
    ydl_opts.update({
        "format": f"bestvideo[height<={height}]+bestaudio/best[height<={height}]",
        "merge_output_format": "mp4",
        "outtmpl": os.path.join(out_folder, "%(title)s.%(ext)s"),
        "progress_hooks": [progress_hook],
    })
    return run_download(url, ydl_opts)


def download_mp3(url, bitrate, out_folder, cookies_browser=None, cookies_file=None):
    ydl_opts = get_base_opts(cookies_browser, cookies_file)
    ydl_opts.update({
        "format": "bestaudio/best",
        "outtmpl": os.path.join(out_folder, "%(title)s.%(ext)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": str(bitrate),
            }
        ],
        "progress_hooks": [progress_hook],
    })
    return run_download(url, ydl_opts)


def progress_hook(d):
    if d["status"] == "downloading":
        percent = d.get("_percent_str", "").strip()
        speed = d.get("_speed_str", "").strip()
        print(f"\rDownloading... {percent}  speed: {speed}", end="")
    elif d["status"] == "finished":
        print("\nDownload finished, post-processing...")


def main():
    print("=== YTDownloader ===\n")
    url = input("Enter the YouTube video URL: ").strip()
    if not url:
        print("No URL entered.")
        return

    print("\nFetching video info...")
    info, cookies_browser, cookies_file = fetch_info(url)
    if info is None:
        return

    title = info.get("title", "Unknown")
    print(f"Video title: {title}\n")

    print("Choose the output format:")
    print("  1) MP4 (video)")
    print("  2) MP3 (audio only)")
    choice = input("Choice (1 or 2): ").strip()

    out_folder = choose_output_folder()

    if choice == "1":
        qualities = list_video_qualities(info)
        if not qualities:
            print("No quality options found for this video.")
            return
        print("\nAvailable qualities:")
        for i, q in enumerate(qualities, 1):
            print(f"  {i}) {q}p")
        idx = input("Enter the number of the quality you want: ").strip()
        try:
            height = qualities[int(idx) - 1]
        except (ValueError, IndexError):
            print("Invalid choice.")
            return
        print(f"\nDownloading at {height}p...")
        ok = download_mp4(url, height, out_folder, cookies_browser, cookies_file)

    elif choice == "2":
        print("\nChoose the audio quality (bitrate):")
        bitrates = ["320", "256", "192", "128"]
        for i, b in enumerate(bitrates, 1):
            print(f"  {i}) {b} kbps")
        idx = input("Enter the number of the quality you want: ").strip()
        try:
            bitrate = bitrates[int(idx) - 1]
        except (ValueError, IndexError):
            print("Invalid choice.")
            return
        print(f"\nDownloading audio at {bitrate} kbps...")
        ok = download_mp3(url, bitrate, out_folder, cookies_browser, cookies_file)

    else:
        print("Invalid choice.")
        return

    if ok:
        print(f"\n✅ File saved successfully to:\n{out_folder}")
    else:
        print("\n❌ Download did not complete.")


if __name__ == "__main__":
    check_tools()
    while True:
        try:
            main()
        except KeyboardInterrupt:
            print("\nCancelled.")
        except Exception:
            # Any unexpected crash is shown, but the app keeps running so the
            # "download another link?" question is always reached.
            print("\nUnexpected error:")
            traceback.print_exc()

        print("\nDo you want to download another link?")
        print("  1) Yes")
        print("  2) No")
        try:
            again_choice = input("Choice (1 or 2): ").strip()
        except (KeyboardInterrupt, EOFError):
            again_choice = "2"
        if again_choice == "1":
            print("\n" + "-" * 50 + "\n")
            continue
        else:
            print("\nThank you for using YTDownloader!")
            print("Press any key to exit...")
            try:
                import msvcrt
                msvcrt.getch()
            except ImportError:
                input()
            break
