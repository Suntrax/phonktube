from yt_dlp import YoutubeDL
import os
import re

def download_audio_as_mp3(youtube_url, output_path='downloads', ffmpeg_path=None):
    """
    Downloads audio from a YouTube URL and saves it as an MP3.
    Attempts to extract artist and song title intelligently.
    Returns a tuple: (mp3_path, metadata_dict)
    """
    os.makedirs(output_path, exist_ok=True)

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'ignoreerrors': True,
        'quiet': False,
    }

    if ffmpeg_path:
        ydl_opts['ffmpeg_location'] = ffmpeg_path

    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(youtube_url, download=True)
        if not info:
            return None, None

        # File path
        base = os.path.splitext(ydl.prepare_filename(info))[0]
        mp3_path = f"{base}.mp3"

        # Metadata parsing
        title = info.get("title", "")
        uploader = info.get("uploader", "")
        artist = None
        song_title = None

        # --- Try common patterns ---
        patterns = [
            r"^(.*?)\s*-\s*(.*?)$",         # Artist - Song
            r"^(.*?)\s*—\s*(.*?)$",         # Artist — Song
            r"^(.*?)\s*\|\s*(.*?)$",        # Artist | Song
            r"^(.*?)\s*•\s*(.*?)$",         # Artist • Song
        ]

        for pat in patterns:
            match = re.match(pat, title)
            if match:
                artist, song_title = match.groups()
                break

        # --- If no match found ---
        if not artist:
            # Sometimes artist name is in uploader/channel name
            artist = uploader
            song_title = title

        # --- Clean up ---
        artist = re.sub(r"[\(\[\{].*?[\)\]\}]", "", artist or "").strip()
        song_title = re.sub(r"[\(\[\{].*?[\)\]\}]", "", song_title or "").strip()

        # Handle weird leftover cases
        if artist.lower() in song_title.lower():
            artist = artist.split(" - ")[0].strip()

        metadata = {
            "artist": artist or "Unknown Artist",
            "title": song_title or "Unknown Title",
            "uploader": uploader,
            "video_title": title,
            "video_url": youtube_url,
        }

        print(f"Downloaded: {mp3_path}")
        print(f"Artist: {metadata['artist']}")
        print(f"Title: {metadata['title']}")

        return mp3_path, metadata
