import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
OUT_DIR = ROOT / "output"
OUT_DIR.mkdir(exist_ok=True)

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "/usr/share/fonts/truetype/nanum/NanumSquareB.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

VOICE = os.getenv("TTS_VOICE", "ko-KR-SunHiNeural")
TTS_RATE = os.getenv("TTS_RATE", "+12%")
PRIVACY_STATUS = os.getenv("YT_PRIVACY_STATUS", "private")


def get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def ensure_scene_image(scene: dict, idx: int, out_path: Path) -> Path:
    src = ROOT / scene.get("image", "")
    if src.exists():
        img = Image.open(src).convert("RGB")
        # 1080x1920 중앙 크롭/리사이즈
        target_w, target_h = 1080, 1920
        ratio = max(target_w / img.width, target_h / img.height)
        resized = img.resize((int(img.width * ratio), int(img.height * ratio)), Image.Resampling.LANCZOS)
        left = (resized.width - target_w) // 2
        top = (resized.height - target_h) // 2
        cropped = resized.crop((left, top, left + target_w, top + target_h))
        cropped.save(out_path, quality=95)
        return out_path

    # 이미지가 아직 없을 때도 테스트 렌더가 성공하도록 깔끔한 기본 카드 생성
    palette = [
        (28, 36, 54),
        (36, 52, 71),
        (56, 44, 68),
        (68, 46, 40),
        (30, 56, 50),
    ]
    bg = palette[idx % len(palette)]
    img = Image.new("RGB", (1080, 1920), bg)
    draw = ImageDraw.Draw(img)
    font_lg = get_font(54)
    font_sm = get_font(34)

    draw.rounded_rectangle([(90, 520), (990, 1400)], radius=40, fill=(255, 255, 255, 25), outline=(255, 210, 80), width=4)
    draw.text((540, 880), f"SCENE {idx + 1}", fill=(255, 210, 80), font=font_lg, anchor="mm")
    draw.text((540, 980), scene.get("caption", "")[:24], fill=(255, 255, 255), font=font_sm, anchor="mm")
    draw.text((540, 1080), "(assets 폴더에 실제 상품 사진을 넣으세요)", fill=(190, 200, 215), font=get_font(28), anchor="mm")
    img.save(out_path, quality=95)
    return out_path


def make_overlay_png(banner_top: str, banner_bottom: str, out_path: Path) -> Path:
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 상단 제목 배너
    draw.rectangle([(0, 140), (1080, 360)], fill=(15, 15, 20, 210))
    draw.text((540, 205), banner_top, fill=(255, 220, 60, 255), font=get_font(50), anchor="mm")
    draw.text((540, 290), banner_bottom, fill=(255, 255, 255, 255), font=get_font(62), anchor="mm")

    # 우측 상단 광고 표시 + 하단 대가성 문구
    draw.rounded_rectangle([(880, 50), (1030, 105)], radius=12, fill=(0, 0, 0, 180))
    draw.text((955, 78), "유료광고", fill=(255, 255, 255, 230), font=get_font(28), anchor="mm")

    draw.rectangle([(0, 1800), (1080, 1880)], fill=(0, 0, 0, 175))
    draw.text(
        (540, 1840),
        "쿠팡 파트너스 활동의 일환으로 일정액의 수수료를 제공받습니다",
        fill=(235, 235, 235, 240),
        font=get_font(26),
        anchor="mm",
    )
    img.save(out_path)
    return out_path


async def synthesize_tts(text: str, mp3_path: Path) -> float:
    communicate = edge_tts.Communicate(text, VOICE, rate=TTS_RATE)
    await communicate.save(str(mp3_path))
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(mp3_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(probe.stdout.strip())


def format_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_short(item: dict) -> Path:
    work_dir = OUT_DIR / item["id"]
    work_dir.mkdir(parents=True, exist_ok=True)

    overlay_png = make_overlay_png(item["banner_top"], item["banner_bottom"], work_dir / "overlay.png")

    clip_paths = []
    srt_lines = []
    current_t = 0.0

    for idx, scene in enumerate(item["scenes"]):
        img_path = ensure_scene_image(scene, idx, work_dir / f"scene_{idx}.jpg")
        mp3_path = work_dir / f"scene_{idx}.mp3"
        duration = asyncio.run(synthesize_tts(scene["narration"], mp3_path)) + 0.25

        clip_path = work_dir / f"clip_{idx}.mp4"
        frames = max(int(duration * 30), 30)

        # 줌인(Ken Burns) + 오디오 결합
        cmd = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(img_path),
            "-i",
            str(mp3_path),
            "-filter_complex",
            f"[0:v]scale=1200:2133,zoompan=z='min(zoom+0.0012,1.12)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,format=yuv420p[v]",
            "-map",
            "[v]",
            "-map",
            "1:a",
            "-t",
            f"{duration:.2f}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-c:a",
            "aac",
            "-ar",
            "44100",
            str(clip_path),
        ]
        subprocess.run(cmd, check=True)
        clip_paths.append(clip_path)

        srt_lines.append(f"{idx + 1}")
        srt_lines.append(f"{format_srt_time(current_t)} --> {format_srt_time(current_t + duration - 0.1)}")
        srt_lines.append(scene["caption"])
        srt_lines.append("")
        current_t += duration

    concat_txt = work_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in clip_paths), encoding="utf-8")

    merged_mp4 = work_dir / "merged.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(merged_mp4)],
        check=True,
    )

    srt_path = work_dir / "captions.srt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    final_mp4 = OUT_DIR / f"{item['id']}.mp4"
    escaped_srt = str(srt_path.resolve()).replace("\\", "/").replace(":", "\\:")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(merged_mp4),
            "-i",
            str(overlay_png),
            "-filter_complex",
            f"[0:v][1:v]overlay=0:0,subtitles='{escaped_srt}':force_style='FontName=NanumGothic,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=110'[v]",
            "-map",
            "[v]",
            "-map",
            "0:a",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-c:a",
            "copy",
            str(final_mp4),
        ],
        check=True,
    )
    print(f"Rendered: {final_mp4}")
    return final_mp4


def upload_to_youtube(video_path: Path, item: dict) -> str | None:
    client_id = os.getenv("YT_CLIENT_ID")
    client_secret = os.getenv("YT_CLIENT_SECRET")
    refresh_token = os.getenv("YT_REFRESH_TOKEN")
    if not (client_id and client_secret and refresh_token):
        print("YouTube secrets not configured; skipping upload.")
        return None

    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": item["title"][:100],
            "description": item["description"],
            "tags": item.get("tags", []),
            "categoryId": "22",
        },
        "status": {
            "privacyStatus": PRIVACY_STATUS,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    video_id = response.get("id")
    print(f"Uploaded to YouTube: https://youtube.com/shorts/{video_id} ({PRIVACY_STATUS})")
    return video_id


def main() -> int:
    products_file = ROOT / "products.json"
    items = json.loads(products_file.read_text(encoding="utf-8"))
    target = next((x for x in items if not x.get("used")), None)
    if not target:
        print("No unused items left in products.json.")
        return 0

    mp4_path = build_short(target)

    if os.getenv("ENABLE_UPLOAD", "false").lower() == "true":
        video_id = upload_to_youtube(mp4_path, target)
        if video_id:
            target["used"] = True
            target["youtube_id"] = video_id
            products_file.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    return 0


if __name__ == "__main__":
    sys.exit(main())
