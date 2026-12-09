import numpy as np

class SpectrumAnalyzer:
    def __init__(self,fft_size:int=2048,num_bars:int=48,sample_rate:int = 44100):
        self.fft_size = fft_size
        self.num_bars = num_bars
        self.window = np.hanning(fft_size).astype(np.float32)
        max_bin = fft_size//2
        self.bin_indices = np.arange(max_bin+1,dtype=np.float32)
        hz_per_bin = sample_rate/fft_size

        edge_hz = np.geomspace(30.0,min(15000.0,sample_rate*0.45),num_bars+1)
        self.edges_bin = np.clip(np.round(edge_hz/hz_per_bin).astype(int),1,max_bin)
        self.centers_bin = 0.5*(self.edges_bin[:-1]+self.edges_bin[1:])

        self.bin_slices:list[tuple[int,int]]=[]
        for i in range(num_bars):
            start = int(self.edges_bin[i])
            end = max(start+1,int(self.edges_bin[i+1]))
            self.bin_slices.append((start,min(end,max_bin+1)))
        self.tilt_db=np.linspace(0.0,12.0,num_bars,dtype=np.float32)
        self.bars = np.zeros(num_bars,dtype=np.float32)

        self.peaks = np.zeros(num_bars,dtype=np.float32)
        self.peak_hold = np.zeros(num_bars,dtype=np.float32)
        
    def process(self,samples:np.ndarray)->np.ndarray:
        if len(samples)!=self.fft_size:
            return self.bars
        spectrum = np.abs(np.fft.rfft(samples*self.window))/(self.fft_size*0.5)
        raw_bands = np.empty(self.num_bars,dtype=np.float32)
        interp_vals= np.interp(self.centers_bin,self.bin_indices,spectrum)
        for i in range(self.num_bars):
            b0,b1 = self.edges_bin[i],self.edges_bin[i+1]
            if(b1-b0)<1.5:
                raw_bands[i]=interp_vals[i]
            else:
                band = spectrum[int(b0):int(np.ceil(b1))+1]
                rms = np.sqrt(np.mean(band*band))
                peak = np.max(band)
                raw_bands[i] = 0.7*peak+0.3*rms
        # for i,(start,end) in enumerate(self.bin_slices):
        #     band = spectrum[start:end]
        #     raw_bands[i] = np.sqrt(np.mean(band*band))
        db = 20*np.log10(raw_bands+1e-7)+self.tilt_db
        linear = np.clip((db+52.0)/46,0.0,1.0)
        target=linear**1.6

        rising = target>self.bars
        alpha = np.where(rising,0.88,0.42)
        self.bars += alpha*(target -self.bars)

        new_peak = self.bars>=self.peaks
        self.peak_hold = np.where(new_peak,12,np.maximum(0,self.peak_hold-1))
        falling = self.peak_hold==0
        self.peaks =  np.where(falling,np.maximum(0.0,self.peaks-0.018),self.peaks)
        
        return self.bars