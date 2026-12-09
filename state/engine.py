import time
import threading
import numpy as np
from pathlib import Path
import pyray as rl
from dataclasses import dataclass

SUPPORTED_EXT = {".mp3",".flac",".wav",".ogg",".qoa"}

@dataclass(frozen=True)
class PlaybackSnapshot:
    state:str #Stopped, Playing, Paused
    repeat_mode:str #off, all, one
    current_idx: int
    title:str
    played:float
    total:float

def scan_tracks(paths)->list[Path]:
    tracks=[]
    for raw in paths:
        p = Path(raw).expanduser()
        if p.is_dir():
            tracks.extend(f for f in p.rglob("*") if f.suffix.lower() in SUPPORTED_EXT)
        elif p.exists() and p.suffix.lower() in SUPPORTED_EXT:
            tracks.append(p)
    return tracks

class AudioEngine:
    def __init__(self, tracks:list[Path]|None=None,fft_size:int=1024):
        self.playlist: list[Path] = list(tracks) if tracks else []
        self.current_idx:int = -1
        self.current_title:str = "No Track Loaded"
        self.total_length:float = 0.0

        self.music = None
        self.state:str = "STOPPED"
        self.repeat_mode:str = "OFF"
        self.volume:float = 0.85
        
        self.fft_size = fft_size
        self._sample_buf = np.zeros(fft_size,dtype=np.float32)
        self._processor_cb = rl.ffi.callback("void(void*,unsigned int)")(self._on_audio_mixed)
        rl.attach_audio_mixed_processor(self._processor_cb)

        self._lock = threading.Lock()
        self._running = True
        self._thread = threading.Thread(target=self._stream_worker,daemon=True)
        self._thread.start()
        
    def _on_audio_mixed(self,buffer_data,frames:int):
        if frames<=0:
            return
        raw = rl.ffi.buffer(buffer_data,frames*8)
        stereo = np.frombuffer(raw,dtype=np.float32)
        mono = 0.5*(stereo[0::2]+stereo[1::2])
        n= len(mono)
        if n>= self.fft_size:
            self._sample_buf[:] = mono[-self.fft_size:]
        else:
            self._sample_buf[:-n] = self._sample_buf[n:]
            self._sample_buf[-n:] = mono
    def get_audio_samples(self) ->np.ndarray:
        return self._sample_buf.copy()
    def _unload_locked(self):
            if self.music is not None:
                rl.stop_music_stream(self.music)
                rl.unload_music_stream(self.music)
                self.music = None
            self.total_length=0.0

    def _load_and_play_locked(self,idx:int):
        self._unload_locked()
        track = self.playlist[idx]
        self.current_idx = idx
        self.current_title = track.stem

        self.music=rl.load_music_stream(str(track))
        self.music.looping = False
        self.total_length = rl.get_music_time_length(self.music)
        rl.set_music_volume(self.music,self.volume)
        rl.play_music_stream(self.music)
        self.state="PLAYING"
    def add_track(self,new_tracks:list[Path]):
            if not new_tracks:
                return
            prev_len = len(self.playlist)
            self.playlist.extend(new_tracks)
            if prev_len==0:
                self.play_index(0)
    def play_index(self, index:int):
        if not (0<=index<len(self.playlist)):
            return
        with self._lock:
            self._load_and_play_locked(idx=index)
    def toggle_pause(self):
        with self._lock:
            if self.state == "PLAYING" and self.music:
                rl.pause_music_stream(self.music)
                self.state="PAUSED"
                return
            elif self.state == "PAUSED" and self.music:
                rl.resume_music_stream(self.music)
                self.state = "PLAYING"
                return
            elif self.state == "STOPPED" and self.playlist:
                self._load_and_play_locked(self.current_idx if self.current_idx>=0 else 0)
    def stop(self):
        with self._lock:
            if self.music:
                rl.stop_music_stream(self.music)
                rl.seek_music_stream(self.music,0.0)
            self.state="STOPPED"
    def next_track(self,auto_advance:bool = False):
        if not self.playlist:
            return
        if auto_advance and self.repeat_mode == "ONE":
            self.play_index(self.current_idx)
            return
        next_index = self.current_idx+1
        if next_index < len(self.playlist):
            self.play_index(next_index)
        elif self.repeat_mode == "ALL":
            self.play_index(0)
        else:
            self.stop()
    def prev_track(self):
        if not self.playlist:
            return
        with self._lock:
            played = rl.get_music_time_played(self.music) if self.music else 0.0
        if played >3.0:
            self.play_index(self.current_idx)
        elif self.repeat_mode == "ALL":
            self.play_index((self.current_idx-1)%len(self.playlist))
        else:
            self.play_index(max(0,self.current_idx-1))
    def seek(self, seconds:float):
        with self._lock:
            if self.music and self.state!="STOPPED":
                clamped = max(0.0,min(self.total_length-0.1,seconds))
                rl.seek_music_stream(self.music,clamped)
    def cycle_repeat(self):
        modes = ("OFF","ALL","ONE")
        self.repeat_mode = modes[(modes.index(self.repeat_mode)+1)%3]

    def get_snapshot(self) -> PlaybackSnapshot:
        with self._lock:
            played = rl.get_music_time_played(self.music) if self.music else 0.0
            return PlaybackSnapshot(self.state,self.repeat_mode,self.current_idx,self.current_title,played,self.total_length)
    def _stream_worker(self):
        while self._running:
            finished = False
            with self._lock:
                if self.music and self.state=="PLAYING":
                    rl.update_music_stream(self.music)
                    played =rl.get_music_time_played(self.music)
                    if self.total_length>0 and played >=(self.total_length -0.05):
                        finished = True
            if finished:
                self.next_track(auto_advance=True)
            time.sleep(0.01)
    def shutdown(self):
        self._running= False
        self._thread.join(timeout=0.5)
        rl.detach_audio_mixed_processor(self._processor_cb)
        with self._lock:
            self._unload_locked()