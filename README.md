This is a Music Player. Simple, made in Python using raylib and pyray. <br>
As of 08-12-2026, this is a simple music player.<br>
My plan for the audio player:<br>
  - Make it a full fledged music player
  - Add all the features that a normal music player has
  - Try file compression so that music files consume less overhead space in the drive
  - Make it fast!!
  - Port it to C/C++/Rust (Most probably C++ cause Rust seems like a moonshot)
  - Move on to make AI visuals like in old windows media player
<br>My plan for Audio Visualizer:<br>
  - Find a way to recognize mood of each song (Will probably use MTG/essentia)
  - Use an AI visualizer that takes in Audio Analysis data as parameters and generates some abstract visual (looking forward to some repos here)

<br>##How to run this?<br>
<br>You will need python 3.10+ for this (I developed this in 3.14.4. You might wanna get that but as far as I remember, the latest feature used was that of type hinting available in 3.10+)
<br>###1. Clone this Repo
<br>Open your terminal, navigate to the folder where you want to store the project, and download it:
'''
git clone <https://github.com/kaushikcodes-112/legendary-carnival/>
cd <repository-folder-name>
'''
<br>###2. Create a virtual environment
<br>Creating a fresh virtual environment keeps the project's packages isolated from your main system Python.
'''
python -m venv .venv
'''
<br>or if in macOS do:
'''
python3 -m venv .venv
'''
<br>Activate the virtual environment:
<br>in Command Prompt:
'''
.venv\Scripts\activate.bat
'''
<br>in macOS/Linux/Git Bash:
'''
source .venv/bin/activate
'''
<br>###3. Install dependencies
<br>write in your terminal:
'''
pip install -r requirements.txt
'''
<br>###4. Now run the project
<br>Once all packages are installed run the project.
<br>> Go to terminal in the folder where you have the project
'''
cd state
python main.py
'''
<br>Now you can add a folder of music from the + icon in the application.
<br>> The archive folder is just for fun. Initial iteration of the app.
> Yes its made with Gemini. Especially the add folder part cause i was burnt out from the ui part which is also ai generated but with lots of bugs, few of which I fixed, by hand!
Enjoy
