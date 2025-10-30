from yt_downloader import download_audio_as_mp3
from video_maker import make_video
from youtube_uploader import upload_to_youtube

import os
import random

if __name__ == "__main__":
    video_url = input("Enter the YouTube video URL: ")
    ffmpeg_path = r"D:\ffmpeg-master-latest-win64-gpl-shared\bin"
    image_path = "bgs/" + random.choice([f for f in os.listdir("bgs") if os.path.isfile(os.path.join("bgs", f))])
    output_video = "short_output.mp4"

    # Step 1: Download audio as MP3
    audio_path = download_audio_as_mp3(video_url, ffmpeg_path=ffmpeg_path)
    artist = audio_path[1]["artist"]
    song_title = audio_path[1]["title"]

    # Step 2: Make the 15-second video
    make_video(audio_path[0], image_path, output_video, song_title, artist)

    # Step 3: Optionally upload to YouTube
    title = f"{artist} - {song_title}"
    description = f"{artist} - {song_title} // #phonk #driftphonk #phonkedit #phonkmusic #phonkshorts #phonkbeats #phonkremix #phonkvibes #memphisphonk #phonkstyle #phonkcommunity #phonkvideo #phonkdaily #phonkculture #phonkplaylist #driftedit #carphonk #streetphonk #undergroundphonk #racingedit #carvibes #tokyodrift #smokeedit #phonkride #aestheticphonk #darkphonk #hardphonk #trapphonk #evilphonk #phonkbass #sinisterphonk #nightdrive #chillphonk #vaporwave #lofi #latevibes #citydrive #dreamphonk #midnightdrive #aestheticedit #shorts #viral #musicshorts #edit #trendingshorts"
    upload_to_youtube(output_video, title, description, tags=["shorts", "music"], privacy_status="public")
