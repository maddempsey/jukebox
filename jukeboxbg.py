from tkinter import Tk, Label, Canvas
from PIL import Image, ImageTk
import vlc
import os

root = Tk()
root.title("Jukebox Background Test")
root.geometry("1200x900")
root.resizable(0, 0)

try:
    bg_image = Image.open("jukebox_bg.png")
    bg_image = bg_image.resize((1200, 900), Image.Resampling.LANCZOS)
    bg_photo = ImageTk.PhotoImage(bg_image)
except Exception as e:
    print(f"Background image not loaded: {e}")
    bg_photo = None

canvas = Canvas(root, width=1200, height=900)
canvas.pack(fill="both", expand=True)

if bg_photo:
    canvas.create_image(0, 0, anchor="nw", image=bg_photo)

# Draw vertical grid lines every 100px
# for x in range(0, 1201, 100):
#     canvas.create_line(x, 0, x, 900, fill="red", dash=(4, 2))
#     canvas.create_text(x+5, 15, text=f"x={x}", fill="red", anchor="nw", font=("Arial", 10, "bold"))

# Draw horizontal grid lines every 100px
#for y in range(0, 901, 100):
#    canvas.create_line(0, y, 1200, y, fill="blue", dash=(4, 2))
#    canvas.create_text(10, y+5, text=f"y={y}", fill="blue", anchor="nw", font=("Arial", 10, "bold"))


# --- Jukebox Controls Area ---

from tkinter import ttk, StringVar, DoubleVar, Listbox, Scrollbar, VERTICAL, BOTH, END, BOTTOM, X, HORIZONTAL, W

# --- VLC Player Setup ---
vlc_dir = os.path.join(os.path.dirname(__file__), "vlc")
os.environ["PATH"] = vlc_dir + ";" + os.environ.get("PATH", "")
os.environ["VLC_PLUGIN_PATH"] = os.path.join(vlc_dir, "plugins")
vlc_instance = vlc.Instance()  # Removed --plugin-path argument
vlc_player = vlc_instance.media_player_new()

# --- Variables ---
current_song = StringVar(root, value='<No song selected>')
song_status = StringVar(root, value='<Not available>')
progress_var = DoubleVar()
playlist_tracks = []
current_index = -1
vlc_media = None


# --- Controls Frame ---
controls_frame = Canvas(root, width=1199, height=199, bg='white', highlightthickness=2, highlightbackground='black')
controls_frame.place(x=0, y=700, width=1199, height=199)


# --- Playlist ListBox ---
playlist = Listbox(controls_frame, font=('Consolas', 13), selectbackground='#f2e9e4', fg="#22223b", bd=0, highlightthickness=0, height=6)
playlist.place(x=20, y=10, width=400, height=120)
scroll_bar = Scrollbar(controls_frame, orient=VERTICAL)
playlist.config(yscrollcommand=scroll_bar.set)
scroll_bar.config(command=playlist.yview)
scroll_bar.place(x=420, y=10, height=120)

# --- Control Buttons ---
def play_song():
    global current_index, vlc_media
    # Detach previous end event to avoid duplicates
    try:
        vlc_player.event_manager().event_detach(vlc.EventType.MediaPlayerEndReached)
    except Exception:
        pass
    index = playlist.curselection()
    if not index:
        if current_index == -1:
            song_status.set("No song selected.")
            return
        index = current_index
    else:
        index = index[0]
        current_index = index
    selected = playlist_tracks[index]
    current_song.set(os.path.basename(selected))
    vlc_media = vlc_instance.media_new(selected)
    vlc_player.set_media(vlc_media)
    vlc_player.play()
    song_status.set(f"Playing: {os.path.basename(selected)}")
    seek_var.set(0)
    # Attach event for end of song to player, not media
    def on_end(event):
        # Schedule next_song to run in the Tkinter mainloop
        root.after(100, lambda: next_song(auto=True))
    vlc_player.event_manager().event_attach(vlc.EventType.MediaPlayerEndReached, on_end)
    # Wait for media to be parsed before updating time display
    def update_after_parse(event):
        update_time_display()
        vlc_media.event_manager().event_detach(vlc.EventType.MediaParsedChanged)
    vlc_media.event_manager().event_attach(vlc.EventType.MediaParsedChanged, update_after_parse)

def stop_song():
    try:
        vlc_player.stop()
        # Do not release here; only release on window close
    except Exception:
        pass
    song_status.set("Song STOPPED")
    progress_var.set(0)

def pause_song():
    vlc_player.pause()
    song_status.set("Song PAUSED")

def resume_song():
    vlc_player.play()
    song_status.set("Song RESUMED")

def next_song(auto=False):
    global current_index
    if playlist_tracks:
        current_index = (current_index + 1) % len(playlist_tracks)
        playlist.selection_clear(0, END)
        playlist.selection_set(current_index)
        play_song()
        if auto:
            vlc_player.play()  # Ensure playback starts automatically
            return

def prev_song():
    global current_index
    if playlist_tracks:
        current_index = (current_index - 1) % len(playlist_tracks)
        playlist.selection_clear(0, END)
        playlist.selection_set(current_index)
        play_song()

def set_volume(val):
    vlc_player.audio_set_volume(int(float(val) * 100))

def format_time(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"

def update_time_display():
    global vlc_media
    if current_index == -1 or not playlist_tracks:
        current_time_var.set("00:00")
        total_time_var.set("00:00")
        return
    try:
        # Use the global vlc_media for duration
        duration = vlc_media.get_duration() / 1000.0 if vlc_media else 0
        if duration <= 0:
            duration = vlc_player.get_length() / 1000.0
        total_time_var.set(format_time(duration))
        pos = vlc_player.get_time() / 1000.0
        current_time_var.set(format_time(pos))
        if duration > 0:
            seek_var.set((pos / duration) * 100)
        controls_frame.after(500, update_time_display)
    except Exception:
        current_time_var.set("00:00")
        total_time_var.set("00:00")

# --- Control Buttons ---
play_btn = ttk.Button(controls_frame, text='▶ Play', width=8, command=play_song)
play_btn.place(x=500, y=20, width=80, height=30)
pause_btn = ttk.Button(controls_frame, text='⏸ Pause', width=8, command=pause_song)
pause_btn.place(x=590, y=20, width=80, height=30)
resume_btn = ttk.Button(controls_frame, text='▶ Resume', width=8, command=resume_song)
resume_btn.place(x=680, y=20, width=80, height=30)
stop_btn = ttk.Button(controls_frame, text='⏹ Stop', width=8, command=stop_song)
stop_btn.place(x=770, y=20, width=80, height=30)
next_btn = ttk.Button(controls_frame, text='⏭ Next', width=8, command=next_song)
next_btn.place(x=860, y=20, width=80, height=30)
prev_btn = ttk.Button(controls_frame, text='⏮ Prev', width=8, command=prev_song)
prev_btn.place(x=950, y=20, width=80, height=30)

# --- Volume Slider ---
volume_lbl = Label(controls_frame, text="Volume", font=("Arial", 10), bg='white')
volume_lbl.place(x=500, y=70)
volume_slider = ttk.Scale(controls_frame, from_=0, to=1, orient=HORIZONTAL, command=set_volume)
volume_slider.set(0.5)
volume_slider.place(x=570, y=70, width=200)
vlc_player.audio_set_volume(50)

# --- Status Bar ---
status_lbl = Label(controls_frame, textvariable=song_status, font=('Arial', 11), anchor=W, bg='white')
status_lbl.place(x=20, y=140, width=400)

# --- Time Display ---
current_time_var = StringVar(value="00:00")
total_time_var = StringVar(value="00:00")
time_lbl = Label(controls_frame, textvariable=current_time_var, font=("Arial", 10), bg='white')
time_lbl.place(x=500, y=100)
duration_lbl = Label(controls_frame, textvariable=total_time_var, font=("Arial", 10), bg='white')
duration_lbl.place(x=950, y=100)


# --- Progress Bar ---
progress_bar = ttk.Progressbar(controls_frame, variable=progress_var, maximum=100, length=500)
progress_bar.place(x=500, y=120, width=500)

# --- Seek Slider ---
seek_var = DoubleVar()
def seek_song(val):
    global vlc_media
    if current_index != -1 and playlist_tracks:
        try:
            duration = vlc_media.get_duration() / 1000.0 if vlc_media else 0
            if duration <= 0:
                duration = vlc_player.get_length() / 1000.0
            percent = float(val)
            pos = (percent / 100.0) * duration
            vlc_player.set_time(int(pos * 1000))
            vlc_player.play()
            current_time_var.set(format_time(pos))
        except Exception as e:
            song_status.set(f"Seek error: {e}")

seek_slider = ttk.Scale(controls_frame, from_=0, to=100, orient=HORIZONTAL, variable=seek_var, command=seek_song)
seek_slider.place(x=500, y=160, width=500)

# --- Load Button ---
def load():
    global playlist_tracks
    from tkinter import filedialog
    directory = filedialog.askdirectory(title="Open a songs directory")
    if not directory:
        return
    audio_exts = ('.mp3', '.wav', '.ogg', '.flac', '.aac', '.m4a')
    tracks = [os.path.join(directory, f) for f in os.listdir(directory) if f.lower().endswith(audio_exts)]
    playlist_tracks = tracks
    playlist.delete(0, END)
    for i, track in enumerate(tracks):
        playlist.insert(END, f"{i+1:02d}. {os.path.basename(track)}")

load_btn = ttk.Button(controls_frame, text='📂 Load Directory', width=15, command=load)
load_btn.place(x=950, y=70, width=120, height=30)

# --- Add handler for window close to clean up VLC ---
def on_close():
    try:
        vlc_player.stop()
        vlc_player.release()
    except Exception:
        pass
    root.destroy()
root.protocol("WM_DELETE_WINDOW", on_close)

root.mainloop()
