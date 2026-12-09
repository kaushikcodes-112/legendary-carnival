from pathlib import Path
from dataclasses import dataclass
import numpy as np
import pyray as rl
from engine import PlaybackSnapshot

BG_MAIN = rl.Color(15, 18, 25, 255)
BG_SIDEBAR = rl.Color(21, 25, 35, 255)
BTN_IDLE = rl.Color(28, 32, 44, 255)
BTN_HOVER = rl.Color(42, 48, 64, 255)
BTN_ACTIVE = rl.Color(55, 85, 130, 255)
TRACK_BG = rl.Color(35, 40, 54, 255)
ROW_ACTIVE = rl.Color(36, 56, 84, 255)

def load_ui_font(size:int=24)->rl.Font:
    font_path = Path("C:/Windows/Fonts/verdana.ttf")
    if font_path.exists():
        font = rl.load_font_ex(str(font_path),size,None,0)
        rl.set_texture_filter(font.texture,rl.TEXTURE_FILTER_BILINEAR)
        return font
    return rl.get_font_default()
@dataclass(frozen=True)
class UIEvent:
    toggle_pause: bool=False
    stop: bool= False
    next_track:bool=False
    prev_track:bool=False
    cycle_repeat:bool = False
    seek_seconds:float|None =None
    select_index:int|None =None
    selected_folder:Path|None = None

def format_time(seconds:float)->str:
    sec = max(0,int(seconds))
    return f"{sec // 60:02d}:{sec%60:02d}"

class PlayerUI:
    def __init__(self, width:int = 920, height:int = 480):
        self.font = load_ui_font(24)
        self.width = width
        self.height = height
        self.sidebar_w = 320
        self.deck_w = width - self.sidebar_w
        self.row_height =34
        self.visible_rows = (height-46)//self.row_height
        self.scroll_offset = 0

        self.seek_rect = rl.Rectangle(35,210,self.deck_w-70,8)
        self.seek_hitbox = rl.Rectangle(35,202,self.deck_w-70,24)

        btn_y=260
        cx = self.deck_w//2
        self.prev_rect = rl.Rectangle(cx-125,btn_y+4,44,40)
        self.play_rect = rl.Rectangle(cx-70, btn_y,56,48)
        self.stop_rect = rl.Rectangle(cx-3,btn_y+4,44,40)
        self.next_rect = rl.Rectangle(cx+52, btn_y+4,44,40)
        self.rep_rect = rl.Rectangle(cx+110,btn_y+8,82,32)

        self.add_folder_rect = rl.Rectangle(self.width - 98, 8, 86, 26)
        self.folder_modal = FolderModal(width, height,self.font)
        self.bar_colors_top =[rl.color_from_hsv(115+(80*i/47.0),0.72,0.98) for i in range (48)]
        self.bar_colors_bot =[rl.color_from_hsv(195-(80*i/47.0),0.85,0.38) for i in range (48)]

    def _text(self, text:str,x:float,y:float,size:int,color:rl.Color):
        rl.draw_text_ex(self.font,text,rl.Vector2(x,y),size,1.0,color)

    def _draw_button(self, rect:rl.Rectangle, mouse:rl.Vector2, kind:str|None=None,active:bool=False)->bool:
        hovered = rl.check_collision_point_rec(mouse,rect)
        clicked  = hovered and rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT)
        bg = BTN_ACTIVE if active else (BTN_HOVER if hovered else BTN_IDLE)
        rl.draw_rectangle_rounded(rect,0.28,8,bg)
        if active or hovered:
            rl.draw_rectangle_rounded_lines(rect,0.28,8,rl.SKYBLUE)

        cx = int(rect.x+rect.width/2)
        cy = int(rect.y+rect.height/2)
        if kind =="PLAY":
            rl.draw_triangle(rl.Vector2(cx-6,cy-9),rl.Vector2(cx-6,cy+9),rl.Vector2(cx+9,cy),rl.RAYWHITE)
        elif kind =="PAUSE":
            rl.draw_rectangle(cx - 7,cy-8,5,16,rl.RAYWHITE)
            rl.draw_rectangle(cx+2,cy-8,5,16,rl.RAYWHITE)
        elif kind=="NEXT":
            rl.draw_triangle(rl.Vector2(cx - 8, cy - 7),rl.Vector2(cx - 8, cy + 7),rl.Vector2(cx + 4, cy),rl.RAYWHITE)
            rl.draw_rectangle(cx+5,cy-7,3,14,rl.RAYWHITE)
        elif kind =="PREV":
            rl.draw_rectangle(cx-8,cy-7,3,14,rl.RAYWHITE)
            rl.draw_triangle(rl.Vector2(cx + 8, cy - 7),rl.Vector2(cx - 4, cy),rl.Vector2(cx + 8, cy + 7),rl.RAYWHITE)
        elif kind == "STOP":
            rl.draw_rectangle(cx-6,cy-6,12,12,rl.RAYWHITE)
        elif kind == "REP":
            pass
        
        return clicked
    
    def _draw_visualizer(self,bars:np.ndarray|None,peaks:np.ndarray|None=None):
        x0,y0 = 35,18
        total_w = self.deck_w-70
        max_h=64
        grid_color = rl.Color(42,46,58,255)
        rl.draw_line(x0,y0,x0+total_w,y0,grid_color)
        rl.draw_line(x0,y0+max_h//2,x0+total_w,y0+max_h//2,grid_color)
        rl.draw_line(x0,y0+max_h,x0+total_w,y0+max_h,TRACK_BG)
        if bars is None or len(bars)==0:
            return 0;
        count = len(bars)
        gap=3
        bar_w= max(2,(total_w - gap*(count-1))//count)
        for i,val in enumerate(bars):
            h = max(2,int(float(val)*max_h))
            bx = x0+i*(bar_w+gap)
            by=y0 +max_h-h

            c_top = self.bar_colors_top[i%len(self.bar_colors_top)]
            c_bot = self.bar_colors_bot[i%len(self.bar_colors_bot)]
            rl.draw_rectangle_gradient_v(bx,by,bar_w,h,c_bot,c_top)
            if peaks is not None and i<len(peaks):
                ph = int(float(peaks[i])*max_h)
                if ph>2:
                    py =y0+max_h-ph-2
                    rl.draw_rectangle(bx,max(y0,py),bar_w,2,rl.RAYWHITE)
    
    def draw(self, snap:PlaybackSnapshot, playlist:list[Path],bars=None,peaks=None)->UIEvent:
        mouse = rl.get_mouse_position()
        #foldermodal edit begin
        modal_open = self.folder_modal.active
        # foldermodal edit end
        left_click = rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT) and not modal_open # also foldermodal edit
        #playlist mouse wheel scrolling:
        wheel = rl.get_mouse_wheel_move()
        if wheel!=0 and mouse.x >self.deck_w:
            max_scroll = max(0,len(playlist)-self.visible_rows)
            self.scroll_offset = int(max(0,min(max_scroll,self.scroll_offset-wheel)))
        rl.begin_drawing()
        rl.clear_background(BG_MAIN)
        self._draw_visualizer(bars,peaks)
        self._draw_visualizer(bars=bars)
        #1. Track header
        title = snap.title if playlist else "Drop a music folder or audio files here"
        self._text(title[:39],35,95,22,rl.RAYWHITE)
        state_color = rl.SKYBLUE if snap.state == "PLAYING" else rl.GRAY
        self._text(snap.state,35,130,15,state_color)
        #2. Progress bar & seek interaction
        progress = max(0.0,min(1.0,snap.played/snap.total)) if snap.total>0 else 0.0
        rl.draw_rectangle_rounded(self.seek_rect,0.5,4,TRACK_BG)
        if progress > 0:
            fill = rl.Rectangle(self.seek_rect.x,self.seek_rect.y,self.seek_rect.width*progress,self.seek_rect.height)
            rl.draw_rectangle_rounded(fill,0.5,4,rl.SKYBLUE)
        thumb_x = int(self.seek_rect.x + self.seek_rect.width*progress)
        rl.draw_circle(thumb_x, int(self.seek_rect.y+4),6,rl.RAYWHITE)
        self._text(format_time(snap.played),35,225,14,rl.LIGHTGRAY)
        self._text(format_time(snap.total),int(self.seek_rect.x+self.seek_rect.width -42),225,14,rl.LIGHTGRAY)
        seek_target = None
        if left_click and snap.total>0 and rl.check_collision_point_rec(mouse,self.seek_hitbox):
            ratio = max(0.0, min(1.0,(mouse.x-self.seek_rect.x)/self.seek_rect.width))
            seek_target = ratio*snap.total
        #3. Transport Button
        prev_clicked = self._draw_button(self.prev_rect,mouse,"PREV")
        play_icon = "PAUSE" if snap.state=="PLAYING" else "PLAY"
        play_clicked = self._draw_button(self.play_rect,mouse,play_icon,active = (snap.state=="PLAYING"))
        stop_clicked = self._draw_button(self.stop_rect,mouse,"STOP")
        next_clicked = self._draw_button(self.next_rect,mouse,"NEXT")

        rep_active = snap.repeat_mode!="OFF"
        rep_clicked = self._draw_button(self.rep_rect,mouse,"REP",rep_active)
        self._text(f"REP: {snap.repeat_mode}",int(self.rep_rect.x+10),int(self.rep_rect.y+9),13,rl.RAYWHITE if rep_active else rl.GRAY)
        #4. Playlist sidebar
        rl.draw_rectangle(self.deck_w,0,self.sidebar_w,self.height,BG_SIDEBAR)
        self._text(f"PLAYLIST ({len(playlist)})",self.deck_w+15,14,16,rl.SKYBLUE)
        #folderModal edit begin
        if not modal_open and self._draw_button(self.add_folder_rect, mouse,"TEXT"):
            self.folder_modal.open()
        self._text("+ Folder", int(self.add_folder_rect.x + 12), int(self.add_folder_rect.y + 6), 14, rl.SKYBLUE)
        #foldermodal edit end
        rl.draw_line(self.deck_w,40,self.width,40,TRACK_BG)


        selected_idx =None
        for row in range(self.visible_rows):
            idx = self.scroll_offset+row
            if idx>=len(playlist):
                break
            y=46+row*self.row_height
            is_current= idx==snap.current_idx
            if is_current:
                rl.draw_rectangle_rounded(rl.Rectangle(self.deck_w+8,y,self.sidebar_w-16,30),0.2,6,ROW_ACTIVE)
            label = f"{idx+1}. {playlist[idx].stem}"[:32]
            self._text(label,self.deck_w+16,y+7,15,rl.SKYBLUE if is_current else rl.LIGHTGRAY)
            if left_click and mouse.x>self.deck_w and y<=mouse.y<y+self.row_height:
                selected_idx =idx
        
        #
        # 5. Draw FolderModal on top of everything if active
        chosen_folder = self.folder_modal.draw(mouse)
        #
        rl.end_drawing()
        return UIEvent(
            toggle_pause=play_clicked,
            stop=stop_clicked,
            next_track=next_clicked,
            prev_track=prev_clicked,
            cycle_repeat=rep_clicked,
            seek_seconds=seek_target,
            select_index=selected_idx,
            selected_folder=chosen_folder
            )

#UI for opening folders
class FolderModal:
    """100% Raylib directory browser overlay—zero external GUI libraries."""
    def __init__(self, width: int, height: int,font:rl.Font):
        self.font = font
        self.active = False
        self.current_dir = Path.home()
        self.entries: list[Path] = []
        self.scroll = 0
        self.visible_rows = 8

        # Centered modal geometry
        self.box = rl.Rectangle(width // 2 - 260, height // 2 - 190, 520, 380)
        self.select_btn = rl.Rectangle(self.box.x + 20, self.box.y + 332, 180, 34)
        self.cancel_btn = rl.Rectangle(self.box.x + 212, self.box.y + 332, 100, 34)
    def _text(self,text:str,x:float,y:float,size:int,color:rl.Color):
        rl.draw_text_ex(self.font,text,rl.Vector2(x,y),size,1.0,color)

    def open(self):
        self.active = True
        self._load_dir(self.current_dir)

    def _load_dir(self, path: Path | None):
        self.scroll = 0
        # If navigating above a drive root (e.g. C:\ -> ..), show available drives
        if path is None:
            self.current_dir = None
            self.entries = [Path(f"{d}:/") for d in "CDEFGHIJKLMNOPQRSTUVWXYZ" if Path(f"{d}:/").exists()]
            return

        self.current_dir = path
        try:
            dirs = [p for p in path.iterdir() if p.is_dir() and not p.name.startswith(".")]
            self.entries = sorted(dirs, key=lambda p: p.name.lower())
        except OSError:
            self.entries = []

    def draw(self, mouse: rl.Vector2) -> Path | None:
        """Draws the modal when active. Returns the chosen Path if confirmed, else None."""
        if not self.active:
            return None

        left_click = rl.is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT)
        wheel = rl.get_mouse_wheel_move()
        if wheel != 0:
            max_scroll = max(0, (len(self.entries) + 1) - self.visible_rows)
            self.scroll = int(max(0, min(max_scroll, self.scroll - wheel)))

        # Dim background & draw modal card
        rl.draw_rectangle(0, 0, int(self.box.x * 2 + self.box.width), int(self.box.y * 2 + self.box.height), rl.Color(0, 0, 0, 175))
        rl.draw_rectangle_rounded(self.box, 0.06, 8, BG_SIDEBAR)
        rl.draw_rectangle_rounded_lines(self.box, 0.06, 8, rl.SKYBLUE)

        header = str(self.current_dir) if self.current_dir else "Select Drive"
        self._text(header[-52:], int(self.box.x + 18), int(self.box.y + 16), 16, rl.SKYBLUE)
        rl.draw_line(int(self.box.x), int(self.box.y + 44), int(self.box.x + self.box.width), int(self.box.y + 44), TRACK_BG)

        # Build display list with ".." parent entry at index 0
        display_items = [(".. (Up)", "PARENT")] + [(f"[DIR]  {p.name}", p) for p in self.entries]

        for row in range(self.visible_rows):
            idx = self.scroll + row
            if idx >= len(display_items):
                break
            label, target = display_items[idx]
            row_rect = rl.Rectangle(self.box.x + 14, self.box.y + 52 + row * 33, self.box.width - 28, 29)
            hovered = rl.check_collision_point_rec(mouse, row_rect)

            if hovered:
                rl.draw_rectangle_rounded(row_rect, 0.2, 6, BTN_HOVER)
                if left_click:
                    if target == "PARENT":
                        if self.current_dir is None:
                            pass
                        elif self.current_dir.parent == self.current_dir:
                            self._load_dir(None)  # Jump to drive list
                        else:
                            self._load_dir(self.current_dir.parent)
                    else:
                        self._load_dir(target)
                    break

            self._text(label[:48], int(row_rect.x + 10), int(row_rect.y + 6), 15, rl.RAYWHITE if hovered else rl.LIGHTGRAY)

        # Confirm & Cancel buttons
        sel_hover = rl.check_collision_point_rec(mouse, self.select_btn)
        can_hover = rl.check_collision_point_rec(mouse, self.cancel_btn)

        rl.draw_rectangle_rounded(self.select_btn, 0.25, 6, BTN_ACTIVE if sel_hover else BTN_IDLE)
        self._text("Select This Folder", int(self.select_btn.x + 18), int(self.select_btn.y + 9), 15, rl.RAYWHITE)

        rl.draw_rectangle_rounded(self.cancel_btn, 0.25, 6, BTN_HOVER if can_hover else BTN_IDLE)
        self._text("Cancel", int(self.cancel_btn.x + 24), int(self.cancel_btn.y + 9), 15, rl.LIGHTGRAY)

        if left_click and can_hover:
            self.active = False
        elif left_click and sel_hover and self.current_dir is not None:
            self.active = False
            return self.current_dir

        return None