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
NETEASE_RED_LIGHT = "#E3242B"
NETEASE_RED_DARK = "#9B0A0A"

BG_MAIN = "#1E1E2E"
BG_MAIN_LIGHT = "#252538"
BG_MAIN_DARK = "#1A1A28"
BG_ACCENT = "#2D2D40"

CARD_BG = "#28283A"
CARD_BG_LIGHT = "#303045"
CARD_BORDER = "rgba(255,255,255,0.08)"

SIDEBAR_BG = "#161623"
SIDEBAR_BG_LIGHT = "#1C1C2D"

PLAYER_BG = "#1A1A28"
PLAYER_BG_DARK = "#14141F"

NETEASE_LIGHT = "#2A2A2A"
NETEASE_LIGHTER = "#353535"
NETEASE_GRAY = "#999999"
NETEASE_GRAY_LIGHT = "#AAAAAA"
NETEASE_WHITE = "#FFFFFF"
NETEASE_WHITE_OFF = "#E8E8E8"

CSS = f"""
<style>
    .stApp {{
        background: 
            radial-gradient(ellipse at 20% 20%, rgba(194, 12, 12, 0.08) 0%, transparent 50%),
            radial-gradient(ellipse at 80% 80%, rgba(227, 36, 43, 0.05) 0%, transparent 40%),
            radial-gradient(ellipse at 50% 50%, rgba(45, 45, 64, 0.3) 0%, transparent 60%),
            linear-gradient(135deg, {BG_MAIN_DARK} 0%, {BG_MAIN} 35%, {BG_MAIN_LIGHT} 70%, {BG_ACCENT} 100%);
        color: {NETEASE_WHITE};
        min-height: 100vh;
        position: relative;
        overflow-x: hidden;
    }}
    
    .stApp::before {{
        content: '';
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: 
            radial-gradient(circle at 10% 10%, rgba(255,255,255,0.02) 0%, transparent 30%),
            radial-gradient(circle at 90% 90%, rgba(255,255,255,0.015) 0%, transparent 25%),
            radial-gradient(circle at 50% 30%, rgba(194, 12, 12, 0.03) 0%, transparent 40%);
        pointer-events: none;
        z-index: 0;
    }}
    
    .main .block-container {{
        padding-bottom: 120px;
        position: relative;
        z-index: 1;
    }}
    
    section[data-testid="stSidebar"] {{
        background: 
            radial-gradient(ellipse at 50% 10%, rgba(194, 12, 12, 0.1) 0%, transparent 40%),
            linear-gradient(180deg, {SIDEBAR_BG} 0%, {SIDEBAR_BG_LIGHT} 50%, {BG_MAIN_DARK} 100%);
        width: 260px !important;
        border-right: 1px solid rgba(255,255,255,0.06);
        box-shadow: 4px 0 20px rgba(0,0,0,0.25);
        position: relative;
        z-index: 100;
    }}
    
    section[data-testid="stSidebar"]::before {{
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(194, 12, 12, 0.3), transparent);
    }}
    
    section[data-testid="stSidebar"] > div:first-child {{
        background: transparent;
    }}
    
    .sidebar-content {{
        padding-top: 20px;
    }}
    
    .nav-item {{
        padding: 14px 24px;
        margin: 6px 12px;
        border-radius: 10px;
        cursor: pointer;
        transition: all 0.35s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
        font-weight: 500;
        letter-spacing: 0.3px;
    }}
    
    .nav-item::before {{
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.05), transparent);
        transition: left 0.5s ease;
    }}
    
    .nav-item:hover::before {{
        left: 100%;
    }}
    
    .nav-item:hover {{
        background: linear-gradient(90deg, {NETEASE_LIGHT} 0%, {NETEASE_LIGHTER} 100%);
        transform: translateX(5px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    }}
    
    .nav-item.active {{
        background: linear-gradient(90deg, {NETEASE_RED_DARK} 0%, {NETEASE_RED} 100%);
        box-shadow: 0 4px 15px rgba(194, 12, 12, 0.4);
        transform: translateX(5px);
    }}
    
    .nav-item.active::after {{
        content: '';
        position: absolute;
        left: 0;
        top: 50%;
        transform: translateY(-50%);
        width: 4px;
        height: 60%;
        background: linear-gradient(180deg, {NETEASE_RED_LIGHT} 0%, {NETEASE_WHITE} 100%);
        border-radius: 0 3px 3px 0;
    }}
    
    .music-card {{
        background: 
            radial-gradient(ellipse at 30% 20%, rgba(194, 12, 12, 0.08) 0%, transparent 50%),
            linear-gradient(145deg, {CARD_BG} 0%, {CARD_BG_LIGHT} 100%);
        border-radius: 18px;
        padding: 18px;
        margin: 12px;
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        cursor: pointer;
        border: 1px solid {CARD_BORDER};
        position: relative;
        overflow: hidden;
        box-shadow: 
            0 4px 15px rgba(0,0,0,0.2),
            inset 0 1px 0 rgba(255,255,255,0.05);
    }}
    
    .music-card::before {{
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: linear-gradient(135deg, rgba(194, 12, 12, 0.15) 0%, transparent 50%);
        opacity: 0;
        transition: opacity 0.4s ease;
        pointer-events: none;
    }}
    
    .music-card:hover::before {{
        opacity: 1;
    }}
    
    .music-card:hover {{
        transform: translateY(-10px) scale(1.03);
        box-shadow: 
            0 25px 50px rgba(0,0,0,0.35),
            0 0 40px rgba(194, 12, 12, 0.2),
            inset 0 1px 0 rgba(255,255,255,0.1);
        border-color: rgba(194, 12, 12, 0.35);
    }}
    
    .music-card img {{
        border-radius: 14px;
        transition: transform 0.4s ease, box-shadow 0.4s ease;
    }}
    
    .music-card:hover img {{
        transform: scale(1.08);
        box-shadow: 0 12px 30px rgba(0,0,0,0.35);
    }}
    
    .player-bar {{
        position: fixed;
        bottom: 0;
        left: 0;
        right: 0;
        height: 100px;
        background: 
            radial-gradient(ellipse at 50% 0%, rgba(194, 12, 12, 0.08) 0%, transparent 40%),
            linear-gradient(180deg, rgba(26, 26, 40, 0.96) 0%, rgba(20, 20, 31, 0.98) 100%);
        backdrop-filter: blur(25px);
        -webkit-backdrop-filter: blur(25px);
        border-top: 1px solid rgba(255,255,255,0.08);
        z-index: 9999;
        display: flex;
        align-items: center;
        padding: 0 24px;
        box-shadow: 
            0 -8px 40px rgba(0,0,0,0.4),
            0 -1px 0 rgba(194, 12, 12, 0.15);
    }}
    
    .player-bar::before {{
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(194, 12, 12, 0.5), transparent);
    }}
    
    .progress-bar-container {{
        height: 6px;
        background: linear-gradient(90deg, #2A2A2A 0%, #353535 100%);
        border-radius: 3px;
        cursor: pointer;
        position: relative;
        transition: height 0.2s ease;
        overflow: hidden;
    }}
    
    .progress-bar-container:hover {{
        height: 10px;
    }}
    
    .progress-bar {{
        height: 100%;
        background: linear-gradient(90deg, {NETEASE_RED_DARK} 0%, {NETEASE_RED} 50%, {NETEASE_RED_LIGHT} 100%);
        border-radius: 3px;
        transition: width 0.1s ease;
        position: relative;
    }}
    
    .progress-bar::after {{
        content: '';
        position: absolute;
        right: -3px;
        top: 50%;
        transform: translateY(-50%) scale(0);
        width: 14px;
        height: 14px;
        background: {NETEASE_WHITE};
        border-radius: 50%;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        transition: transform 0.2s ease;
    }}
    
    .progress-bar-container:hover .progress-bar::after {{
        transform: translateY(-50%) scale(1);
    }}
    
    .progress-bar::before {{
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
        animation: shimmer 2s infinite;
    }}
    
    @keyframes shimmer {{
        0% {{ transform: translateX(-100%); }}
        100% {{ transform: translateX(100%); }}
    }}
    
    .control-btn {{
        background: linear-gradient(145deg, rgba(255,255,255,0.08) 0%, rgba(255,255,255,0.02) 100%);
        border: 1px solid rgba(255,255,255,0.1);
        color: {NETEASE_WHITE_OFF};
        font-size: 22px;
        cursor: pointer;
        padding: 12px;
        border-radius: 50%;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        display: flex;
        align-items: center;
        justify-content: center;
        min-width: 44px;
        min-height: 44px;
    }}
    
    .control-btn:hover {{
        background: linear-gradient(145deg, {NETEASE_LIGHT} 0%, {NETEASE_LIGHTER} 100%);
        transform: scale(1.1);
        box-shadow: 0 8px 20px rgba(0,0,0,0.3);
        border-color: rgba(255,255,255,0.2);
        color: {NETEASE_WHITE};
    }}
    
    .control-btn:active {{
        transform: scale(0.95);
        box-shadow: 0 4px 10px rgba(0,0,0,0.3);
    }}
    
    .play-btn-primary {{
        background: linear-gradient(145deg, {NETEASE_RED_LIGHT} 0%, {NETEASE_RED} 50%, {NETEASE_RED_DARK} 100%);
        font-size: 26px;
        width: 54px;
        height: 54px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
        border: none;
        color: {NETEASE_WHITE};
        cursor: pointer;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 6px 20px rgba(194, 12, 12, 0.4);
        position: relative;
        overflow: hidden;
    }}
    
    .play-btn-primary::before {{
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
        transition: left 0.6s ease;
    }}
    
    .play-btn-primary:hover::before {{
        left: 100%;
    }}
    
    .play-btn-primary:hover {{
        transform: scale(1.1);
        box-shadow: 0 10px 30px rgba(194, 12, 12, 0.5),
                    0 0 40px rgba(194, 12, 12, 0.3);
    }}
    
    .play-btn-primary:active {{
        transform: scale(0.95);
        box-shadow: 0 4px 15px rgba(194, 12, 12, 0.4);
    }}
    
    button[data-testid="stBaseButton-secondary"] {{
        background: 
            radial-gradient(ellipse at 30% 30%, rgba(194, 12, 12, 0.05) 0%, transparent 50%),
            linear-gradient(145deg, {CARD_BG} 0%, {CARD_BG_LIGHT} 100%);
        border: 1px solid {CARD_BORDER};
        border-radius: 12px;
        padding: 12px 24px;
        color: {NETEASE_WHITE_OFF};
        font-weight: 500;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
        box-shadow: 
            0 2px 8px rgba(0,0,0,0.15),
            inset 0 1px 0 rgba(255,255,255,0.05);
    }}
    
    button[data-testid="stBaseButton-secondary"]:hover {{
        background: 
            radial-gradient(ellipse at 30% 30%, rgba(194, 12, 12, 0.1) 0%, transparent 50%),
            linear-gradient(145deg, {CARD_BG_LIGHT} 0%, {BG_ACCENT} 100%);
        transform: translateY(-3px);
        box-shadow: 
            0 10px 25px rgba(0,0,0,0.25),
            0 0 20px rgba(194, 12, 12, 0.1),
            inset 0 1px 0 rgba(255,255,255,0.08);
        border-color: rgba(194, 12, 12, 0.35);
        color: {NETEASE_WHITE};
    }}
    
    button[data-testid="stBaseButton-secondary"]:active {{
        transform: translateY(-1px);
        box-shadow: 
            0 5px 15px rgba(0,0,0,0.2),
            inset 0 1px 0 rgba(255,255,255,0.05);
    }}
    
    button[data-testid="stBaseButton-primary"] {{
        background: 
            radial-gradient(ellipse at 30% 30%, rgba(255,255,255,0.2) 0%, transparent 50%),
            linear-gradient(145deg, {NETEASE_RED_LIGHT} 0%, {NETEASE_RED} 100%);
        border: none;
        border-radius: 12px;
        padding: 12px 24px;
        color: {NETEASE_WHITE};
        font-weight: 600;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 
            0 4px 15px rgba(194, 12, 12, 0.35),
            0 0 20px rgba(194, 12, 12, 0.15),
            inset 0 1px 0 rgba(255,255,255,0.2);
    }}
    
    button[data-testid="stBaseButton-primary"]:hover {{
        background: 
            radial-gradient(ellipse at 30% 30%, rgba(255,255,255,0.25) 0%, transparent 50%),
            linear-gradient(145deg, {NETEASE_RED} 0%, {NETEASE_RED_DARK} 100%);
        transform: translateY(-3px);
        box-shadow: 
            0 10px 30px rgba(194, 12, 12, 0.5),
            0 0 40px rgba(194, 12, 12, 0.25),
            inset 0 1px 0 rgba(255,255,255,0.25);
    }}
    
    button[data-testid="stBaseButton-primary"]:active {{
        transform: translateY(-1px);
        box-shadow: 
            0 5px 20px rgba(194, 12, 12, 0.4),
            inset 0 1px 0 rgba(255,255,255,0.15);
    }}
    
    div[data-testid="stTextInput"] > div:first-child {{
        background: 
            radial-gradient(ellipse at 10% 50%, rgba(194, 12, 12, 0.03) 0%, transparent 40%),
            linear-gradient(145deg, {CARD_BG} 0%, {CARD_BG_LIGHT} 100%);
        border: 1px solid {CARD_BORDER};
        border-radius: 25px;
        transition: all 0.3s ease;
        box-shadow: 
            inset 0 2px 4px rgba(0,0,0,0.1),
            0 1px 0 rgba(255,255,255,0.03);
    }}
    
    div[data-testid="stTextInput"] > div:first-child:focus-within {{
        border-color: rgba(194, 12, 12, 0.5);
        box-shadow: 
            0 0 0 3px rgba(194, 12, 12, 0.15),
            0 4px 15px rgba(0,0,0,0.2),
            inset 0 2px 4px rgba(0,0,0,0.1);
        background: 
            radial-gradient(ellipse at 10% 50%, rgba(194, 12, 12, 0.06) 0%, transparent 40%),
            linear-gradient(145deg, {CARD_BG} 0%, {CARD_BG_LIGHT} 100%);
    }}
    
    input {{
        color: {NETEASE_WHITE} !important;
        background-color: transparent !important;
    }}
    
    input::placeholder {{
        color: {NETEASE_GRAY} !important;
    }}
    
    div[data-testid="stHorizontalBlock"] {{
        gap: 12px;
    }}
    
    hr {{
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(194, 12, 12, 0.2), rgba(255,255,255,0.1), rgba(194, 12, 12, 0.2), transparent);
        margin: 24px 0;
    }}
    
    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px;
        background: 
            radial-gradient(ellipse at 50% 0%, rgba(194, 12, 12, 0.05) 0%, transparent 40%),
            linear-gradient(90deg, {CARD_BG} 0%, {CARD_BG_LIGHT} 100%);
        border-radius: 14px;
        padding: 8px;
        border: 1px solid {CARD_BORDER};
        box-shadow: 
            0 4px 15px rgba(0,0,0,0.15),
            inset 0 1px 0 rgba(255,255,255,0.05);
    }}
    
    .stTabs [data-baseweb="tab"] {{
        background: transparent;
        border-radius: 10px;
        padding: 14px 28px;
        color: {NETEASE_GRAY};
        font-weight: 500;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        border: none;
    }}
    
    .stTabs [data-baseweb="tab"]:hover {{
        background: rgba(194, 12, 12, 0.08);
        color: {NETEASE_WHITE_OFF};
    }}
    
    .stTabs [aria-selected="true"] {{
        background: 
            radial-gradient(ellipse at 30% 30%, rgba(255,255,255,0.15) 0%, transparent 50%),
            linear-gradient(145deg, {NETEASE_RED_LIGHT} 0%, {NETEASE_RED} 100%) !important;
        color: {NETEASE_WHITE} !important;
        box-shadow: 
            0 4px 15px rgba(194, 12, 12, 0.4),
            0 0 20px rgba(194, 12, 12, 0.2),
            inset 0 1px 0 rgba(255,255,255,0.2);
    }}
    
    .stExpander {{
        background: 
            radial-gradient(ellipse at 10% 10%, rgba(194, 12, 12, 0.04) 0%, transparent 40%),
            linear-gradient(145deg, {CARD_BG} 0%, {CARD_BG_LIGHT} 100%);
        border: 1px solid {CARD_BORDER};
        border-radius: 14px;
        margin-bottom: 16px;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 
            0 4px 15px rgba(0,0,0,0.15),
            inset 0 1px 0 rgba(255,255,255,0.05);
    }}
    
    .stExpander:hover {{
        border-color: rgba(194, 12, 12, 0.3);
        box-shadow: 
            0 8px 25px rgba(0,0,0,0.2),
            0 0 20px rgba(194, 12, 12, 0.1),
            inset 0 1px 0 rgba(255,255,255,0.08);
    }}
    
    div[data-testid="stExpander"] details {{
        border-radius: 12px;
    }}
    
    div[data-testid="stExpander"] summary {{
        background: transparent;
        border-radius: 12px;
        padding: 16px 20px;
        font-weight: 500;
        transition: all 0.3s ease;
    }}
    
    div[data-testid="stExpander"] summary:hover {{
        background: rgba(255,255,255,0.03);
    }}
    
    .song-row {{
        display: flex;
        align-items: center;
        padding: 16px 20px;
        border-bottom: 1px solid rgba(255,255,255,0.04);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        border-radius: 10px;
        margin: 6px 0;
        background: transparent;
    }}
    
    .song-row:hover {{
        background: 
            radial-gradient(ellipse at 5% 50%, rgba(194, 12, 12, 0.12) 0%, transparent 40%),
            linear-gradient(90deg, {CARD_BG} 0%, {CARD_BG_LIGHT} 100%);
        transform: translateX(8px);
        box-shadow: 
            0 6px 20px rgba(0,0,0,0.25),
            0 0 15px rgba(194, 12, 12, 0.08),
            inset 0 1px 0 rgba(255,255,255,0.05);
        border-bottom-color: transparent;
    }}
    
    .song-row img {{
        border-radius: 10px;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }}
    
    .song-row:hover img {{
        transform: scale(1.12);
        box-shadow: 0 6px 18px rgba(0,0,0,0.35);
    }}
    
    h1, h2, h3 {{
        background: linear-gradient(90deg, {NETEASE_WHITE} 0%, {NETEASE_GRAY_LIGHT} 50%, rgba(194, 12, 12, 0.8) 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }}
    
    h1 {{
        font-weight: 700;
        letter-spacing: -0.5px;
        margin-bottom: 28px;
        text-shadow: 0 2px 10px rgba(0,0,0,0.2);
    }}
    
    h2 {{
        font-weight: 600;
        margin-bottom: 20px;
    }}
    
    .playlist-cover {{
        width: 100%;
        aspect-ratio: 1;
        background: 
            radial-gradient(ellipse at 30% 20%, rgba(194, 12, 12, 0.15) 0%, transparent 50%),
            linear-gradient(135deg, {CARD_BG} 0%, {CARD_BG_LIGHT} 100%);
        border-radius: 16px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 52px;
        color: {NETEASE_GRAY};
        border: 1px solid {CARD_BORDER};
        transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
        box-shadow: 
            0 4px 15px rgba(0,0,0,0.2),
            inset 0 1px 0 rgba(255,255,255,0.05);
    }}
    
    .playlist-cover::before {{
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: linear-gradient(135deg, rgba(194, 12, 12, 0.2) 0%, transparent 50%);
        opacity: 0;
        transition: opacity 0.4s ease;
    }}
    
    .playlist-cover:hover::before {{
        opacity: 1;
    }}
    
    .playlist-cover:hover {{
        transform: scale(1.06);
        box-shadow: 
            0 20px 45px rgba(0,0,0,0.35),
            0 0 35px rgba(194, 12, 12, 0.15),
            inset 0 1px 0 rgba(255,255,255,0.1);
        border-color: rgba(194, 12, 12, 0.35);
    }}
    
    .main-content {{
        padding-bottom: 120px;
    }}
    
    div[data-testid="stVerticalBlock"] > div:first-child {{
        padding-bottom: 120px;
    }}
    
    div[data-testid="stSlider"] {{
        padding: 8px 0;
    }}
    
    div[data-testid="stSlider"] > div:first-child {{
        background: 
            radial-gradient(ellipse at 10% 50%, rgba(194, 12, 12, 0.03) 0%, transparent 40%),
            linear-gradient(90deg, {CARD_BG} 0%, {CARD_BG_LIGHT} 100%);
        border-radius: 12px;
        padding: 8px 14px;
        border: 1px solid {CARD_BORDER};
        box-shadow: 
            inset 0 2px 4px rgba(0,0,0,0.1),
            0 1px 0 rgba(255,255,255,0.03);
    }}
    
    @keyframes pulse-glow {{
        0%, 100% {{
            box-shadow: 0 0 20px rgba(194, 12, 12, 0.3);
        }}
        50% {{
            box-shadow: 0 0 40px rgba(194, 12, 12, 0.5);
        }}
    }}
    
    .playing-indicator {{
        animation: pulse-glow 2s ease-in-out infinite;
    }}
    
    @keyframes slideUp {{
        from {{
            opacity: 0;
            transform: translateY(20px);
        }}
        to {{
            opacity: 1;
            transform: translateY(0);
        }}
    }}
    
    .animate-slide-up {{
        animation: slideUp 0.5s ease-out forwards;
    }}
    
    @keyframes fadeIn {{
        from {{ opacity: 0; }}
        to {{ opacity: 1; }}
    }}
    
    .animate-fade-in {{
        animation: fadeIn 0.6s ease-out forwards;
    }}
    
    ::-webkit-scrollbar {{
        width: 8px;
        height: 8px;
    }}
    
    ::-webkit-scrollbar-track {{
        background: rgba(255,255,255,0.03);
        border-radius: 4px;
    }}
    
    ::-webkit-scrollbar-thumb {{
        background: linear-gradient(180deg, rgba(255,255,255,0.2) 0%, rgba(255,255,255,0.1) 100%);
        border-radius: 4px;
        transition: background 0.3s ease;
    }}
    
    ::-webkit-scrollbar-thumb:hover {{
        background: linear-gradient(180deg, {NETEASE_RED} 0%, {NETEASE_RED_DARK} 100%);
    }}
    
    div[data-testid="stMarkdownContainer"] p {{
        transition: color 0.3s ease;
    }}
    
    .stSuccess, .stInfo, .stWarning, .stError {{
        border-radius: 12px;
        border: none;
        box-shadow: 0 8px 20px rgba(0,0,0,0.3);
    }}
    
    .stSuccess {{
        background: linear-gradient(90deg, rgba(34, 197, 94, 0.2) 0%, rgba(34, 197, 94, 0.1) 100%);
        border-left: 4px solid #22C55E;
    }}
    
    .stInfo {{
        background: linear-gradient(90deg, rgba(59, 130, 246, 0.2) 0%, rgba(59, 130, 246, 0.1) 100%);
        border-left: 4px solid #3B82F6;
    }}
    
    .stWarning {{
        background: linear-gradient(90deg, rgba(245, 158, 11, 0.2) 0%, rgba(245, 158, 11, 0.1) 100%);
        border-left: 4px solid #F59E0B;
    }}
    
    .stError {{
        background: linear-gradient(90deg, rgba(239, 68, 68, 0.2) 0%, rgba(239, 68, 68, 0.1) 100%);
        border-left: 4px solid #EF4444;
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
