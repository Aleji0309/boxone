"""BOXONE v0.1: detector experimental de candidatos a jab.
Instalar: python3 -m pip install numpy scipy matplotlib
Uso: python3 boxone_detector_v01.py septimaCaptura.rtf
Los picos detectados NO equivalen necesariamente a golpes reales.
"""
import argparse
import csv
from pathlib import Path
import numpy as np
from scipy.signal import find_peaks


def leer_captura(path):
    rows = []
    for line in Path(path).read_text(errors='replace').splitlines():
        fields = line.strip().rstrip('\\').split(',')
        if len(fields) != 9:
            continue
        try:
            rows.append([float(v) for v in fields])
        except ValueError:
            continue
    if not rows:
        raise ValueError('No hay lecturas CSV válidas en el archivo.')
    data = np.asarray(rows)
    if np.any(np.diff(data[:, 0]) <= 0):
        raise ValueError('Hay timestamps repetidos o reinicios; usa una captura limpia.')
    return data


def detectar(data, prominencia=200.0, separacion_s=0.25, suavizado=7):
    tiempos = data[:, 0] / 1000
    giro = data[:, 8]  # gyro_mag, grados/segundo
    dt = np.median(np.diff(tiempos))
    ventana = np.ones(suavizado) / suavizado
    giro_suave = np.convolve(giro, ventana, mode='same')
    distancia = max(1, round(separacion_s / dt))
    indices, props = find_peaks(giro_suave, prominence=prominencia, distance=distancia)
    return tiempos, giro_suave, indices, props


def main():
    parser = argparse.ArgumentParser(description='BOXONE: detector inicial de candidatos a jab')
    parser.add_argument('archivo', type=Path)
    parser.add_argument('--prominencia', type=float, default=200.0)
    parser.add_argument('--separacion', type=float, default=0.25)
    args = parser.parse_args()
    data = leer_captura(args.archivo)
    t, giro, indices, props = detectar(data, args.prominencia, args.separacion)
    output = args.archivo.with_name(args.archivo.stem + '_candidatos.csv')
    with output.open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['numero', 'tiempo_s', 'gyro_suave_dps', 'prominencia_dps'])
        for numero, (idx, prom) in enumerate(zip(indices, props['prominences']), 1):
            writer.writerow([numero, round(float(t[idx]), 3), round(float(giro[idx]), 2), round(float(prom), 2)])
    print(f'Lecturas: {len(data)} | Duración: {t[-1]-t[0]:.2f} s')
    print(f'Candidatos detectados: {len(indices)}')
    print(f'Archivo generado: {output}')
    print('AVISO: son picos candidatos, no jabs validados.')


if __name__ == '__main__':
    main()
