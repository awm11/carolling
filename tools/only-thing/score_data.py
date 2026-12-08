"""The Only Thing I Want for Christmas (arr. Simon Arnott), hand-transcribed from the PDF.
Sounding pitches (Tenor/Lead written in treble-8, i.e. an octave lower than written).
Each bar: tokens 'PITCH:DUR' or 'r:DUR', DUR in quarter beats ('2/3' = quarter triplet);
a trailing '~' ties into the next note (same pitch). 'xN' after a token repeats it.
"""
PARTS = {
'tenor': """
Ab4:.5 Ab4:1 Ab4:.5 Ab4:2
Ab4:.5 F4:.5 Eb4:.5 Db4:.5~ Db4:1.5 r:.5
Eb4:2 D4:2
Db4:2 r:2
C4:.5x4 E4:1 E4:1
Db4:.5 Db4:1.5 Eb4:1 r:.5 Eb4:.5
Db4:.5x4 D4:1 D4:.5 Db4:.5~
Db4:2 r:1 G4:1
Ab4:.5x4 Gb4:1 Gb4:1
F4:1 F4:1 Fb4:1 r:.5 Fb4:.5
Eb4:.5x4 D4:.5 D4:.5 D4:.5 Db4:.5~
Db4:3 r:1
C4:1 C4:1 E4:1 E4:.5 Db4:.5~
Db4:2 Eb4:1 r:1
Db4:1 Db4:1 D4:2
Db4:2/3x3 Db4:1 r:1
Ab4:.5x4 Ab4:1 Gb4:1
F4:1 Ab4:3~
Ab4:2 r:2
Ab4:1 Ab4:1 F4:.5 F4:.5 G4:1
Ab4:4~
Ab4:4
""",
'lead': """
Eb4:.5 Eb4:1 Eb4:.5 Eb4:2
Db4:.5 Db4:1 Bb3:.5~ Bb3:1.5 r:.5
C4:2 Bb3:2
Bb3:2 r:1 Eb3:1
Ab3:.5x4 G3:1 G3:1
F3:.5 F3:1.5~ F3:1 r:.5 F3:.5
Bb3:.5x4 Ab3:1 Bb3:.5 G3:.5~
G3:2 r:1 Eb3:1
Eb4:.5 F4:.5 Eb4:.5 F4:.5 Eb4:1 Ab3:1
Db4:1 Db4:2 r:.5 Eb4:.5
C4:.5 C4:.5 Bb3:.5 Ab3:.5 C4:.5 Ab3:.5 C4:.5 Bb3:.5~
Bb3:3 r:.5 Eb3:.5
Ab3:.5x4 G3:1 G3:.5 F3:.5~
F3:.5 F3:1.5~ F3:1 r:.5 F3:.5
Bb3:.5x4 Ab3:1 Bb3:1
G3:3 r:.5 Eb3:.5
Eb4:.5 F4:.5 Eb4:.5 F4:.5 Eb4:1 Ab3:1
Db4:1 Db4:3~
Db4:2 r:1 Eb4:1
C4:.5 C4:.5 Bb3:.5 Ab3:.5 C4:.5 Ab3:.5 C4:1
r:2 Db4:.5 Db4:.5 Bb3:1
C4:4
""",
'baritone': """
C4:.5 C4:1 C4:.5 C4:2
Ab3:.5 Ab3:1 Ab3:.5~ Ab3:1.5 r:.5
Ab3:4
G3:2 r:2
G3:.5x4 Bb3:1 Bb3:1
Ab3:.5 Ab3:1.5 A3:1 r:.5 A3:.5
F3:.5x4 F3:1 Ab3:.5 Bb3:.5~
Bb3:2 r:1 C4:1
C4:.5x4 C4:1 C4:1
Ab3:1 Ab3:1 Bb3:1 r:.5 Bb3:.5
F3:.5 F3:.5 C4:.5 C4:.5 F3:.5 Bb3:.5 F3:.5 G3:.5~
G3:3 r:1
Eb3:1 Eb3:1 Bb3:1 Bb3:.5 Ab3:.5~
Ab3:2 A3:1 r:1
F3:1 F3:1 Bb3:1 Ab3:1
Bb3:2/3x3 G3:1 r:1
C4:.5x4 C4:1 C4:1
Ab3:1 F4:3
Fb4:2 r:2
Ab3:1 C4:1 Ab3:.5 Bb3:.5 Bb3:1
r:2 F3:.5 F3:.5 Fb3:1
Eb3:4
""",
'bass': """
Ab3:.5 Ab3:1 G3:.5 Gb3:2
F3:.5 F3:1 Fb3:.5~ Fb3:1.5 r:.5
Eb3:2 F3:2
Eb3:2 r:2
Ab2:.5x4 C3:1 C3:1
Db3:.5 Db3:1.5 C3:1 r:.5 C3:.5
Bb2:.5x4 Bb2:1 F3:.5 Eb3:.5~
Eb3:2 r:1 Bb2:1
Ab2:.5x4 Ab2:1 Eb3:1
Db3:1 Db3:1 Ab3:1 r:.5 Gb3:.5
Eb3:.5x4 F3:.5x3 Eb3:.5~
Eb3:3 r:1
Ab2:1 Ab2:1 C3:1 C3:.5 Db3:.5~
Db3:2 C3:1 r:1
Bb2:1 Bb2:1 F3:2
Fb3:2/3x3 Eb3:1 r:1
Ab2:.5 C3:.5 Eb3:.5 Ab3:.5 Gb3:1 Eb3:1
Db3:.5 F3:.5 Ab3:.5 Bb3:.5 Cb4:2
Bb3:2 r:2
Eb3:1 Eb3:1 D3:.5 D3:.5 Eb3:1
r:2 Db3:.5 Db3:.5 Db3:1
Ab2:4
""",
}
NBARS, BEATS = 22, 4
STEP = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def midi(name):
    n = STEP[name[0]]; i = 1
    while name[i] in 'b#':
        n += -1 if name[i] == 'b' else 1; i += 1
    return n + 12 * (int(name[i:]) + 1)

def parse_part(txt):
    """-> list of (start_beat, end_beat, midi) in absolute beats, ties merged."""
    from fractions import Fraction as Fr
    bars = [l.split() for l in txt.strip().splitlines()]
    assert len(bars) == NBARS, len(bars)
    out = []; tie = False
    for bi, toks in enumerate(bars):
        pos = Fr(0)
        for tok in toks:
            rep = 1
            if 'x' in tok.split(':')[1]:
                tok, r = tok.rsplit('x', 1); rep = int(r)
            for _ in range(rep):
                p, d = tok.split(':'); t = d.endswith('~'); d = Fr(d.rstrip('~')) if '/' in d else Fr(d.rstrip('~'))
                s = bi * BEATS + pos
                if p != 'r':
                    m = midi(p)
                    if tie and out and out[-1][2] == m and out[-1][1] == s: out[-1][1] = s + d
                    else: out.append([s, s + d, m])
                tie = t; pos += d
        assert pos == BEATS, (bi + 1, pos, toks)
    return out
