import subprocess
import sys
from pathlib import Path

PORT = "/dev/cu.usbmodem11301"

FILES = {
    "daily_1.bin": 2212,
    "daily_2.bin": 1008,
    "daily_3.bin": 952,
    "daily_4.bin": 504,
    "daily_v3_1.bin": 960,
    "daily_v3_2.bin": 208,
    "daily_v3_3.bin": 442384,
    "daily_v3_4.bin": 776928,
    "daily_v3_5.bin": 1329360,
    "daily_v3_6.bin": 1095392,
    "daily_v3_7.bin": 1402400,
    "sport_v3_1.bin": 3808,
    "sport_v3_2.bin": 27312,
    "sport_v3_3.bin": 15168,
    "sport_v3_4.bin": 1376,
}

downloader = Path("tools/boxone_download.py")
results = []

for filename, size in FILES.items():
    folder = "boxing" if filename.startswith("sport_") else "daily"
    output = Path("datasets") / folder / filename.replace(".bin", ".csv")

    print(f"\n{'=' * 55}")
    print(f"Archivo: {filename}")
    print(f"Destino: {output}")

    if output.exists():
        print("YA EXISTE: se omite para evitar sobrescribirlo.")
        results.append((filename, "EXISTENTE - SIN VALIDAR"))
        continue

    command = [
        sys.executable,
        str(downloader),
        "--port", PORT,
        "--file", filename,
        "--output", str(output),
    ]

    if "_v3_" in filename:
        if size % 16 != 0:
            print("ERROR: tamaño V3 no divisible entre 16.")
            results.append((filename, "ERROR"))
            continue

        command += ["--expected-samples", str(size // 16)]

    result = subprocess.run(command)

    if result.returncode == 0 and output.exists():
        results.append((filename, "DESCARGADO"))
    else:
        results.append((filename, "ERROR"))
        print("La descarga falló. Se continuará con el siguiente archivo.")

print(f"\n{'=' * 55}")
print("RESUMEN DE DESCARGAS")
print(f"{'=' * 55}")

for filename, status in results:
    print(f"{filename}: {status}")

print("\nIMPORTANTE: No borrar archivos del dispositivo todavía.")
