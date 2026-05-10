import asyncio
from bleak import BleakClient, BleakScanner

UART_TX_UUID = "6E400003-B0BE-BE11-015E-CC51C0C05E47"

def recibir(sender, data):
    mensaje = data.decode('utf-8').strip()
    print(mensaje)

async def main():
    print("Buscando ESP32-MPU6050...")
    device = await BleakScanner.find_device_by_name("ESP32-MPU6050")

    if not device:
        print("No se encontró el dispositivo")
        return

    print("Conectando...")
    async with BleakClient(device) as client:
        print("Conectado!")
        await client.start_notify(UART_TX_UUID, recibir)

        while True:
            await asyncio.sleep(1)

asyncio.run(main())