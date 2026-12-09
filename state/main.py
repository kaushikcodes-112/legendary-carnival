import sys
import pyray as rl
import numpy as np
from dsp import SpectrumAnalyzer
from engine import AudioEngine,scan_tracks
from ui import PlayerUI

WIDTH,HEIGHT = 920,480

def main():
    rl.set_config_flags(rl.FLAG_WINDOW_ALWAYS_RUN)
    rl.init_window(WIDTH,HEIGHT,"Music Player")
    rl.set_target_fps(60)
    rl.init_audio_device()

    initial_tracks = scan_tracks(sys.argv[1:]) if len(sys.argv)>1 else []
    engine = AudioEngine(initial_tracks)
    if engine.playlist:
        engine.play_index(0)
    ui = PlayerUI(WIDTH,HEIGHT)
    dsp = SpectrumAnalyzer(fft_size=engine.fft_size,num_bars=40)
    while not rl.window_should_close():
        #1. dragndrop files or folders
        if rl.is_file_dropped():
            dropped =rl.load_dropped_files()
            paths = [rl.ffi.string(dropped.paths[i]).decode("utf-8") for i in range (dropped.count)]
            rl.unload_dropped_files(dropped)
            engine.add_track(scan_tracks(paths))
        #2.Render UI and collect user events(including file selction)
        snap = engine.get_snapshot()
        bars = dsp.process(engine.get_audio_samples()) if snap.state == "PLAYING" else dsp.process(np.zeros(engine.fft_size,dtype= np.float32))
        events = ui.draw(snap,engine.playlist,bars,dsp.peaks)

        #3. Handle folder selection
        if events.selected_folder is not None:
            engine.add_track(scan_tracks([events.selected_folder]))
        #4. dispatch ui clicks
        if events.toggle_pause:
            engine.toggle_pause()
        if events.stop:
            engine.stop()
        if events.next_track:
            engine.next_track()
        if events.prev_track:
            engine.prev_track()
        if events.cycle_repeat:
            engine.cycle_repeat()
        if events.seek_seconds is not None:
            engine.seek(events.seek_seconds)
        if events.select_index is not None:
            engine.play_index(events.select_index)

        #5. Keyboard Shortcuts
        ctrl_down = rl.is_key_down(rl.KEY_LEFT_CONTROL) or rl.is_key_down(rl.KEY_RIGHT_CONTROL)
        if ctrl_down and rl.is_key_pressed(rl.KEY_O):
            ui.folder_modal,open()
        elif not ui.folder_modal.active:
            if rl.is_key_pressed(rl.KEY_SPACE):
                engine.toggle_pause()
            elif rl.is_key_pressed(rl.KEY_N):
                engine.next_track()
            elif rl.is_key_pressed(rl.KEY_P):
                engine.prev_track()
            elif rl.is_key_pressed(rl.KEY_R):
                engine.cycle_repeat()
            elif rl.is_key_pressed(rl.KEY_RIGHT):
                engine.seek(snap.played+5.0)
            elif rl.is_key_pressed(rl.KEY_LEFT):
                engine.seek(snap.played-5.0)
        elif rl.is_key_pressed(rl.KEY_ESCAPE):
            ui.folder_modal.active = False
    engine.shutdown()
    rl.close_audio_device()
    rl.unload_font(ui.font)
    rl.close_window()

if __name__=="__main__":
    main()
    
