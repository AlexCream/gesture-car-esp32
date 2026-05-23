from ble_manager import BluetoothManager
from movimientos import ManejadorMovimientos
from time import sleep

def main():
    bluetooth_manager = BluetoothManager("ESP32-AUTOMOVIL","A1B5-C4F2-D5BA-1427B53AD843")
    driver_manager = ManejadorMovimientos(700)
    
    while True:
        datos_recibidos = bluetooth_manager.recibir_datos()
        if datos_recibidos:
            #print(f"Comando recibido: {datos_recibidos}")
            driver_manager.ejecutar_comando(datos_recibidos)
        else:
            #print("Esperando comandos...")
            driver_manager.ejecutar_comando("P")
        sleep(0.01)

main()