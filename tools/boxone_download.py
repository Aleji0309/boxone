import argparse
import time
from pathlib import Path

import serial


def download(port, filename, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)

    with serial.Serial(port, 115200, timeout=0.5) as device:
        time.sleep(2)
        device.reset_input_buffer()

        print(f"Descargando {filename}...")

        device.write(f"EXPORT {filename}\n".encode())
        device.flush()

        buffer = bytearray()
        deadline = time.monotonic() + 30

        while time.monotonic() < deadline:
            chunk = device.read(4096)

            if chunk:
                buffer.extend(chunk)
                deadline = time.monotonic() + 60

                if b"END CSV" in buffer:
                    break

        start_marker = b"BEGIN CSV"
        end_marker = b"END CSV"

        start = buffer.find(start_marker)
        end = buffer.find(end_marker)

        if start == -1 or end == -1 or end <= start:
            print("ERROR: No se recibió una exportación completa.")
            return

        csv_data = bytes(buffer[start + len(start_marker):end])
        csv_data = csv_data.lstrip(b"\r\n")

        if not csv_data.startswith((b"time_us,", b"time_ms,")):
            print("ERROR: Encabezado CSV inesperado.")
            return

        output.write_bytes(csv_data)

        print(f"Archivo guardado: {output}")
        print(f"Tamaño: {len(csv_data)} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", required=True)
    parser.add_argument("--file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--expected-samples", type=int)

    args = parser.parse_args()

    download(args.port, args.file, args.output)

    if args.expected_samples is not None:
        output = Path(args.output)
        if output.exists():
            with output.open() as f:
                samples = sum(1 for _ in f) - 1
            print(f"Muestras esperadas: {args.expected_samples}")
            print(f"Muestras recuperadas: {samples}")
            if samples != args.expected_samples:
                raise SystemExit("ERROR: Cantidad de muestras incorrecta")
            print("Validación correcta")
