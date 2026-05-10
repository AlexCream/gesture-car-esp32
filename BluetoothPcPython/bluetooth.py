from machine import Pin, I2C
import time
import bluetooth
import struct

# --- BLE Setup ---
ble = bluetooth.BLE()
ble.active(True)

# Definir servicio y característica
UART_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
UART_RX = (bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"), bluetooth.FLAG_WRITE,)
UART_TX = (bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"), bluetooth.FLAG_NOTIFY,)
UART_SERVICE = (UART_UUID, (UART_RX, UART_TX),)



conectado = False

def ble_callback(event, data):
    global conectado
    if event == 1:  # CONNECT
        conectado = True
        print("Dispositivo conectado")
    elif event == 2:  # DISCONNECT
        conectado = False
        print("Dispositivo desconectado")
        ble.gap_advertise(100, b'\x02\x01\x06\x03\x03\x9e\xca')

ble.irq(ble_callback)

# Empezar a anunciarse
nombre = b'ESP32-MPU6050'
ble.gap_advertise(100, b'\x02\x01\x06' + bytes([len(nombre) + 1, 0x09]) + nombre)

# --- MPU-6050 Setup ---
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
MPU_ADDR = 0x68

i2c.writeto_mem(MPU_ADDR, 0x6B, b'\x00')
i2c.writeto_mem(MPU_ADDR, 0x1C, b'\x00')
i2c.writeto_mem(MPU_ADDR, 0x1B, b'\x00')

def leer_palabra(reg):
    datos = i2c.readfrom_mem(MPU_ADDR, reg, 2)
    valor = (datos[0] << 8) | datos[1]
    if valor > 32767:
        valor -= 65536
    return valor

# --- Loop principal ---
while True:
    try:
        if conectado:
            ax = leer_palabra(0x3B) / 16384.0
            ay = leer_palabra(0x3D) / 16384.0
            az = leer_palabra(0x3F) / 16384.0
            gx = leer_palabra(0x43) / 131.0
            gy = leer_palabra(0x45) / 131.0
            gz = leer_palabra(0x47) / 131.0

            mensaje = "{:.2f},{:.2f},{:.2f},{:.1f},{:.1f},{:.1f}\n".format(ax, ay, az, gx, gy, gz)
            ble.gatts_notify(0, tx_handle, mensaje.encode())
    except OSError:
        pass
    time.sleep_ms(20)