"""Prepare local synthetic speech and calibrated digital noise for P009."""

import argparse
from array import array
import csv
import ctypes as c
import hashlib
import json
import math
from pathlib import Path
from random import Random
import re
import wave

from dataset_common import ROOT

RATE = 16_000
FRAME = 320
LEAD = 2 * RATE
LEVELS = ('quiet', '20', '10', '5', '0')
OUT = ROOT / '.tools/p009/audio'
CORPUS = ROOT / 'datasets/evaluation/p009_utterances.tsv'


def utterances():
    with CORPUS.open(encoding='utf-8', newline='') as source:
        return list(csv.DictReader(source, delimiter='\t'))


class Synth:
    def __init__(self):
        import espeakng_loader

        self.api = c.CDLL(espeakng_loader.get_library_path())
        self.api.espeak_Initialize.argtypes = (c.c_int, c.c_int, c.c_char_p, c.c_int)
        data = Path(espeakng_loader.get_data_path())
        self.rate = self.api.espeak_Initialize(2, 0, str(data.parent).encode(), 0)
        if self.rate <= 0:
            raise RuntimeError('Could not initialize workspace eSpeak NG')
        callback_type = c.CFUNCTYPE(c.c_int, c.POINTER(c.c_short), c.c_int, c.c_void_p)
        self.callback = callback_type(self.collect)
        self.api.espeak_SetSynthCallback.argtypes = [callback_type]
        self.api.espeak_SetSynthCallback(self.callback)
        self.api.espeak_SetVoiceByName.argtypes = [c.c_char_p]
        self.api.espeak_Synth.argtypes = (c.c_char_p,c.c_size_t,c.c_uint,c.c_int,c.c_uint,c.c_uint,c.c_void_p,c.c_void_p)
        self.api.espeak_SetParameter(1, 153, 0)

    def collect(self, samples, count, events):
        if samples and count:
            self.samples.frombytes(c.string_at(samples, count * 2))
        return 0

    def make(self, text, language):
        self.samples = array('h')
        voice = b'en' if language == 'en-IN' else b'hi'
        if self.api.espeak_SetVoiceByName(voice):
            raise RuntimeError(f'Missing bundled eSpeak voice: {voice.decode()}')
        if language != 'en-IN':
            # Only pronunciation hints for the stimulus. Ground truth remains the corpus.
            for token, spoken in {'C':'सी','P':'पी','SP':'एस पी','WH':'डब्ल्यू एच'}.items():
                text = re.sub(rf'\b{token}(?=-\d|-[A-Z]-)',spoken,text)
            text = re.sub(r'(?<=[\u0900-\u097fA-Z])-([0-9]{2,3})',
                          lambda match:' ' + ' '.join('शून्य एक दो तीन चार पाँच छह सात आठ नौ'.split()[int(n)]
                                                     for n in match[1]) + ' ', text)
        source = text.encode()
        if self.api.espeak_Synth(source, len(source)+1, 0, 1, 0, 1, None, None):
            raise RuntimeError('Synthetic speech generation failed')
        self.api.espeak_Synchronize()
        if not self.samples:
            raise RuntimeError('Synthetic waveform was empty')
        peak = max(abs(x) for x in self.samples)
        result = []
        for index in range(round(len(self.samples)*RATE/self.rate)):
            position = index*self.rate/RATE
            left = int(position)
            right = min(left+1,len(self.samples)-1)
            fraction = position-left
            result.append(0.64*((1-fraction)*self.samples[left]+fraction*self.samples[right])/peak)
        return result


def rms(samples):
    return math.sqrt(sum(x*x for x in samples) / len(samples)) if samples else 0.0


def noise(length, chatter):
    rng = Random(901)
    belt = 0.0
    out = []
    for i in range(length):
        t = i / RATE
        belt = 0.88 * belt + 0.12 * rng.uniform(-1,1)
        motor = 0.16 * math.sin(math.tau*50*t) + 0.05 * math.sin(math.tau*150*t)
        machine = 0.11 * math.exp(-(t%0.47)*45) * math.sin(math.tau*1300*t)
        voices = 0.40 * chatter[i % len(chatter)] + 0.23 * chatter[(i+37_000) % len(chatter)]
        out.append(motor + machine + 0.32*belt + voices)
    return out


def quantize(samples):
    return array('h', (round(x*32767) for x in samples))


def mix(speech, bed, level):
    speech = [0.0]*LEAD + speech + [0.0]*RATE
    active = []
    threshold = max(abs(value) for value in speech) * 0.07
    for i in range(LEAD,len(speech),FRAME):
        if rms(speech[i:i+FRAME]) >= threshold:
            active.extend(range(i,min(i+FRAME,len(speech))))
    if not active:
        raise ValueError('No foreground speech identified')
    target = 0.0 if level=='quiet' else 10 ** (-float(level)/20)
    ratio = target * rms([speech[i] for i in active]) / rms([bed[i] for i in active])
    scaled = [bed[i]*ratio for i in range(len(speech))]
    combined = [a+b for a,b in zip(speech,scaled)]
    gain = min(1.0,0.92 / max(abs(x) for x in combined))
    measured_signal = rms(quantize([speech[i]*gain for i in active]))
    measured_noise = rms(quantize([scaled[i]*gain for i in active]))
    achieved = round(20*math.log10(measured_signal/measured_noise),3) if measured_noise else None
    pcm = quantize([x*gain for x in combined])
    return pcm, achieved


def write_wav(path, pcm):
    with wave.open(str(path),'wb') as output:
        output.setparams((1,2,RATE,0,'NONE','not compressed'))
        output.writeframes(pcm.tobytes())


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    synth = Synth()
    chatter = synth.make('The next batch is ready. Ask the team to check the dispatch board. We will meet after the break.', 'en-IN')
    manifest = []
    for item in utterances():
        signal = synth.make(item['utterance'],item['locale'])
        conditions = LEVELS if item['scenario']=='correction' else ('quiet',)
        bed = noise(LEAD + len(signal) + RATE,chatter)
        for level in conditions:
            pcm, achieved = mix(signal,bed,level)
            name = f"{item['id']}-{level}"
            write_wav(OUT/f'{name}.wav',pcm if item['scenario']=='correction' else pcm[LEAD-3200:])
            path = OUT/f'{name}.wav'
            info = {key:value for key,value in item.items() if key!='utterance'}
            row = {**info,'level':level,'snr_db':achieved,'peak_pcm':max(abs(x) for x in pcm),
                   'wav_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
            if item['scenario']=='correction':
                row['levels'] = [rms(pcm[i:i+FRAME])/32768 for i in range(0,len(pcm),FRAME)]
                row['onset_frame'] = next(i//FRAME for i in range(0,len(signal),FRAME) if rms(signal[i:i+FRAME]) >= 0.035) + LEAD//FRAME
            manifest.append(row)
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(f'Prepared {len(manifest)} synthetic PCM conditions under .tools/p009/audio.')


if __name__=='__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    prepare()
