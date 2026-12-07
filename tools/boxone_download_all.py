import argparse
import csv
import subprocess
import sys
import time
from pathlib import Path

import serial

HEADER_SIZE = 12
SAMPLE_SIZE = 16

EXPECTED_COLUMNS = [
    "time_us", "ax", "ay", "az", "gx", "gy", "gz"
]


def get_inventory(port):
    with serial.Serial(port, 115200, timeout=1) as device:
        time.sleep(2)
        device.reset_input_buffer()
        device.write(b"LIST\n")
        device.flush()

        response = ""
        deadline = time.monotonic() + 15

        while time.monotonic() < deadline:
            response += device.read(4096).decode(errors="replace")

            if "END LIST" in response:
                break

    if "FILES:" not in response or "END LIST" not in response:
        raise RuntimeError("Inventario incompleto")

    files = {}

    for line in response.splitlines():
        line = line.strip()

        if line.endswith(".bin") or "," not in line:
            continue

        filename, size = line.split(",", 1)

        if filename.startswith(("daily_v5_", "sport_v5_")):
            files[filename] = int(size)

    return files


def validate_csv(path, expected_samples):
    if not path.is_file():
        return False

    with path.open(newline="") as file:
        reader = csv.reader(file)

        if next(reader, None) != EXPECTED_COLUMNS:
            return False

        samples = 0

        for row in reader:
            if len(row) != len(EXPECTED_COLUMNS):
                return False

            samples += 1

    return samples == expected_samples


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    root = Path(args.output)
    downloader = Path(__file__).with_name("boxone_download.py")

    files = get_inventory(args.port)

    print(f"Grabaciones encontradas: {len(files)}")

    results = []

    for filename, size in sorted(files.items()):
        print(f"\n{'=' * 55}")
        print(f"Archivo: {filename}")

        if size < HEADER_SIZE or (size - HEADER_SIZE) % SAMPLE_SIZE:
            results.append((filename, "TAMAÑO INVÁLIDO"))
            continue

        expected = (size - HEADER_SIZE) // SAMPLE_SIZE

        folder = "daily" if filename.startswith("daily_") else "sport"

        output = root / folder / filename.replace(".bin", ".csv")
        output.parent.mkdir(parents=True, exist_ok=True)

        print(f"Muestras esperadas: {expected}")

        if output.exists():
            if validate_csv(output, expected):
                results.append((filename, "EXISTENTE Y VALIDADO"))
            else:
                results.append((filename, "EXISTENTE INVÁLIDO"))

            continue

        temporary = output.with_suffix(".partial")

        if temporary.exists():
            results.append((filename, "DESCARGA PARCIAL EXISTENTE"))
            continue

        command = [
            sys.executable,
            str(downloader),
            "--port", args.port,
            "--file", filename,
            "--output", str(temporary),
            "--expected-samples", str(expected),
        ]

        result = subprocess.run(command)

        if result.returncode == 0 and validate_csv(temporary, expected):
            temporary.rename(output)
            results.append((filename, "DESCARGADO Y VALIDADO"))
        else:
            results.append((filename, "ERROR"))

    print("\n" + "=" * 55)
    print("BOXONE - RESUMEN DE DESCARGAS")
    print("=" * 55)

    for filename, status in results:
        print(f"{filename}: {status}")

    successful = sum(
        status in ("DESCARGADO Y VALIDADO", "EXISTENTE Y VALIDADO")
        for _, status in results
    )

    print(f"\nArchivos validados: {successful}/{len(files)}")
    print("No se eliminaron archivos del dispositivo.")

    if successful != len(files) or not files:
        raise SystemExit(1)


if __name__ == "__main__":
    main()