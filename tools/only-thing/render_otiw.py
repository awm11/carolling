"""Render The Only Thing I Want for Christmas from its MusicXML: swing, rall., fermatas.
Same formant voice synth and mix spec as the I Saw Three Ships render."""
import numpy as np, subprocess, os, json, sys
from fractions import Fraction as Fr
from scipy.io import wavfile
from scipy.signal import fftconvolve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from musicxml import read
NBARS, BEATS = 22, 4
XML = os.environ.get('XML', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'only-thing.musicxml'))

SR = 44100
SONG = 'The_Only_Thing_I_Want_for_Christmas'
OUT = os.environ.get('OUT', '/home/claude/otiw/out'); os.makedirs(OUT + '/audio', exist_ok=True)
ORDER = [('tenor', 'Tenor'), ('lead', 'Lead'), ('baritone', 'Baritone'), ('bass', 'Bass')]
FORM = {
    'tenor':    [(650, 90, 1.0), (1080, 110, .55), (2650, 160, .28), (3100, 200, .22)],
    'lead':     [(630, 90, 1.0), (1050, 110, .54), (2600, 160, .27), (3000, 200, .21)],
    'baritone': [(600, 90, 1.0), (1000, 110, .52), (2500, 160, .25), (2900, 200, .19)],
    'bass':     [(560, 90, 1.0), (950, 110, .50), (2450, 160, .23), (2800, 200, .17)],
}

# ---- timing: seconds per beat (quarter), beat index 0..87 ----
def beat_len(b):
    bar, k = divmod(b, BEATS); bar += 1           # score bar number
    q = 60 / 64
    if bar <= 17: return q
    if bar == 18: return 60 / (64 - (64 - 48) * (k + 0.5) / 4)      # rall. 64 -> 48
    if bar == 19: return [2.0, 2.0, 0.55, 60 / 60][k]                # fermata, breath, a tempo pickup
    if bar in (20, 21): return 60 / 60
    return 60 / 54 * 1.45                                            # final fermata
TEMPO = 80                      # main tempo (score says 64); everything scales with it
BL = [beat_len(b) * 64 / TEMPO for b in range(NBARS * BEATS)]
CUM = np.concatenate([[0], np.cumsum(BL)])

SWING = Fr(2, 3)   # off-beat eighth lands 2/3 through the beat
def swing(pos):
    whole = int(pos); frac = pos - whole
    return whole + (SWING if frac == Fr(1, 2) else frac)
def tsec(pos):
    pos = float(swing(Fr(pos)))
    i = min(int(pos), len(BL) - 1)
    return CUM[i] + (pos - i) * BL[i]

rng = np.random.default_rng(11)
def formant(f, F):
    a = np.zeros_like(f)
    for fc, bw, g in F: a += g / (1 + ((f - fc) / bw) ** 2)
    return a
def voice(part, f0, dur, vel=80):
    n = int((dur + 0.12) * SR); t = np.arange(n) / SR
    st = -0.25 * np.exp(-t / 0.04)
    if dur < 3.0:
        rate = 5.3 + rng.uniform(-.2, .2)
        st = st + 0.12 * np.clip((t - 0.35) / 0.4, 0, 1) * np.sin(2 * np.pi * rate * t + rng.uniform(0, 6.28))
    ph = 2 * np.pi * np.cumsum(f0 * 2 ** (st / 12)) / SR
    ks = np.arange(1, int(5500 // f0) + 1); fk = ks * f0
    amps = formant(fk, FORM[part]) * ks ** -0.35 * np.exp(-fk / 4000) + 0.03
    y = np.zeros(n)
    for k, a in zip(ks, amps): y += a * np.sin(k * ph + rng.uniform(0, 6.28))
    env = np.ones(n); na = int(.05 * SR); env[:na] = (np.arange(na) / na) ** 1.5
    r0 = int(dur * SR); seg = min(int(.12 * SR), n - r0); env[r0:] = 0; env[r0:r0 + seg] = np.linspace(1, 0, seg)
    env *= 1 + 0.04 * np.sin(2 * np.pi * 0.7 * t + rng.uniform(0, 6.28))
    return y * env * (0.55 + 0.45 * vel / 127)

_x = read(XML)   # notes from Score Blimey's MusicXML export (checked against the PDF)
notes = {pid: _x[pid] for pid, _ in ORDER}
assert all(max(n[1] for n in v) == NBARS * BEATS for v in notes.values())
total = CUM[-1] + 1.8
N = int(total * SR)
dry = {}
for pid, _ in ORDER:
    buf = np.zeros(N)
    for s, e, m in notes[pid]:
        t0, t1 = tsec(s), tsec(e)
        gap = 0.03 if t1 - t0 > 0.2 else 0.015          # tiny articulation between repeated notes
        y = voice(pid, 440 * 2 ** ((m - 69) / 12), max(0.08, t1 - t0 - gap))
        a = int(t0 * SR); buf[a:a + len(y)] += y[:N - a]
    dry[pid] = buf / np.abs(buf).max()

L = int(1.4 * SR); ir = rng.standard_normal(L) * np.exp(-np.arange(L) / SR / 0.35)
ir = np.convolve(ir, np.ones(40) / 40, 'same'); ir = np.concatenate([np.zeros(int(.012 * SR)), ir]); ir /= np.sqrt((ir ** 2).sum())
wet = {k: fftconvolve(v, ir)[:N] for k, v in dry.items()}
wscale = max(np.abs(v).max() for v in dry.values()) / max(np.abs(v).max() for v in wet.values())
def pan(x, p):
    a = (p + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1)
def write(path, x): wavfile.write(path, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))

for pid, name in ORDER:
    mix = np.zeros((N, 2))
    for q, _ in ORDER:
        sig = dry[q] * 0.82 + wet[q] * wscale * 0.18
        mix += pan(sig, .35 if q == pid else -.35) * (1.0 if q == pid else 0.2)
    write(f'{OUT}/{SONG}_{name}_predominant.wav', mix * 10 ** (-1 / 20) / np.abs(mix).max())
stems = {q: dry[q] * 0.82 + wet[q] * wscale * 0.11 for q in dry}
g = 0.45 / max(np.abs(s).max() for s in stems.values())
for q, s in stems.items():
    write(f'{OUT}/stem_{q}.wav', (s * g)[:, None])
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{OUT}/stem_{q}.wav', '-ac', '1',
                    '-c:a', 'libmp3lame', '-b:a', '128k', f'{OUT}/audio/{q}.mp3'], check=True)
bars = [round(float(CUM[i * BEATS]), 3) for i in range(NBARS)]
json.dump(bars, open(f'{OUT}/bars.json', 'w'))
print('bars', len(bars), bars[:4], bars[-1], 'total', round(total, 2))
# sanity: voice order per onset
for pid, _ in ORDER: print(pid, len(notes[pid]), 'notes, range', min(n[2] for n in notes[pid]), max(n[2] for n in notes[pid]))
