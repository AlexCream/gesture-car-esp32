import asyncio
import re
from bleak import BleakClient, BleakScanner

UART_TX_UUID = "6E400003-B0BE-BE11-015E-CC51C0C05E47"

contador = 0

def limpiar_pantalla():
    print("\033[2J\033[H", end="")

def mostrar_datos(ax, ay, az, gx, gy, gz):
    global contador
    contador += 1
    print("\033[H", end="")  # Mueve el cursor al inicio sin borrar
    print("=" * 40)
    print("   SENSOR MPU6050 - Lectura en tiempo real")
    print("=" * 40)
    print(f"  Paquetes recibidos: {contador}")
    print("-" * 40)
    print("  ACELEROMETRO  (g)")
    print(f"    AX = {ax:+.4f}")
    print(f"    AY = {ay:+.4f}")
    print(f"    AZ = {az:+.4f}")
    print("-" * 40)
    print("  GIROSCOPIO  (deg/s)")
    print(f"    GX = {gx:+.4f}")
    print(f"    GY = {gy:+.4f}")
    print(f"    GZ = {gz:+.4f}")
    print("=" * 40)

def recibir(sender, data):
    mensaje = data.decode('utf-8').strip()

    # Parsear los valores del formato: "AX:0.50, AY:-0.25, AZ:0.98, GX:1.35, GY:-0.45, GZ:0.12"
    patron = r"AX:([-\d.]+),\s*AY:([-\d.]+),\s*AZ:([-\d.]+),\s*GX:([-\d.]+),\s*GY:([-\d.]+),\s*GZ:([-\d.]+)"
    match = re.search(patron, mensaje)

    if match:
        ax, ay, az, gx, gy, gz = (float(v) for v in match.groups())
        mostrar_datos(ax, ay, az, gx, gy, gz)
    else:
        print(f"Mensaje recibido: {mensaje}")

async def main():
    limpiar_pantalla()
    print("Buscando ESP32-MPU6050...")
    device = await BleakScanner.find_device_by_name("ESP32-MPU6050")

    if not device:
        print("No se encontro el dispositivo")
        return

    print("Conectando...")
    async with BleakClient(device) as client:
        limpiar_pantalla()
        print("Conectado! Esperando datos del sensor...\n")
        await client.start_notify(UART_TX_UUID, recibir)

        while True:
            await asyncio.sleep(0.1)

asyncio.run(main())
