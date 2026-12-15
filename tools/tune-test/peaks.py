import numpy as np
from scipy import signal
sr = 44100; t = np.arange(sr * 20) / sr; rng = np.random.default_rng(1)
sos = signal.butter(4, 80, 'hp', fs=sr, output='sos')
b, a = signal.iirfilter(1, 200, btype='low', fs=sr)  # placeholder, shelf done below
def shelf(x, g_db, f0=200):
    A = 10 ** (g_db / 40); w0 = 2 * np.pi * f0 / sr; S = 1; al = np.sin(w0) / 2 * np.sqrt((A + 1 / A) * (1 / S - 1) + 2)
    c = np.cos(w0); sq = 2 * np.sqrt(A) * al
    b = [A * ((A + 1) - (A - 1) * c + sq), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - sq)]
    a = [(A + 1) + (A - 1) * c + sq, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - sq]
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x)
def mix(bass_hz, bass_amp, drive):
    kick = np.zeros_like(t)
    for k in np.arange(0, 20, 0.5):
        i = int(k * sr); n = int(0.25 * sr); tt = np.arange(n) / sr
        kick[i:i + n] += np.sin(2 * np.pi * (45 + 80 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12)
    x = bass_amp * np.sin(2 * np.pi * bass_hz * t) + 0.8 * kick + 0.25 * np.sin(2 * np.pi * 440 * t) + 0.2 * np.sin(2 * np.pi * 1320 * t) + 0.08 * rng.standard_normal(len(t))
    x = np.clip(x * drive, -1, 1)          # mastered right up to full level, clipped/limited
    return x
cases = {"bass 52 Hz, heavy limit": mix(52, 0.8, 2.0), "bass 52 Hz, light limit": mix(52, 0.6, 1.0), "bass 41 Hz, heavy limit": mix(41, 0.9, 2.5),
         "bass 98 Hz, heavy limit": mix(98, 0.8, 2.0), "55 Hz square wave (worst case)": np.sign(np.sin(2 * np.pi * 55 * t))}
for name, x in cases.items():
    y = shelf(signal.sosfilt(sos, x), -3.0)
    pk = lambda z: 20 * np.log10(np.abs(z[sr:]).max()); rms = lambda z: 20 * np.log10(np.sqrt((z[sr:] ** 2).mean()))
    print(f"{name:34s} in peak {pk(x):5.1f} dB rms {rms(x):6.1f} | after cut+bass: peak {pk(y):5.1f} dB rms {rms(y):6.1f} | with the 3 dB turn-down: peak {pk(y)-3:5.1f}")
