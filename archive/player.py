import pyray as rl
import sys
import time
import threading

rl.set_config_flags(rl.FLAG_WINDOW_ALWAYS_RUN)
rl.init_window(800,400,"Audio Stream")
rl.set_target_fps(60)
rl.init_audio_device()
file = str(sys.argv[1])

music = rl.load_music_stream(file)
rl.play_music_stream(music)

paused = False
running = True
audio_lock = threading.Lock()

def stream_worker():
    while running:
        with audio_lock:
            if not paused:
                rl.update_music_stream(music)
        time.sleep(0.01)

threading.Thread(target=stream_worker, daemon=True).start()

btn_rect = rl.Rectangle(40,230,140,45)

while not rl.window_should_close():
    mouse = rl.get_mouse_position()
    hovered = rl.check_collision_point_rec(mouse,btn_rect)

    clicked = hovered and rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT)

    if clicked or rl.is_key_pressed(rl.KEY_SPACE):
        with audio_lock:
            paused = not paused
            if paused:
                rl.pause_music_stream(music)
            else:
                rl.resume_music_stream(music)
    
    
    #rl.update_music_stream(music)
    rl.begin_drawing()
    rl.clear_background(rl.Color(15,10,25,255))

    with audio_lock:
        played = rl.get_music_time_played(music)
    status = "PAUSED" if paused else "PLAYING"
    #played = rl.get_music_time_played(music)
    rl.draw_text(f"{status}: {file}\n{played:.1f}s",40,180,24,rl.SKYBLUE)
    btn_color = rl.Color(50,30,20,255) if hovered else rl.Color(35,35,35,255)
    rl.draw_rectangle_rec(btn_rect,btn_color)
    label = "PLAY" if paused else "PAUSE"
    rl.draw_text(label,int(btn_rect.x+38),int(btn_rect.y+12),20,rl.RAYWHITE)
    rl.end_drawing()
running = False
rl.unload_music_stream(music)
rl.close_audio_device()
rl.close_window()