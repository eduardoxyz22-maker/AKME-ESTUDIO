#!/usr/bin/env python3
"""Ficha de oído de AKME: «escucha» un video o audio y dice qué suena y dónde.

Uso:  python3 ficha_oido.py VIDEO_O_AUDIO [--sin-eventos] [--json salida.json]

Dos análisis:
 1. Música (local, librosa + ffmpeg): velocidad (bpm), tonalidad y modo (mayor = alegre, menor = triste),
    energía (qué tan movida es), volumen integrado (LUFS) y pico, huecos de silencio, dónde se corta
    y una curva de volumen cada 0,5 s.
 2. Eventos (ElevenLabs Scribe con tag_audio_events): qué sonidos reconoce (música, ladrido, risa,
    campanita, aplauso...) y en qué segundo, más cualquier voz que se escuche.
    La clave la pone el proxy del entorno: acá va una clave de mentira.

Al final da AVISOS: lo que suele estar mal en una pieza de humor o de venta (música lenta o triste,
silencio largo, final que se apaga, volumen bajo, voz que no debería estar).
"""
import json, os, re, subprocess, sys, tempfile

import numpy as np
import librosa

NOTAS = ['Do', 'Do#', 'Re', 'Re#', 'Mi', 'Fa', 'Fa#', 'Sol', 'Sol#', 'La', 'La#', 'Si']
# perfiles de Krumhansl-Kessler
MAY = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MEN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def a_wav(src):
    out = tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '1', '-ar', '22050', out], check=True)
    return out


def loudness(src):
    r = subprocess.run(['ffmpeg', '-v', 'info', '-nostats', '-i', src, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    lufs = re.findall(r'I:\s+(-?[\d.]+) LUFS', r)
    pk = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)
    return (float(lufs[-1]) if lufs else None), (float(pk[-1]) if pk else None)


def musica(wav):
    y, sr = librosa.load(wav, sr=22050, mono=True)
    dur = len(y) / sr
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    tempo = float(np.atleast_1d(tempo)[0])
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr).mean(axis=1)
    best = None
    for i in range(12):
        for perfil, modo in ((MAY, 'mayor'), (MEN, 'menor')):
            c = np.corrcoef(np.roll(perfil, i), chroma)[0, 1]
            if best is None or c > best[0]:
                best = (c, NOTAS[i], modo)
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0]
    t = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=512)
    db = 20 * np.log10(np.maximum(rms, 1e-6))
    # silencios: tramos de ≥0,3 s por debajo de -45 dBFS
    sil, ini = [], None
    for ti, d in zip(t, db):
        if d < -45 and ini is None:
            ini = ti
        elif d >= -45 and ini is not None:
            if ti - ini >= 0.3:
                sil.append((round(ini, 2), round(ti, 2)))
            ini = None
    if ini is not None and dur - ini >= 0.3:
        sil.append((round(ini, 2), round(dur, 2)))
    onsets = librosa.onset.onset_detect(y=y, sr=sr, units='time')
    h, pc = librosa.effects.hpss(y)
    percusion = float(np.sum(pc ** 2) / max(np.sum(y ** 2), 1e-9))
    empuje = float(librosa.onset.onset_strength(y=y, sr=sr).mean())
    brillo = float(librosa.feature.spectral_centroid(y=y, sr=sr).mean())
    curva = []
    for a in np.arange(0, dur, 0.5):
        m = (t >= a) & (t < a + 0.5)
        curva.append((round(float(a), 1), round(float(db[m].max()) if m.any() else -90, 1)))
    ultimo = float(t[np.where(db > -40)[0][-1]]) if (db > -40).any() else 0.0
    return {
        'duracion_s': round(dur, 2), 'bpm': round(tempo), 'tonalidad': f'{best[1]} {best[2]}',
        'golpes_por_segundo': round(len(onsets) / max(dur, 0.1), 1), 'silencios': sil,
        'percusion': round(percusion, 3), 'empuje': round(empuje, 2), 'brillo_hz': round(brillo),
        'ultimo_sonido_s': round(ultimo, 2), 'curva_db_cada_0_5s': curva,
    }


def eventos(src):
    r = subprocess.run(['curl', '-s', '-X', 'POST', 'https://api.elevenlabs.io/v1/speech-to-text',
                        '-H', 'xi-api-key: la-pone-el-proxy', '-F', 'model_id=scribe_v1', '-F', 'language_code=spa',
                        '-F', 'tag_audio_events=true', '-F', 'timestamps_granularity=word', '-F', f'file=@{src}'],
                       capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        return {'error': r.stdout[:300]}
    if 'words' not in d:
        return {'error': json.dumps(d)[:300]}
    ev, voz = [], []
    for w in d['words']:
        if w.get('type') == 'audio_event':
            ev.append((round(w['start'], 2), w['text'].strip('()[] ')))
        elif w.get('type') == 'word':
            voz.append((round(w['start'], 2), w['text']))
    return {'eventos': ev, 'voz': ' '.join(x[1] for x in voz).strip(), 'voz_desde_s': voz[0][0] if voz else None}


def avisos(m, e, lufs):
    a = []
    if m['bpm'] < 95:
        a.append(f"Música lenta ({m['bpm']} bpm): para humor o venta suele ir 105-130.")
    if m['tonalidad'].endswith('menor'):
        a.append(f"Tonalidad {m['tonalidad']}: suena triste o tensa; para humor, mejor mayor.")
    blanda = (m['percusion'] < 0.03) + (m['empuje'] < 0.8) + (m['brillo_hz'] < 700)
    if blanda >= 2:
        a.append(f"Música blanda o de relajación (percusión {m['percusion']}, empuje {m['empuje']}, brillo {m['brillo_hz']} Hz): "
                 'para humor o venta le falta ritmo marcado y brillo (referencia que sí funcionó: percusión ≥0,08, empuje ≥1,2, brillo ≥850 Hz).')
    for s0, s1 in m['silencios']:
        if s1 - s0 >= 0.8:
            a.append(f'Silencio de {s1 - s0:.1f} s entre {s0} y {s1} s.')
    if m['duracion_s'] - m['ultimo_sonido_s'] > 0.6:
        a.append(f"El final se apaga: último sonido en {m['ultimo_sonido_s']} s de {m['duracion_s']} s.")
    if lufs is not None and lufs < -16:
        a.append(f'Volumen bajo ({lufs} LUFS): en el celular conviene -14.')
    if isinstance(e, dict) and e.get('voz'):
        a.append(f"Se escucha voz desde {e['voz_desde_s']} s: «{e['voz'][:80]}». ¿Debe estar?")
    return a


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    src = sys.argv[1]
    wav = a_wav(src)
    m = musica(wav)
    lufs, pico = loudness(src)
    e = {} if '--sin-eventos' in sys.argv else eventos(src)
    av = avisos(m, e, lufs)
    out = {'archivo': os.path.basename(src), 'musica': m, 'lufs': lufs, 'pico_dbfs': pico, 'eventos': e, 'avisos': av}
    print(f"FICHA DE OÍDO · {out['archivo']}")
    print(f"  {m['duracion_s']} s · {m['bpm']} bpm · {m['tonalidad']} · {m['golpes_por_segundo']} golpes/s · {lufs} LUFS · pico {pico} dBFS")
    print(f"  carácter: percusión {m['percusion']} · empuje {m['empuje']} · brillo {m['brillo_hz']} Hz")
    print(f"  silencios: {m['silencios'] or 'ninguno'} · último sonido: {m['ultimo_sonido_s']} s")
    if isinstance(e, dict) and 'eventos' in e:
        print('  sonidos: ' + (', '.join(f'{s}s {n}' for s, n in e['eventos']) or 'ninguno reconocido'))
        print('  voz: ' + (e['voz'] or 'no'))
    elif e:
        print(f"  sonidos: (no se pudo: {e.get('error')})")
    print('  curva (dBFS cada 0,5 s): ' + ' '.join(f'{v:.0f}' for _, v in m['curva_db_cada_0_5s']))
    print('  AVISOS: ' + ('; '.join(av) if av else 'ninguno'))
    if '--json' in sys.argv:
        json.dump(out, open(sys.argv[sys.argv.index('--json') + 1], 'w'), ensure_ascii=False, indent=1)
    os.remove(wav)


if __name__ == '__main__':
    main()
