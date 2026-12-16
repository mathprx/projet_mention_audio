import numpy as np
import sounddevice as sd
import matplotlib.pyplot as plt
from scipy.signal import correlate

class Beamformer:
    def __init__(self, fs=44100, N_inputs=1):
        self.fs = fs
        self.N_inputs = N_inputs # Microphone array size
        
        self.input = None
        self.output = None
        self.lag = None
        self.gain = None
        self.noise = None
        self.snr = None
        
    def process(self, input_signal, margin=0.25, plot=False):
        """Joue et enregistre le signal mono, puis estime son SNR."""
        fs = self.fs
        x = np.asarray(input_signal, dtype=float)
        if x.ndim > 1:
            x = x.mean(axis=1)  # mono
        if x.ndim != 1 or not np.all(np.isfinite(x)):
            raise ValueError("Le signal doit être un tableau audio fini")
        if not np.isfinite(margin) or margin < 0:
            raise ValueError("La marge doit être positive ou nulle")
        m = int(margin * fs)
        if len(x) <= 2 * m:
            raise ValueError("Signal trop court pour la marge demandée")
        if not np.any(x):
            raise ValueError("Le signal d'entrée est silencieux")

        # Silence avant/après : le début du son n'est pas coupé et la fin absorbe la latence
        pad_before, pad_after = fs // 2, fs
        self.output = None
        self.lag = None
        self.gain = None
        self.noise = None
        self.snr = None
        self.input = np.concatenate([np.zeros(pad_before), x, np.zeros(pad_after)])
        out = sd.playrec(self.input, fs, channels=1)
        sd.wait()
        self.output = out[:, 0]

        self.calculate_SNR(start=pad_before + m, stop=pad_before + len(x) - m)

        if plot:
            plt.plot(self.output)
            plt.show()
        return self.snr

    def calculate_SNR(self, start, stop):
        """Estime le SNR reçu à partir du silence initial et de la fenêtre utile.

        Le bruit de fond est supposé stable entre les deux fenêtres. La puissance
        utile inclut les éventuelles distorsions et le bruit présent dans la source.
        """
        self.lag = None
        self.gain = None
        self.noise = None
        self.snr = None
        if self.input is None or self.output is None:
            raise ValueError("Aucun enregistrement disponible")
        if start < 0 or stop > len(self.input) or stop <= start:
            raise ValueError("Fenêtre de signal invalide")

        c = correlate(self.output, self.input, mode="full")
        self.lag = int(np.argmax(np.abs(c)) - (len(self.input) - 1))

        if start + self.lag < 0 or stop + self.lag > len(self.output):
            raise ValueError(f"Fenêtre hors de l'enregistrement (lag={self.lag})")

        noise_start = int(0.1 * self.fs)
        noise_stop = int(0.4 * self.fs)
        if noise_stop <= noise_start or noise_stop > self.fs // 2 + self.lag:
            raise ValueError("La fenêtre de bruit ne précède pas le signal reçu")
        self.noise = self.output[noise_start:noise_stop]
        signal = self.output[start + self.lag:stop + self.lag]
        noise_power = np.var(self.noise)
        total_power = np.var(signal)
        if not np.isfinite(noise_power) or noise_power <= 0:
            raise ValueError("La puissance du bruit mesuré doit être finie et non nulle")
        if not np.isfinite(total_power) or total_power <= noise_power:
            raise ValueError("La puissance du signal reçu ne dépasse pas celle du bruit")

        self.snr = 10 * np.log10((total_power - noise_power) / noise_power)
        return self.snr
