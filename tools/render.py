"""Render I Saw Three Ships: 4 verses — 2 drone + 2 four-part harmony.
Parts: Tenor (top), Lead (melody), Baritone, Bass."""
import numpy as np, subprocess, os, json
from scipy.io import wavfile
from scipy.signal import fftconvolve
from midi import parse, notes

SR = 44100
SONG = 'I_Saw_Three_Ships'
OUT = '/home/claude/i3s/out'; os.makedirs(OUT, exist_ok=True); os.makedirs(OUT + '/audio', exist_ok=True)
fmt_, div, trs = parse('/home/claude/i3s/in/song.mid')

# tempo map
tempos = sorted((t, int.from_bytes(d, 'big')) for t, k, s, d in trs[0] if k == 'meta' and s == 0x51)
bpm = 60_000_000 / tempos[0][1]  # constant tempo
bar_ticks = div * 3  # 3/4 time

def tsec(tick):
    s = 0.0; last_t, us = 0, 500000
    for t, u in tempos:
        if t >= tick: break
        s += (t - last_t) * us / 1e6 / div; last_t, us = t, u
    return s + (tick - last_t) * us / 1e6 / div

# MIDI tracks: 1=Tenor(top), 2=Lead(melody), 3=Baritone, 4=Bass
PARTS = [('tenor', 'Tenor', 1), ('lead', 'Lead', 2), ('baritone', 'Baritone', 3), ('bass', 'Bass', 4)]

# --- Voice formants: more differentiated per part ---
# Tenor (top, feminine): bright, higher formants, lighter rolloff
# Lead (melody): clear mid-range, strong singer's formant
# Baritone: warm, rounded, slightly darker
# Bass: deep, dark, strong fundamental, steep high rolloff
FORM = {
    'tenor':    [(730, 80, 1.0), (1220, 100, .60), (2900, 150, .32), (3400, 190, .25)],
    'lead':     [(650, 90, 1.0), (1080, 110, .55), (2650, 160, .30), (3100, 200, .24)],
    'baritone': [(570, 100, 1.0), (940, 120, .48), (2400, 180, .22), (2800, 220, .16)],
    'bass':     [(490, 110, 1.0), (820, 130, .42), (2250, 200, .18), (2550, 240, .12)],
}
# Per-part spectral shaping: (harmonic_rolloff, freq_cutoff, brightness_floor)
TIMBRE = {
    'tenor':    (-0.30, 5000, 0.04),  # gentle rolloff, bright
    'lead':     (-0.35, 4000, 0.03),  # moderate
    'baritone': (-0.40, 3500, 0.02),  # warmer
    'bass':     (-0.50, 2800, 0.02),  # steep rolloff, dark
}
rng = np.random.default_rng(7)

# --- Extract sections from MIDI ---
SEC_A_END = 16 * bar_ticks   # drone section: bars 0-15
SEC_B_START = 16 * bar_ticks  # harmony section: bars 16-32

midi_notes = {}
for pid, name, ti in PARTS:
    midi_notes[pid] = notes(trs[ti])

# Split notes into section A (drone) and section B (harmony)
sec_a = {}  # bars 0-15
sec_b = {}  # bars 16-32
for pid in midi_notes:
    sec_a[pid] = [(s, min(e, SEC_A_END), p, v) for s, e, p, v in midi_notes[pid] if s < SEC_A_END]
    sec_b[pid] = [(s, e, p, v) for s, e, p, v in midi_notes[pid] if s >= SEC_B_START]

# --- Build 4 verses by shifting tick positions ---
SEC_A_BARS = 16  # bars in section A (bars 0-15)
SEC_B_BARS = 17  # bars in section B (bars 16-32 inclusive)

def shift_notes(note_list, tick_shift):
    return [(s + tick_shift, e + tick_shift, p, v) for s, e, p, v in note_list]

all_notes = {}
for pid in midi_notes:
    v1 = shift_notes(sec_a[pid], 0)
    v2 = shift_notes(sec_a[pid], SEC_A_BARS * bar_ticks)
    v3 = shift_notes(sec_b[pid], SEC_A_BARS * bar_ticks)
    v4 = shift_notes(sec_b[pid], (SEC_A_BARS + SEC_B_BARS) * bar_ticks)
    all_notes[pid] = sorted(v1 + v2 + v3 + v4)

TOTAL_BARS = 2 * SEC_A_BARS + 2 * SEC_B_BARS  # 66
endtick = max(max(e for _, e, _, _ in ns) for ns in all_notes.values())
total = tsec(endtick) + 1.6
N = int(total * SR)
print(f'Total bars: {TOTAL_BARS}, endtick: {endtick}, duration: {total:.1f}s')

# --- Synth ---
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
        depth = 0.10 if part == 'tenor' else 0.14 if part == 'bass' else 0.12
        st = st + depth * fade * np.sin(2 * np.pi * rate * t + rng.uniform(0, 6.28))
    f = f0 * 2 ** (st / 12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    hroll, fcutoff, bfloor = TIMBRE[part]
    maxf = min(5500, fcutoff * 1.5)  # limit harmonics by part brightness
    K = int(maxf // f0)
    ks = np.arange(1, K + 1); fk = ks * f0
    amps = formant(fk, FORM[part]) * ks ** hroll * np.exp(-fk / fcutoff) + bfloor
    y = np.zeros(n)
    for k, a in zip(ks, amps): y += a * np.sin(k * ph + rng.uniform(0, 6.28))
    # envelope
    env = np.ones(n)
    atk = 0.04 if part == 'tenor' else 0.06 if part == 'bass' else 0.05
    na = int(atk * SR); env[:na] = (np.arange(na) / na) ** 1.5
    nr = int(.12 * SR); rel0 = int(dur * SR)
    env[rel0:] = 0; seg = min(nr, n - rel0); env[rel0:rel0 + seg] = np.linspace(1, 0, seg)
    env *= 1 + 0.04 * np.sin(2 * np.pi * 0.7 * t + rng.uniform(0, 6.28))
    return y * env * (0.55 + 0.45 * vel / 127)

dry = {}
for pid, name, ti in PARTS:
    buf = np.zeros(N); ns = all_notes[pid]
    for i, (s, e, p, v) in enumerate(ns):
        if i + 1 < len(ns) and e > ns[i + 1][0]: e = ns[i + 1][0]
        t0, t1 = tsec(s), tsec(e)
        y = voice(pid, 440 * 2 ** ((p - 69) / 12), t1 - t0, v)
        a = int(t0 * SR); buf[a:a + len(y)] += y[:N - a]
    dry[pid] = buf / max(np.abs(buf).max(), 1e-9)

# room reverb
L = int(1.4 * SR); ir = rng.standard_normal(L) * np.exp(-np.arange(L) / SR / 0.35)
ir = np.convolve(ir, np.ones(40) / 40, 'same'); ir = np.concatenate([np.zeros(int(.012 * SR)), ir])
ir /= np.sqrt((ir ** 2).sum())
wet = {k: fftconvolve(v, ir)[:N] for k, v in dry.items()}
wscale = max(np.abs(dry[k]).max() for k in dry) / max(np.abs(wet[k]).max() for k in wet)

def pan(x, p):
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1)

def write(path, x):
    wavfile.write(path, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))

# Predominant WAVs
for pid, name, _ in PARTS:
    mix = np.zeros((N, 2))
    for q, _, _ in PARTS:
        sig = dry[q] * 0.82 + wet[q] * wscale * 0.18
        mix += pan(sig, .35 if q == pid else -.35) * (1.0 if q == pid else 0.2)
    mix *= 10 ** (-1 / 20) / np.abs(mix).max()
    write(f'{OUT}/{SONG}_{name}_predominant.wav', mix)

# Solo stems (MP3 for the web)
stems = {q: dry[q] * 0.82 + wet[q] * wscale * 0.11 for q in dry}
g = 0.45 / max(np.abs(s).max() for s in stems.values())
for q, s in stems.items():
    write(f'{OUT}/stem_{q}.wav', (s * g)[:, None])
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{OUT}/stem_{q}.wav', '-ac', '1',
                    '-c:a', 'libmp3lame', '-b:a', '128k', f'{OUT}/audio/{q}.mp3'], check=True)
print('sum peak', np.abs(sum(stems.values()) * g).max())

# --- Bar start times ---
bars = [round(tsec(i * bar_ticks), 3) for i in range(TOTAL_BARS)]
json.dump(bars, open(f'{OUT}/bars.json', 'w'))
print(f'{len(bars)} bars, first: {bars[:3]}, last: {bars[-1]}, total: {total:.1f}s')
