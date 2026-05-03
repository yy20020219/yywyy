import streamlit as st
import os
import json
from pathlib import Path
from mutagen.mp3 import MP3
from mutagen.id3 import ID3
from PIL import Image
import base64
import io

st.set_page_config(
    page_title="网易云音乐 - 本地播放器",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded"
)

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

CONFIG_FILE = DATA_DIR / "config.json"
PLAYLISTS_FILE = DATA_DIR / "playlists.json"
FAVORITES_FILE = DATA_DIR / "favorites.json"

def load_json(file_path, default):
    if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_default_config():
    return {
        "music_folders": [],
        "play_mode": "sequence",
        "volume": 0.7,
        "current_song": None,
        "current_playlist": [],
        "current_index": 0
    }

def get_default_playlists():
    return {
        "我喜欢的音乐": [],
        "默认歌单": []
    }

def get_default_favorites():
    return {
        "songs": [],
        "playlists": []
    }

if "config" not in st.session_state:
    st.session_state.config = load_json(CONFIG_FILE, get_default_config())

if "playlists" not in st.session_state:
    st.session_state.playlists = load_json(PLAYLISTS_FILE, get_default_playlists())

if "favorites" not in st.session_state:
    st.session_state.favorites = load_json(FAVORITES_FILE, get_default_favorites())

if "is_playing" not in st.session_state:
    st.session_state.is_playing = False

if "current_progress" not in st.session_state:
    st.session_state.current_progress = 0

def get_music_files(folders):
    music_files = []
    for folder in folders:
        folder_path = Path(folder)
        if folder_path.exists():
            for ext in ["*.mp3", "*.MP3"]:
                for file_path in folder_path.rglob(ext):
                    music_info = extract_music_info(file_path)
                    music_files.append(music_info)
    return music_files

def extract_music_info(file_path):
    info = {
        "file_path": str(file_path),
        "title": file_path.stem,
        "artist": "未知歌手",
        "album": "未知专辑",
        "duration": 0,
        "cover": None
    }
    
    try:
        audio = MP3(file_path)
        info["duration"] = audio.info.length
        
        try:
            id3 = ID3(file_path)
            
            if "TIT2" in id3:
                info["title"] = str(id3["TIT2"])
            if "TPE1" in id3:
                info["artist"] = str(id3["TPE1"])
            if "TALB" in id3:
                info["album"] = str(id3["TALB"])
            
            if "APIC:" in id3:
                picture = id3["APIC:"]
                cover_bytes = picture.data
                info["cover"] = base64.b64encode(cover_bytes).decode()
            elif "APIC:Cover" in id3:
                picture = id3["APIC:Cover"]
                cover_bytes = picture.data
                info["cover"] = base64.b64encode(cover_bytes).decode()
            elif "APIC:Front cover" in id3:
                picture = id3["APIC:Front cover"]
                cover_bytes = picture.data
                info["cover"] = base64.b64encode(cover_bytes).decode()
                
        except Exception:
            pass
    except Exception:
        pass
    
    return info

def format_duration(seconds):
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"

def get_cover_image(cover_data):
    if cover_data:
        try:
            cover_bytes = base64.b64decode(cover_data)
            return cover_bytes
        except Exception:
            pass
    return None

def save_all_data():
    save_json(CONFIG_FILE, st.session_state.config)
    save_json(PLAYLISTS_FILE, st.session_state.playlists)
    save_json(FAVORITES_FILE, st.session_state.favorites)

NETEASE_RED = "#C20C0C"
NETEASE_DARK = "#2B2B2B"
NETEASE_LIGHT = "#333333"
NETEASE_GRAY = "#999999"
NETEASE_WHITE = "#FFFFFF"

CSS = f"""
<style>
    .stApp {{
        background-color: #1A1A1A;
        color: {NETEASE_WHITE};
    }}
    
    section[data-testid="stSidebar"] {{
        background-color: {NETEASE_DARK};
        width: 250px !important;
    }}
    
    .sidebar-content {{
        padding-top: 20px;
    }}
    
    .nav-item {{
        padding: 12px 20px;
        margin: 4px 10px;
        border-radius: 6px;
        cursor: pointer;
        transition: all 0.3s ease;
    }}
    
    .nav-item:hover {{
        background-color: {NETEASE_LIGHT};
    }}
    
    .nav-item.active {{
        background-color: {NETEASE_RED};
    }}
    
    .music-card {{
        background-color: {NETEASE_DARK};
        border-radius: 10px;
        padding: 15px;
        margin: 10px;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
        cursor: pointer;
    }}
    
    .music-card:hover {{
        transform: translateY(-5px);
        box-shadow: 0 10px 25px rgba(0,0,0,0.3);
    }}
    
    .player-bar {{
        position: fixed;
        bottom: 0;
        left: 0;
        right: 0;
        height: 90px;
        background-color: {NETEASE_DARK};
        border-top: 1px solid {NETEASE_LIGHT};
        z-index: 999;
        display: flex;
        align-items: center;
        padding: 0 20px;
    }}
    
    .progress-bar-container {{
        height: 4px;
        background-color: #444;
        border-radius: 2px;
        cursor: pointer;
        position: relative;
    }}
    
    .progress-bar {{
        height: 100%;
        background-color: {NETEASE_RED};
        border-radius: 2px;
        transition: width 0.1s ease;
    }}
    
    .control-btn {{
        background: none;
        border: none;
        color: {NETEASE_WHITE};
        font-size: 24px;
        cursor: pointer;
        padding: 10px;
        border-radius: 50%;
        transition: background-color 0.3s ease;
    }}
    
    .control-btn:hover {{
        background-color: {NETEASE_LIGHT};
    }}
    
    .play-btn {{
        background-color: {NETEASE_RED};
        font-size: 28px;
        width: 45px;
        height: 45px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
    }}
    
    .search-box {{
        background-color: {NETEASE_LIGHT};
        border: none;
        border-radius: 20px;
        padding: 10px 20px;
        color: {NETEASE_WHITE};
        width: 100%;
    }}
    
    .search-box:focus {{
        outline: none;
        box-shadow: 0 0 0 2px {NETEASE_RED};
    }}
    
    .song-row {{
        display: flex;
        align-items: center;
        padding: 12px 15px;
        border-bottom: 1px solid #2A2A2A;
        transition: background-color 0.2s ease;
    }}
    
    .song-row:hover {{
        background-color: #252525;
    }}
    
    .like-btn {{
        color: {NETEASE_GRAY};
        cursor: pointer;
        font-size: 18px;
        transition: color 0.3s ease;
    }}
    
    .like-btn.liked {{
        color: {NETEASE_RED};
    }}
    
    .playlist-cover {{
        width: 100%;
        aspect-ratio: 1;
        background-color: {NETEASE_LIGHT};
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 40px;
        color: {NETEASE_GRAY};
    }}
    
    .main-content {{
        padding-bottom: 100px;
    }}
    
    div[data-testid="stVerticalBlock"] > div:first-child {{
        padding-bottom: 100px;
    }}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

PAGES = {
    "首页": "home",
    "发现音乐": "discover",
    "我的音乐": "my_music",
    "播放列表": "playlists",
    "收藏": "favorites"
}

with st.sidebar:
    st.markdown("## 🎵 网易云音乐")
    st.markdown("---")
    
    for page_name, page_id in PAGES.items():
        if st.session_state.get("current_page") == page_id:
            st.markdown(f'<div class="nav-item active">📋 {page_name}</div>', unsafe_allow_html=True)
        else:
            if st.button(f"📋 {page_name}", key=f"nav_{page_id}", use_container_width=True):
                st.session_state.current_page = page_id
                st.rerun()
    
    st.markdown("---")
    
    st.subheader("⚙️ 设置")
    music_folders = st.text_area(
        "音乐文件夹路径（每行一个）",
        value="\n".join(st.session_state.config.get("music_folders", [])),
        placeholder="C:\\Music\nD:\\Downloads\\Music"
    )
    
    if st.button("💾 保存音乐文件夹", use_container_width=True):
        folders = [f.strip() for f in music_folders.split("\n") if f.strip()]
        st.session_state.config["music_folders"] = folders
        save_all_data()
        st.success("音乐文件夹已保存！")

if "current_page" not in st.session_state:
    st.session_state.current_page = "home"

def render_player_bar():
    current_song = st.session_state.config.get("current_song")
    
    col1, col2, col3 = st.columns([2, 4, 2])
    
    with col1:
        if current_song:
            cover_bytes = get_cover_image(current_song.get("cover"))
            if cover_bytes:
                st.image(cover_bytes, width=50)
            else:
                st.markdown('<div style="width:50px;height:50px;background-color:#333;border-radius:4px;display:flex;align-items:center;justify-content:center;">🎵</div>', unsafe_allow_html=True)
            
            st.markdown(f"**{current_song['title'][:15]}**")
            st.caption(current_song['artist'][:15])
        else:
            st.markdown("未选择歌曲")
    
    with col2:
        st.markdown("<div style='text-align: center;'>", unsafe_allow_html=True)
        
        play_mode = st.session_state.config.get("play_mode", "sequence")
        mode_icon = {
            "sequence": "🔄",
            "loop": "🔁",
            "random": "🎲"
        }
        
        mode_cols = st.columns([1, 1, 1, 1, 1])
        with mode_cols[0]:
            if st.button(f"{mode_icon[play_mode]}", key="mode_btn"):
                modes = ["sequence", "loop", "random"]
                current_idx = modes.index(play_mode) if play_mode in modes else 0
                next_mode = modes[(current_idx + 1) % 3]
                st.session_state.config["play_mode"] = next_mode
                save_all_data()
        
        with mode_cols[1]:
            if st.button("⏮️", key="prev_btn"):
                if st.session_state.config.get("current_playlist"):
                    playlist = st.session_state.config["current_playlist"]
                    current_idx = st.session_state.config.get("current_index", 0)
                    if st.session_state.config.get("play_mode") == "random":
                        import random
                        new_idx = random.randint(0, len(playlist) - 1)
                    else:
                        new_idx = (current_idx - 1) % len(playlist)
                    
                    if playlist and 0 <= new_idx < len(playlist):
                        st.session_state.config["current_song"] = playlist[new_idx]
                        st.session_state.config["current_index"] = new_idx
                        st.session_state.is_playing = True
                        save_all_data()
        
        with mode_cols[2]:
            if st.session_state.is_playing:
                if st.button("⏸️", key="pause_btn", type="primary"):
                    st.session_state.is_playing = False
            else:
                if st.button("▶️", key="play_btn", type="primary"):
                    if current_song:
                        st.session_state.is_playing = True
        
        with mode_cols[3]:
            if st.button("⏭️", key="next_btn"):
                if st.session_state.config.get("current_playlist"):
                    playlist = st.session_state.config["current_playlist"]
                    current_idx = st.session_state.config.get("current_index", 0)
                    if st.session_state.config.get("play_mode") == "random":
                        import random
                        new_idx = random.randint(0, len(playlist) - 1)
                    else:
                        new_idx = (current_idx + 1) % len(playlist)
                    
                    if playlist and 0 <= new_idx < len(playlist):
                        st.session_state.config["current_song"] = playlist[new_idx]
                        st.session_state.config["current_index"] = new_idx
                        st.session_state.is_playing = True
                        save_all_data()
        
        with mode_cols[4]:
            vol = st.slider("音量", 0.0, 1.0, st.session_state.config.get("volume", 0.7), 
                           key="volume_slider", label_visibility="collapsed")
            if vol != st.session_state.config.get("volume"):
                st.session_state.config["volume"] = vol
                save_all_data()
        
        st.markdown("</div>", unsafe_allow_html=True)
        
        if current_song:
            duration = current_song.get("duration", 0)
            progress = st.session_state.current_progress
            st.markdown(
                f"<div class='progress-bar-container'>"
                f"<div class='progress-bar' style='width: {progress * 100 if duration > 0 else 0}%'></div>"
                f"</div>",
                unsafe_allow_html=True
            )
            st.caption(f"{format_duration(progress * duration if duration > 0 else 0)} / {format_duration(duration)}")
    
    with col3:
        if current_song:
            is_favorite = current_song.get("file_path") in st.session_state.favorites.get("songs", [])
            if st.button("❤️" if is_favorite else "🤍", key="favorite_btn"):
                song_path = current_song.get("file_path")
                if song_path in st.session_state.favorites["songs"]:
                    st.session_state.favorites["songs"].remove(song_path)
                    if song_path in st.session_state.playlists.get("我喜欢的音乐", []):
                        st.session_state.playlists["我喜欢的音乐"].remove(song_path)
                else:
                    st.session_state.favorites["songs"].append(song_path)
                    if "我喜欢的音乐" not in st.session_state.playlists:
                        st.session_state.playlists["我喜欢的音乐"] = []
                    if song_path not in st.session_state.playlists["我喜欢的音乐"]:
                        st.session_state.playlists["我喜欢的音乐"].append(song_path)
                save_all_data()
                st.rerun()

def render_home():
    st.header("🏠 首页")
    
    music_files = get_music_files(st.session_state.config.get("music_folders", []))
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.subheader("🎶 推荐歌单")
        
        if music_files:
            playlists_grid = st.columns(4)
            
            default_cover_url = "https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=music%20album%20cover%20art%20dark%20theme%20red%20accent&image_size=square"
            
            for i, playlist_name in enumerate(list(st.session_state.playlists.keys())[:4]):
                with playlists_grid[i]:
                    st.markdown('<div class="music-card">', unsafe_allow_html=True)
                    st.image(default_cover_url, use_container_width=True)
                    st.markdown(f"**{playlist_name}**")
                    song_count = len(st.session_state.playlists[playlist_name])
                    st.caption(f"{song_count} 首歌")
                    if st.button(f"▶ 播放全部", key=f"play_pl_{i}"):
                        if st.session_state.playlists[playlist_name]:
                            playlist_songs = []
                            all_music = {m["file_path"]: m for m in music_files}
                            for path in st.session_state.playlists[playlist_name]:
                                if path in all_music:
                                    playlist_songs.append(all_music[path])
                            
                            if playlist_songs:
                                st.session_state.config["current_playlist"] = playlist_songs
                                st.session_state.config["current_index"] = 0
                                st.session_state.config["current_song"] = playlist_songs[0]
                                st.session_state.is_playing = True
                                save_all_data()
                                st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.info("请先在左侧设置中添加音乐文件夹")
    
    with col2:
        st.subheader("🔥 排行榜")
        
        if music_files:
            for i, song in enumerate(music_files[:5]):
                st.markdown('<div class="song-row">', unsafe_allow_html=True)
                col_rank, col_info = st.columns([1, 5])
                with col_rank:
                    st.markdown(f"**{i+1}**")
                with col_info:
                    st.markdown(f"**{song['title']}**")
                    st.caption(song['artist'])
                
                if st.button("▶️", key=f"chart_play_{i}"):
                    current_playlist = music_files
                    idx = current_playlist.index(song) if song in current_playlist else 0
                    st.session_state.config["current_playlist"] = current_playlist
                    st.session_state.config["current_index"] = idx
                    st.session_state.config["current_song"] = song
                    st.session_state.is_playing = True
                    save_all_data()
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.info("暂无音乐数据")

def render_discover():
    st.header("🎵 发现音乐")
    
    search_query = st.text_input("🔍 搜索歌曲、歌手、专辑...", placeholder="输入关键词搜索")
    
    music_files = get_music_files(st.session_state.config.get("music_folders", []))
    
    if search_query:
        filtered_songs = [
            song for song in music_files
            if search_query.lower() in song["title"].lower() or
               search_query.lower() in song["artist"].lower() or
               search_query.lower() in song["album"].lower()
        ]
        st.subheader(f"搜索结果 ({len(filtered_songs)})")
        songs_to_show = filtered_songs
    else:
        songs_to_show = music_files
    
    if songs_to_show:
        for idx, song in enumerate(songs_to_show):
            col1, col2, col3, col4, col5 = st.columns([1, 3, 2, 2, 1])
            
            with col1:
                cover_bytes = get_cover_image(song.get("cover"))
                if cover_bytes:
                    st.image(cover_bytes, width=50)
                else:
                    st.markdown('<div style="width:50px;height:50px;background-color:#333;border-radius:4px;display:flex;align-items:center;justify-content:center;">🎵</div>', unsafe_allow_html=True)
            
            with col2:
                st.markdown(f"**{song['title']}**")
                st.caption(song['artist'])
            
            with col3:
                st.markdown(f"`{song['album']}`")
            
            with col4:
                st.caption(format_duration(song['duration']))
            
            with col5:
                song_path = song['file_path']
                is_favorite = song_path in st.session_state.favorites.get("songs", [])
                
                if st.button("❤️" if is_favorite else "🤍", key=f"like_{idx}"):
                    if song_path in st.session_state.favorites["songs"]:
                        st.session_state.favorites["songs"].remove(song_path)
                        if "我喜欢的音乐" in st.session_state.playlists:
                            if song_path in st.session_state.playlists["我喜欢的音乐"]:
                                st.session_state.playlists["我喜欢的音乐"].remove(song_path)
                    else:
                        st.session_state.favorites["songs"].append(song_path)
                        if "我喜欢的音乐" not in st.session_state.playlists:
                            st.session_state.playlists["我喜欢的音乐"] = []
                        if song_path not in st.session_state.playlists["我喜欢的音乐"]:
                            st.session_state.playlists["我喜欢的音乐"].append(song_path)
                    save_all_data()
                    st.rerun()
                
                if st.button("▶️", key=f"play_{idx}"):
                    current_playlist = songs_to_show if search_query else music_files
                    song_idx = current_playlist.index(song) if song in current_playlist else 0
                    st.session_state.config["current_playlist"] = current_playlist
                    st.session_state.config["current_index"] = song_idx
                    st.session_state.config["current_song"] = song
                    st.session_state.is_playing = True
                    save_all_data()
                    st.rerun()
            
            st.markdown("---")
    else:
        if search_query:
            st.warning("未找到匹配的歌曲")
        else:
            st.info("请先在左侧设置中添加音乐文件夹")

def render_my_music():
    st.header("🎧 我的音乐")
    
    music_files = get_music_files(st.session_state.config.get("music_folders", []))
    
    if not music_files:
        st.info("请先在左侧设置中添加音乐文件夹")
        return
    
    tab1, tab2, tab3 = st.tabs(["全部歌曲", "按歌手", "按专辑"])
    
    with tab1:
        st.subheader(f"全部歌曲 ({len(music_files)})")
        
        for idx, song in enumerate(music_files):
            col1, col2, col3, col4, col5 = st.columns([1, 3, 2, 2, 1])
            
            with col1:
                cover_bytes = get_cover_image(song.get("cover"))
                if cover_bytes:
                    st.image(cover_bytes, width=50)
                else:
                    st.markdown('<div style="width:50px;height:50px;background-color:#333;border-radius:4px;display:flex;align-items:center;justify-content:center;">🎵</div>', unsafe_allow_html=True)
            
            with col2:
                st.markdown(f"**{song['title']}**")
                st.caption(song['artist'])
            
            with col3:
                st.markdown(f"`{song['album']}`")
            
            with col4:
                st.caption(format_duration(song['duration']))
            
            with col5:
                if st.button("▶️", key=f"my_play_{idx}"):
                    st.session_state.config["current_playlist"] = music_files
                    st.session_state.config["current_index"] = idx
                    st.session_state.config["current_song"] = song
                    st.session_state.is_playing = True
                    save_all_data()
                    st.rerun()
            
            st.markdown("---")
    
    with tab2:
        artists = {}
        for song in music_files:
            artist = song['artist']
            if artist not in artists:
                artists[artist] = []
            artists[artist].append(song)
        
        st.subheader(f"歌手列表 ({len(artists)})")
        
        for artist, songs in sorted(artists.items()):
            with st.expander(f"🎤 {artist} ({len(songs)} 首)"):
                for idx, song in enumerate(songs):
                    col1, col2, col3 = st.columns([3, 2, 1])
                    with col1:
                        st.markdown(f"**{song['title']}**")
                    with col2:
                        st.caption(song['album'])
                    with col3:
                        if st.button("▶️", key=f"artist_play_{artist}_{idx}"):
                            st.session_state.config["current_playlist"] = songs
                            st.session_state.config["current_index"] = idx
                            st.session_state.config["current_song"] = song
                            st.session_state.is_playing = True
                            save_all_data()
                            st.rerun()
    
    with tab3:
        albums = {}
        for song in music_files:
            album = song['album']
            if album not in albums:
                albums[album] = []
            albums[album].append(song)
        
        st.subheader(f"专辑列表 ({len(albums)})")
        
        for album, songs in sorted(albums.items()):
            with st.expander(f"💿 {album} ({len(songs)} 首)"):
                for idx, song in enumerate(songs):
                    col1, col2, col3 = st.columns([3, 2, 1])
                    with col1:
                        st.markdown(f"**{song['title']}**")
                    with col2:
                        st.caption(song['artist'])
                    with col3:
                        if st.button("▶️", key=f"album_play_{album}_{idx}"):
                            st.session_state.config["current_playlist"] = songs
                            st.session_state.config["current_index"] = idx
                            st.session_state.config["current_song"] = song
                            st.session_state.is_playing = True
                            save_all_data()
                            st.rerun()

def render_playlists():
    st.header("📝 播放列表")
    
    col1, col2 = st.columns([2, 1])
    
    with col2:
        st.subheader("➕ 创建新歌单")
        new_playlist_name = st.text_input("歌单名称", placeholder="输入歌单名称")
        if st.button("创建歌单", use_container_width=True):
            if new_playlist_name and new_playlist_name not in st.session_state.playlists:
                st.session_state.playlists[new_playlist_name] = []
                save_all_data()
                st.success(f"歌单 '{new_playlist_name}' 创建成功！")
                st.rerun()
            elif new_playlist_name in st.session_state.playlists:
                st.error("歌单已存在！")
    
    with col1:
        st.subheader(f"我的歌单 ({len(st.session_state.playlists)})")
        
        music_files = get_music_files(st.session_state.config.get("music_folders", []))
        all_music = {m["file_path"]: m for m in music_files}
        
        for playlist_name, song_paths in st.session_state.playlists.items():
            with st.expander(f"🎵 {playlist_name} ({len(song_paths)} 首)", expanded=True):
                if song_paths:
                    if st.button(f"▶ 播放全部 - {playlist_name}", key=f"play_all_{playlist_name}"):
                        playlist_songs = []
                        for path in song_paths:
                            if path in all_music:
                                playlist_songs.append(all_music[path])
                        
                        if playlist_songs:
                            st.session_state.config["current_playlist"] = playlist_songs
                            st.session_state.config["current_index"] = 0
                            st.session_state.config["current_song"] = playlist_songs[0]
                            st.session_state.is_playing = True
                            save_all_data()
                            st.rerun()
                    
                    for idx, song_path in enumerate(song_paths):
                        song = all_music.get(song_path)
                        if song:
                            col_song, col_play, col_remove = st.columns([5, 1, 1])
                            with col_song:
                                st.markdown(f"**{song['title']}** - {song['artist']}")
                            with col_play:
                                if st.button("▶️", key=f"pl_play_{playlist_name}_{idx}"):
                                    playlist_songs = []
                                    for path in song_paths:
                                        if path in all_music:
                                            playlist_songs.append(all_music[path])
                                    
                                    if playlist_songs:
                                        st.session_state.config["current_playlist"] = playlist_songs
                                        st.session_state.config["current_index"] = idx
                                        st.session_state.config["current_song"] = song
                                        st.session_state.is_playing = True
                                        save_all_data()
                                        st.rerun()
                            with col_remove:
                                if st.button("🗑️", key=f"pl_remove_{playlist_name}_{idx}"):
                                    st.session_state.playlists[playlist_name].remove(song_path)
                                    save_all_data()
                                    st.rerun()
                else:
                    st.caption("歌单为空")
                
                if music_files:
                    st.markdown("---")
                    st.markdown("**添加歌曲到歌单:**")
                    
                    add_song = st.selectbox(
                        f"选择歌曲添加到 {playlist_name}",
                        options=[m["title"] + " - " + m["artist"] for m in music_files],
                        key=f"add_song_{playlist_name}"
                    )
                    
                    if st.button(f"添加到 {playlist_name}", key=f"btn_add_{playlist_name}"):
                        selected_idx = [m["title"] + " - " + m["artist"] for m in music_files].index(add_song)
                        selected_song = music_files[selected_idx]
                        song_path = selected_song["file_path"]
                        
                        if song_path not in st.session_state.playlists[playlist_name]:
                            st.session_state.playlists[playlist_name].append(song_path)
                            save_all_data()
                            st.success(f"已添加到 '{playlist_name}'")
                            st.rerun()
                        else:
                            st.warning("歌曲已在歌单中")

def render_favorites():
    st.header("❤️ 我的收藏")
    
    music_files = get_music_files(st.session_state.config.get("music_folders", []))
    all_music = {m["file_path"]: m for m in music_files}
    
    tab1, tab2 = st.tabs(["收藏的歌曲", "收藏的歌单"])
    
    with tab1:
        favorite_song_paths = st.session_state.favorites.get("songs", [])
        favorite_songs = [all_music[path] for path in favorite_song_paths if path in all_music]
        
        st.subheader(f"收藏的歌曲 ({len(favorite_songs)})")
        
        if favorite_songs:
            for idx, song in enumerate(favorite_songs):
                col1, col2, col3, col4, col5 = st.columns([1, 3, 2, 2, 1])
                
                with col1:
                    cover_bytes = get_cover_image(song.get("cover"))
                    if cover_bytes:
                        st.image(cover_bytes, width=50)
                    else:
                        st.markdown('<div style="width:50px;height:50px;background-color:#333;border-radius:4px;display:flex;align-items:center;justify-content:center;">🎵</div>', unsafe_allow_html=True)
                
                with col2:
                    st.markdown(f"**{song['title']}**")
                    st.caption(song['artist'])
                
                with col3:
                    st.markdown(f"`{song['album']}`")
                
                with col4:
                    st.caption(format_duration(song['duration']))
                
                with col5:
                    if st.button("❤️", key=f"fav_play_{idx}"):
                        song_path = song.get("file_path")
                        if song_path in st.session_state.favorites["songs"]:
                            st.session_state.favorites["songs"].remove(song_path)
                            if "我喜欢的音乐" in st.session_state.playlists:
                                if song_path in st.session_state.playlists["我喜欢的音乐"]:
                                    st.session_state.playlists["我喜欢的音乐"].remove(song_path)
                        save_all_data()
                        st.rerun()
                    
                    if st.button("▶️", key=f"fav_play_btn_{idx}"):
                        st.session_state.config["current_playlist"] = favorite_songs
                        st.session_state.config["current_index"] = idx
                        st.session_state.config["current_song"] = song
                        st.session_state.is_playing = True
                        save_all_data()
                        st.rerun()
                
                st.markdown("---")
        else:
            st.info("还没有收藏的歌曲，去发现音乐里收藏一些吧！")
    
    with tab2:
        favorite_playlists = st.session_state.favorites.get("playlists", [])
        st.subheader(f"收藏的歌单 ({len(favorite_playlists)})")
        
        if favorite_playlists:
            for playlist_name in favorite_playlists:
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.markdown(f"**🎵 {playlist_name}**")
                with col2:
                    if st.button(f"取消收藏", key=f"unfav_pl_{playlist_name}"):
                        st.session_state.favorites["playlists"].remove(playlist_name)
                        save_all_data()
                        st.rerun()
                st.markdown("---")
        else:
            st.info("还没有收藏的歌单")

current_page = st.session_state.current_page

if current_page == "home":
    render_home()
elif current_page == "discover":
    render_discover()
elif current_page == "my_music":
    render_my_music()
elif current_page == "playlists":
    render_playlists()
elif current_page == "favorites":
    render_favorites()

st.markdown("---")
render_player_bar()

if st.session_state.is_playing and st.session_state.config.get("current_song"):
    import time
    current_song = st.session_state.config["current_song"]
    duration = current_song.get("duration", 0)
    
    audio_data = None
    try:
        with open(current_song["file_path"], "rb") as f:
            audio_bytes = f.read()
            audio_data = base64.b64encode(audio_bytes).decode()
    except Exception:
        pass
    
    if audio_data:
        audio_html = f"""
        <audio id="audio-player" autoplay style="display:none;">
            <source src="data:audio/mp3;base64,{audio_data}" type="audio/mpeg">
        </audio>
        """
        st.markdown(audio_html, unsafe_allow_html=True)
        
        progress_update_js = f"""
        <script>
        const audio = document.getElementById('audio-player');
        if (audio) {{
            audio.volume = {st.session_state.config.get('volume', 0.7)};
            audio.onended = function() {{
                // Song ended - this will be handled in next render
            }};
        }}
        </script>
        """
        st.markdown(progress_update_js, unsafe_allow_html=True)
