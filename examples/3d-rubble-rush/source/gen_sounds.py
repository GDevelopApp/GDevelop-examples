"""Procedural sounds of Rubble Rush (laser hum, rocket launch, collapse rumble, beep)."""
import os, wave
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'sfx')
os.makedirs(OUT, exist_ok=True)
SR = 44100
rng = np.random.default_rng(1)

def write(name, x):
    x = np.clip(x / (np.max(np.abs(x)) + 1e-9) * 0.9, -1, 1)
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def lowpass(x, alpha):
    y = np.zeros_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += alpha * (v - acc); y[i] = acc
    return y

def laser_loop():
    # 1 s seamless loop: buzzing saw at 110 Hz + 220 Hz with a fast tremolo.
    t = np.arange(SR) / SR
    saw = lambda f: 2 * ((t * f) % 1) - 1
    x = 0.5 * saw(110) + 0.3 * saw(220) + 0.15 * np.sin(2 * np.pi * 1760 * t)
    x *= 0.75 + 0.25 * np.sin(2 * np.pi * 30 * t)
    x += 0.08 * rng.normal(0, 1, len(t))
    return lowpass(x, 0.35)

def rocket():
    n = int(SR * 0.9); t = np.arange(n) / SR
    noise = rng.normal(0, 1, n)
    env = np.minimum(1, t / 0.02) * np.exp(-t * 3.2)
    thump = np.sin(2 * np.pi * (90 - 50 * t) * t) * np.exp(-t * 14)
    return lowpass(noise, 0.25) * env + 0.8 * thump

def rumble():
    n = int(SR * 3.0); t = np.arange(n) / SR
    noise = rng.normal(0, 1, n)
    x = lowpass(lowpass(noise, 0.02), 0.05) * 8
    env = np.minimum(1, t / 0.15) * np.exp(-t * 0.9)
    crackle = (rng.random(n) < 0.002) * rng.normal(0, 1, n) * 3
    return x * env + lowpass(crackle, 0.3) * env

def beep():
    n = int(SR * 0.18); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1320 * t) * np.exp(-t * 18) * (t < 0.09) + np.sin(2 * np.pi * 1760 * t) * np.exp(-(t - 0.09).clip(0) * 18) * (t >= 0.09)

def plant():
    n = int(SR * 0.25); t = np.arange(n) / SR
    clack = rng.normal(0, 1, n) * np.exp(-t * 60)
    tone = np.sin(2 * np.pi * 880 * t) * np.exp(-t * 20) * (t > 0.08)
    return lowpass(clack, 0.4) + 0.4 * tone

if __name__ == '__main__':
    write('laser_loop.wav', laser_loop())
    write('rocket_launch.wav', rocket())
    write('rumble.wav', rumble())
    write('beep.wav', beep())
    write('plant.wav', plant())
    print(os.listdir(OUT))
