from ble_manager import BluetoothManager
from movimientos import ManejadorMovimientos
from time import sleep

def main():
    bluetooth_manager = BluetoothManager("ESP32-AUTOMOVIL","A1B5-C4F2-D5BA-1427B53AD843")
    driver_manager = ManejadorMovimientos(700)
    ultimo_comando = "P"

    while True:
        datos_recibidos = bluetooth_manager.recibir_datos()
        if datos_recibidos:
            ultimo_comando = datos_recibidos
        driver_manager.ejecutar_comando(ultimo_comando)
        sleep(0.01)

main()