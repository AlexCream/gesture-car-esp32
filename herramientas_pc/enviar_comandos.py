import asyncio
from bleak import BleakClient, BleakScanner

UART_RX_UUID = "6E400002-A1B5-C4F2-D5BA-1427B53AD843"  # PC escribe → ESP32
UART_TX_UUID = "6E400003-A1B5-C4F2-D5BA-1427B53AD843"  # ESP32 notifica → PC
NAME = "ESP32-AUTOMOVIL"

def recibir(sender, data):
    mensaje = data.decode('utf-8').strip()
    print(f"ESP32: {mensaje}")

async def enviar_comandos(client):
    loop = asyncio.get_event_loop()
    while True:
        comando = await loop.run_in_executor(None, input, "Comando: ")
        if comando:
            await client.write_gatt_char(UART_RX_UUID, comando.encode('utf-8'), response=True)

async def main():
    print("Buscando", NAME, "...")
    device = await BleakScanner.find_device_by_name(NAME, timeout=30.0)

    if not device:
        print("No se encontró el dispositivo")
        return

    print("Conectando...")
    async with BleakClient(device) as client:
        print("Conectado! Escribe comandos (D, R, DL, DR, RL, RR, P):")
        await client.start_notify(UART_TX_UUID, recibir)
        await enviar_comandos(client)

asyncio.run(main())