"""Render I Saw Three Ships: formant voice synth, 4 predominant WAVs + 4 stems."""
import numpy as np, subprocess, os, json
from scipy.io import wavfile
from scipy.signal import fftconvolve
from midi import parse, notes

SR = 44100
SONG = 'I_Saw_Three_Ships'
OUT = '/home/claude/i3s/out'; os.makedirs(OUT, exist_ok=True); os.makedirs(OUT + '/audio', exist_ok=True)
fmt_, div, trs = parse('/home/claude/i3s/in/song.mid')

# tempo map (single tempo here, but handle generally)
tempos = sorted((t, int.from_bytes(d, 'big')) for t, k, s, d in trs[0] if k == 'meta' and s == 0x51)
def tsec(tick):
    s = 0.0; last_t, us = 0, 500000
    for t, u in tempos:
        if t >= tick: break
        s += (t - last_t) * us / 1e6 / div; last_t, us = t, u
    return s + (tick - last_t) * us / 1e6 / div

PARTS = [('soprano', 'Soprano', 1), ('tenor', 'Tenor', 2), ('baritone', 'Baritone', 3), ('bass', 'Bass', 4)]
FORM = {
    'soprano':  [(720, 90, 1.0), (1180, 110, .55), (2850, 170, .30), (3350, 220, .22)],
    'tenor':    [(650, 90, 1.0), (1080, 110, .55), (2650, 160, .28), (3100, 200, .22)],
    'baritone': [(600, 90, 1.0), (1000, 110, .52), (2500, 160, .25), (2900, 200, .19)],
    'bass':     [(560, 90, 1.0), (950, 110, .50), (2450, 160, .23), (2800, 200, .17)],
}
rng = np.random.default_rng(7)

def formant(f, F):
    a = np.zeros_like(f)
    for fc, bw, g in F: a += g / (1 + ((f - fc) / bw) ** 2)
    return a

def voice(part, f0, dur, vel):
    n = int((dur + 0.12) * SR); t = np.arange(n) / SR
    # pitch: scoop + vibrato
    st = -0.25 * np.exp(-t / 0.04)
    if dur < 3.0:
        rate = 5.3 + rng.uniform(-.2, .2)
        fade = np.clip((t - 0.35) / 0.4, 0, 1)
        st = st + 0.12 * fade * np.sin(2 * np.pi * rate * t + rng.uniform(0, 6.28))
    f = f0 * 2 ** (st / 12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    K = int(5500 // f0)
    ks = np.arange(1, K + 1); fk = ks * f0
    amps = formant(fk, FORM[part]) * ks ** -0.35 * np.exp(-fk / 4000) + 0.03
    y = np.zeros(n)
    for k, a in zip(ks, amps): y += a * np.sin(k * ph + rng.uniform(0, 6.28))
    # envelope
    env = np.ones(n)
    na = int(.05 * SR); env[:na] = (np.arange(na) / na) ** 1.5
    nr = int(.12 * SR); rel0 = int(dur * SR)
    env[rel0:] = 0; seg = min(nr, n - rel0); env[rel0:rel0 + seg] = np.linspace(1, 0, seg)
    env *= 1 + 0.04 * np.sin(2 * np.pi * 0.7 * t + rng.uniform(0, 6.28))
    return y * env * (0.55 + 0.45 * vel / 127)

tracks = {}
endtick = 0
for pid, name, ti in PARTS:
    ns = notes(trs[ti]); endtick = max(endtick, max(n[1] for n in ns))
    tracks[pid] = ns
total = tsec(endtick) + 1.6
N = int(total * SR)
dry = {}
for pid, name, ti in PARTS:
    buf = np.zeros(N); ns = tracks[pid]
    for i, (s, e, p, v) in enumerate(ns):
        if i + 1 < len(ns) and e > ns[i + 1][0]: e = ns[i + 1][0]   # legato overlaps -> monophonic
        t0, t1 = tsec(s), tsec(e)
        y = voice(pid, 440 * 2 ** ((p - 69) / 12), t1 - t0, v)
        a = int(t0 * SR); buf[a:a + len(y)] += y[:N - a]
    dry[pid] = buf / np.abs(buf).max()

# room reverb
L = int(1.4 * SR); ir = rng.standard_normal(L) * np.exp(-np.arange(L) / SR / 0.35)
ir = np.convolve(ir, np.ones(40) / 40, 'same'); ir = np.concatenate([np.zeros(int(.012 * SR)), ir])
ir /= np.sqrt((ir ** 2).sum())
wet = {k: fftconvolve(v, ir)[:N] for k, v in dry.items()}
wscale = max(np.abs(dry[k]).max() for k in dry) / max(np.abs(wet[k]).max() for k in wet)

def pan(x, p):  # constant power, p in [-1,1]
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1)

def write(path, x):
    wavfile.write(path, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))

for pid, name, _ in PARTS:
    mix = np.zeros((N, 2))
    for q, _, _ in PARTS:
        sig = dry[q] * 0.82 + wet[q] * wscale * 0.18
        mix += pan(sig, .35 if q == pid else -.35) * (1.0 if q == pid else 0.2)
    mix *= 10 ** (-1 / 20) / np.abs(mix).max()
    write(f'{OUT}/{SONG}_{name}_predominant.wav', mix)

stems = {q: dry[q] * 0.82 + wet[q] * wscale * 0.11 for q in dry}
g = 0.45 / max(np.abs(s).max() for s in stems.values())
for q, s in stems.items():
    write(f'{OUT}/stem_{q}.wav', (s * g)[:, None])
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{OUT}/stem_{q}.wav', '-ac', '1',
                    '-c:a', 'libmp3lame', '-b:a', '128k', f'{OUT}/audio/{q}.mp3'], check=True)
print('sum peak', np.abs(sum(stems.values()) * g).max())

# bar start times (score numbering: pickup bar = bar 0 = MIDI bar 1)
bar_ticks = div * 3
nbars = (endtick + bar_ticks - 1) // bar_ticks
bars = [round(tsec(i * bar_ticks), 3) for i in range(nbars)]
json.dump(bars, open(f'{OUT}/bars.json', 'w'))
print(len(bars), bars[:3], bars[-1], 'total', total)
