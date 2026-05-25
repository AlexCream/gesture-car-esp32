"""
ESP32 mano — modelo embebido.
- Siempre: notifica el comando por TX para que la PC pueda monitorear
- Opcional: si encuentra el carro por BLE, le envia el comando

Subir al ESP32:
  mpremote connect COM8 fs cp pesos_modelo.py :pesos_modelo.py
  mpremote connect COM8 fs cp inferencia.py   :inferencia.py
  mpremote connect COM8 fs cp sensor.py       :sensor.py
  mpremote connect COM8 fs cp ble_manager.py  :ble_manager.py
  mpremote connect COM8 fs cp ble_cliente.py  :ble_cliente.py
  mpremote connect COM8 fs cp main_modelo.py  :main.py
"""

from sensor import SensorMPU6050
from ble_manager import BluetoothManager
from inferencia import ModeloGestos
from time import sleep_ms

try:
    from ble_cliente import BLECliente
    _CON_CARRO = True
except ImportError:
    _CON_CARRO = False

CONFIANZA_MINIMA    = 0.75
INTERVALO_MS        = 100
REINTENTOS_CARRO_MS = 5000

sensor = SensorMPU6050()
modelo = ModeloGestos()
pc     = BluetoothManager("ESP32-MPU6050", "B0BE-BE11-015E-CC51C0C05E47")
carro  = BLECliente(pc) if _CON_CARRO else None

ultimo_cmd   = None
ms_sin_carro = 0

print("Sistema listo. Conecta la PC para monitorear.")
if carro:
    carro.buscar()

while True:
    try:
        ax, ay, az, gx, gy, gz = sensor.leer_datos()
    except OSError:
        print("Sensor perdido, reiniciando...")
        sleep_ms(500)
        try:
            sensor = SensorMPU6050()
            print("Sensor recuperado")
        except OSError:
            pass
        sleep_ms(INTERVALO_MS)
        continue

    cmd, confianza = modelo.predecir([ax, ay, az, gx, gy, gz])

    if confianza < CONFIANZA_MINIMA:
        cmd = "?"

    pc.enviar_datos(f"{cmd},{confianza:.2f}")

    if carro:
        if carro.conectado:
            if cmd != "?" and cmd != ultimo_cmd:
                carro.enviar(cmd)
        else:
            ms_sin_carro += INTERVALO_MS
            if ms_sin_carro >= REINTENTOS_CARRO_MS:
                ms_sin_carro = 0
                carro.buscar()

    if cmd != ultimo_cmd:
        print(f"{cmd} ({confianza:.2f})")
        ultimo_cmd = cmd

    sleep_ms(INTERVALO_MS)
