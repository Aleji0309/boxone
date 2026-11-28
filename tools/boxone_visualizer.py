import re
import sys
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import find_peaks

archivo = sys.argv[1] if len(sys.argv) > 1 else "septimaCaptura.rtf"

# Seleccionar intervalo de tiempo
INICIO = 0
FIN = 10

with open(archivo, "r", encoding="utf-8") as f:
    contenido = f.read()

patron = r"(?m)(\d+,-?\d+\.\d+(?:,-?\d+\.\d+){7})"
filas = re.findall(patron, contenido)

if not filas:
    raise ValueError("No se encontraron lecturas válidas.")

datos = np.array([
    [float(valor) for valor in fila.split(",")]
    for fila in filas
])

tiempo = (datos[:, 0] - datos[0, 0]) / 1000

ax, ay, az = datos[:, 1], datos[:, 2], datos[:, 3]
gx, gy, gz = datos[:, 4], datos[:, 5], datos[:, 6]
accel_mag, gyro_mag = datos[:, 7], datos[:, 8]

# Detección exploratoria de picos
gyro_suave = np.convolve(gyro_mag, np.ones(5) / 5, mode="same")

picos, _ = find_peaks(
    gyro_suave,
    prominence=100,
    distance=25
)

# Filtrar intervalo
mascara = (tiempo >= INICIO) & (tiempo <= FIN)
picos_intervalo = picos[
    (tiempo[picos] >= INICIO) & (tiempo[picos] <= FIN)
]

fig, axes = plt.subplots(3, 1, figsize=(15, 11), sharex=True)

# Acelerómetro
axes[0].plot(tiempo[mascara], ax[mascara], label="AX")
axes[0].plot(tiempo[mascara], ay[mascara], label="AY")
axes[0].plot(tiempo[mascara], az[mascara], label="AZ")
axes[0].set_title("Acelerómetro — ejes X, Y, Z")
axes[0].set_ylabel("Aceleración (g)")
axes[0].legend()
axes[0].grid(alpha=0.3)

# Giroscopio
axes[1].plot(tiempo[mascara], gx[mascara], label="GX")
axes[1].plot(tiempo[mascara], gy[mascara], label="GY")
axes[1].plot(tiempo[mascara], gz[mascara], label="GZ")
axes[1].set_title("Giroscopio — ejes X, Y, Z")
axes[1].set_ylabel("Velocidad angular (°/s)")
axes[1].legend()
axes[1].grid(alpha=0.3)

# Magnitudes y candidatos
axes[2].plot(tiempo[mascara], gyro_suave[mascara], label="Giroscopio suavizado")
axes[2].scatter(
    tiempo[picos_intervalo],
    gyro_suave[picos_intervalo],
    color="red",
    label="Candidatos",
    zorder=3
)
axes[2].set_title("Detección de movimientos candidatos")
axes[2].set_ylabel("Velocidad angular (°/s)")
axes[2].set_xlabel("Tiempo (segundos)")
axes[2].legend()
axes[2].grid(alpha=0.3)

fig.suptitle(f"BOXONE v0.2 — Intervalo {INICIO}-{FIN} segundos")
plt.tight_layout()
plt.savefig(f"boxone_intervalo_{INICIO}_{FIN}.png", dpi=150)
plt.show()

print(f"Candidatos en el intervalo: {len(picos_intervalo)}")