#Load the fuckin source into memory
#What are the stuff that i can analyse from a fucking music file?
#use that stuff to make a plot, a real-time plot

import librosa
from scipy.fft import fft
from scipy.signal import spectrogram
import numpy as np
import soundfile as sf
import matplotlib.pyplot as plt

audio_file="song2.wav"
waveform, sampling_rate = librosa.load(audio_file,sr=None)
print(f"Sampling rate: {sampling_rate} Hz")

amplitude_range = np.max(waveform) - np.min(waveform)

audio_data, sampling_rate=sf.read(audio_file)
bitdepth=audio_data.dtype.itemsize
print("Amplitude Range: ",amplitude_range)
print("Bit-depth: ",bitdepth)

#plots the waveform 
plt.figure(figsize=(8,4))
librosa.display.waveshow(waveform,sr=sampling_rate)
plt.xlabel('time')
plt.ylabel('amplitude')
plt.title('audio waveform')
plt.grid(True)
plt.show()

#plots the frequency spectrum using fft
spectrum = fft(waveform)
frequencies_arr = np.fft.fftfreq(len(spectrum),1/sampling_rate)
plt.figure(figsize=(8,4))
plt.plot(frequencies_arr[:len(frequencies_arr)//2],np.abs(spectrum[:len(spectrum)//2]))
plt.xlabel("frequency(Hz)")
plt.ylabel("Amplitude")
plt.title("frequency spectrum")
plt.grid(True)
plt.show()