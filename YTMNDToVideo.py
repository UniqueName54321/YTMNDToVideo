
import json
import re
import subprocess
import tempfile
import urllib.request

from pathlib import Path
from urllib.parse import urljoin, urlparse


def download_url(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request) as response:
        return response.read()


def get_info_url(html, page_url):
    match = re.search(
        r"""ytmnd\.site_data_url\s*=\s*["']([^"']+)["']""",
        html
    )

    if not match:
        raise RuntimeError("Could not locate YTMND site data.")

    return urljoin(page_url, match.group(1))


def main():
    url = input("Enter a YTMND URL: ").strip()

    if not url.startswith(("https://", "http://")):
        url = "https://" + url

    print("Fetching site data...")
    html = download_url(url).decode("utf-8")
    info_url = get_info_url(html, url)
    info = json.loads(download_url(info_url))

    image_url = urljoin(url, info["site"]["foreground"]["url"])
    sound_url = urljoin(url, info["site"]["sound"]["url"])

    image_ext = Path(urlparse(image_url).path).suffix.lower()
    sound_ext = Path(urlparse(sound_url).path).suffix.lower()

    output = Path.cwd() / (
        urlparse(url).hostname.split(".")[0] + ".mp4"
    )

    with tempfile.TemporaryDirectory() as directory:
        directory = Path(directory)

        image = directory / ("image" + image_ext)
        sound = directory / ("sound" + sound_ext)

        print("Downloading image...")
        image.write_bytes(download_url(image_url))

        print("Downloading audio...")
        sound.write_bytes(download_url(sound_url))

        if image_ext == ".gif":
            input_args = [
                "-stream_loop", "-1",
                "-ignore_loop", "1",
                "-i", str(image)
            ]
        else:
            input_args = [
                "-loop", "1",
                "-framerate", "30",
                "-i", str(image)
            ]

        print("Rendering MP4...")

        subprocess.run([
            "ffmpeg",
            "-hide_banner",
            "-y",
            *input_args,
            "-i", str(sound),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-crf", "18",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            str(output)
        ], check=True)

    print(f"Saved to {output}")


if __name__ == "__main__":
    main()
