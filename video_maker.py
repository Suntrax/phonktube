import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
from moviepy.audio.AudioClip import AudioClip
from moviepy import ImageClip, AudioFileClip, CompositeVideoClip, VideoClip, concatenate_videoclips
from sklearn.cluster import KMeans

# CONFIG
DURATION = 15
INTRO_DURATION = 3
TARGET_WIDTH = 1080
TARGET_HEIGHT = 1920
FPS = 30
SKIP_AUDIO = 15
BRIGHTNESS_FACTOR = 2
FADEOUT_DURATION = 3  # last 3 seconds fade out

# ----------------------
# UTILITIES
# ----------------------
def extract_dominant_colors(image_path, n_colors=3):
    img = Image.open(image_path).convert("RGB")
    small = img.resize((200, 200))
    arr = np.array(small).reshape(-1, 3) / 255.0
    kmeans = KMeans(n_clusters=n_colors, random_state=0).fit(arr)
    return [tuple(c.tolist()) for c in kmeans.cluster_centers_ * 255]

def prepare_vertical_bg(image_path):
    img = Image.open(image_path).convert("RGB")
    src_w, src_h = img.size
    target_ratio = TARGET_WIDTH / TARGET_HEIGHT
    src_ratio = src_w / src_h

    if src_ratio > target_ratio:
        new_w = int(src_h * target_ratio)
        left = (src_w - new_w) // 2
        img = img.crop((left, 0, left + new_w, src_h))
    else:
        new_h = int(src_w / target_ratio)
        top = (src_h - new_h) // 2
        img = img.crop((0, top, src_w, top + new_h))

    img = img.resize((TARGET_WIDTH, TARGET_HEIGHT), Image.LANCZOS)
    enhancer = ImageEnhance.Brightness(img)
    img = enhancer.enhance(BRIGHTNESS_FACTOR)
    return np.array(img)

def generate_particles_frame(size, colors, t, seed=0):
    random.seed(seed + int(t * 1000))
    w, h = size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    for i in range(60):
        r = 2 + (i % 6)
        base_x = (i * 37) % (w + 200) - 100
        speed = 30 + ((i * 13) % 50)
        x = (base_x + speed * t) % (w + 200) - 100
        y = int(h * (0.15 + 0.7 * ((i % 11) / 10.0))) + int(40 * math.sin(t * 2 + i))
        color = colors[i % len(colors)]
        alpha = int(70 + 80 * (0.5 + 0.5 * math.sin(t * 1.5 + i)))
        bbox = [x - r, y - r, x + r, y + r]
        draw.ellipse(bbox, fill=(int(color[0]), int(color[1]), int(color[2]), alpha))

    return np.array(img)

def create_text_image(artist, song_title, width, height, fontsize=50, color="white"):
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    try:
        font_artist = ImageFont.truetype("arialbd.ttf", fontsize)
        font_title = ImageFont.truetype("arial.ttf", int(fontsize * 0.7))
    except:
        font_artist = font_title = ImageFont.load_default()

    def draw_text_with_outline(draw, position, text, font, fill, outline_fill, outline_width=2, shadow_offset=(3, 3)):
        x, y = position

        # Draw shadow first
        shadow_pos = (x + shadow_offset[0], y + shadow_offset[1])
        draw.text(shadow_pos, text, font=font, fill=(0, 0, 0, 120))  # semi-transparent black shadow

        # Draw outline
        for dx in range(-outline_width, outline_width + 1):
            for dy in range(-outline_width, outline_width + 1):
                if dx**2 + dy**2 <= outline_width**2:
                    draw.text((x + dx, y + dy), text, font=font, fill=outline_fill)

        # Draw main text
        draw.text((x, y), text, font=font, fill=fill)

    # Artist text (top)
    artist_bbox = draw.textbbox((0, 0), artist, font=font_artist)
    artist_w = artist_bbox[2] - artist_bbox[0]
    artist_h = artist_bbox[3] - artist_bbox[1]
    artist_x = (width - artist_w) // 2
    artist_y = height // 2 - artist_h - 10
    draw_text_with_outline(draw, (artist_x, artist_y), artist, font_artist, color, "black", 3)

    # Title text (bottom)
    title_bbox = draw.textbbox((0, 0), song_title, font=font_title)
    title_w = title_bbox[2] - title_bbox[0]
    title_h = title_bbox[3] - title_bbox[1]
    title_x = (width - title_w) // 2
    title_y = height // 2 + 10
    draw_text_with_outline(draw, (title_x, title_y), song_title, font_title, color, "black", 3)

    return np.array(img)

# ----------------------
# MAIN VIDEO FUNCTION
# ----------------------
def make_video(audio_path, image_path, out_path, song_title="Unknown Title", artist="Unknown Artist"):
    print("Preparing background...")
    static_frame = prepare_vertical_bg(image_path)
    colors = extract_dominant_colors(image_path, n_colors=4)

    # Background with zoom + vibration
    def bg_frame(t):
        h, w = static_frame.shape[:2]
        scale = 1.02 + 0.05 * (t / DURATION)
        vib = 0.01 * math.sin(2 * math.pi * 6 * t) + 0.005 * random.uniform(-1, 1)
        scale += vib
        new_w, new_h = int(w / scale), int(h / scale)
        cx = w // 2 + int(8 * math.sin(2 * math.pi * 3 * t))
        cy = h // 2 + int(8 * math.cos(2 * math.pi * 2.5 * t))
        left = max(0, min(w - new_w, cx - new_w // 2))
        top = max(0, min(h - new_h, cy - new_h // 2))
        cropped = static_frame[top:top+new_h, left:left+new_w]
        pil = Image.fromarray(cropped).resize((w, h), Image.LANCZOS)
        enhancer = ImageEnhance.Brightness(pil)
        return np.array(enhancer.enhance(BRIGHTNESS_FACTOR))

    animated_bg = VideoClip(bg_frame, duration=DURATION).with_fps(FPS)

    # Particles overlay
    particle_clip = VideoClip(
        lambda t: generate_particles_frame((TARGET_WIDTH, TARGET_HEIGHT), colors, t, seed=42),
        duration=DURATION
    ).with_fps(FPS)

    # Intro particles
    intro_particles = VideoClip(
        lambda t: generate_particles_frame((TARGET_WIDTH, TARGET_HEIGHT), colors, t, seed=99),
        duration=INTRO_DURATION
    ).with_fps(FPS)

    # Text overlay
    text_img = create_text_image(artist, song_title, TARGET_WIDTH, TARGET_HEIGHT)
    text_clip = ImageClip(text_img).with_duration(INTRO_DURATION)

    # Intro background
    intro_bg = VideoClip(lambda t: static_frame, duration=INTRO_DURATION).with_fps(FPS)
    intro_clip = CompositeVideoClip([intro_bg, intro_particles, text_clip]).with_duration(INTRO_DURATION).with_fps(FPS)

    # Main clip
    main_clip = CompositeVideoClip([animated_bg, particle_clip.with_opacity(0.85)]).with_duration(DURATION).with_fps(FPS)

    # Concatenate
    final_clip = concatenate_videoclips([intro_clip, main_clip]).with_duration(DURATION).with_fps(FPS)

    # Audio
    audio = AudioFileClip(audio_path)
    start = SKIP_AUDIO if audio.duration > SKIP_AUDIO else 0
    end = min(audio.duration, start + DURATION)
    audio = audio.subclipped(start, end)

    def fade_audio(t):
        frame = audio.get_frame(t)
        t = np.array(t, ndmin=1)  # ensure it's always an array
        fade_in = np.minimum(1, t / INTRO_DURATION)
        remaining = DURATION - t
        fade_out = np.where(
            remaining < FADEOUT_DURATION,
            0.5 * (1 + np.cos(np.pi * (FADEOUT_DURATION - remaining) / FADEOUT_DURATION)),
            1.0
        )

        # Make sure fade vectors match frame shape (stereo)
        if frame.ndim == 2 and frame.shape[1] == 2:
            fade_in = fade_in[:, np.newaxis]
            fade_out = fade_out[:, np.newaxis]

        return frame * fade_in * fade_out

    faded_audio = AudioClip(fade_audio, duration=DURATION).with_fps(audio.fps)
    final_clip = final_clip.with_audio(faded_audio)

    print(f"Exporting video to {out_path} ...")
    final_clip.write_videofile(out_path, codec="libx264", audio_codec="aac", fps=FPS, threads=4)
    print("Video created successfully:", out_path)
