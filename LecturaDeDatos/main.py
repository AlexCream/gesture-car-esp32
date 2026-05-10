from sensor import SensorMPU6050
from ble_manager import BluetoothManager
from time import sleep

sensor = SensorMPU6050()
bluetooth = BluetoothManager("ESP32-MPU6050", "B0BE-BE11-015E-CC51C0C05E47")
def main():
    while True:
        if bluetooth.conectado:
            ax, ay, az, gx, gy, gz = sensor.leer_datos()
            mensaje = f"AX:{ax:.2f}, AY:{ay:.2f}, AZ:{az:.2f}, GX:{gx:.2f}, GY:{gy:.2f}, GZ:{gz:.2f}"
            bluetooth.enviar_datos(mensaje)
        sleep(0.1)
        
if __name__ == "__main__":
    main()