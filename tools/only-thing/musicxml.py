"""Minimal MusicXML (partwise) reader -> {part_name_lower: [[start_beat, end_beat, midi], ...]} with ties merged.
Pitches as encoded (this file encodes the treble-8 parts at sounding pitch)."""
import xml.etree.ElementTree as ET
from fractions import Fraction as Fr
STEP = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def read(path):
    root = ET.parse(path).getroot()
    names = {sp.get('id'): sp.findtext('part-name').strip().lower() for sp in root.iter('score-part')}
    out = {}
    for part in root.findall('part'):
        div = None; pos = Fr(0); notes = []; tie_open = {}
        for m in part.findall('measure'):
            for el in m:
                if el.tag == 'attributes' and el.find('divisions') is not None: div = int(el.findtext('divisions'))
                elif el.tag == 'backup': pos -= Fr(int(el.findtext('duration')), div)
                elif el.tag == 'forward': pos += Fr(int(el.findtext('duration')), div)
                elif el.tag == 'note':
                    if el.find('chord') is not None: raise ValueError('chords not expected')
                    d = Fr(int(el.findtext('duration')), div)
                    if el.find('rest') is None:
                        p = el.find('pitch')
                        midi = STEP[p.findtext('step')] + int(float(p.findtext('alter') or 0)) + 12 * (int(p.findtext('octave')) + 1)
                        ties = {t.get('type') for t in el.findall('tie')}
                        if 'stop' in ties and midi in tie_open and notes[tie_open[midi]][1] == pos:
                            notes[tie_open[midi]][1] = pos + d
                        else:
                            notes.append([pos, pos + d, midi])
                        if 'start' in ties: tie_open[midi] = len(notes) - 1
                        else: tie_open.pop(midi, None)
                    pos += d
        out[names[part.get('id')]] = notes
    return out
