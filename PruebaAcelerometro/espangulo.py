from machine import Pin, I2C
import time
import math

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

while True:
    try:
        ax = leer_palabra(0x3B) / 16384.0
        ay = leer_palabra(0x3D) / 16384.0
        az = leer_palabra(0x3F) / 16384.0

        # Calcular ángulos en grados
        angulo_x = math.atan2(ay, az) * 180 / math.pi
        angulo_y = math.atan2(-ax, az) * 180 / math.pi

        print("{:.1f},{:.1f}".format(angulo_x, angulo_y))
    except OSError:
        pass
    time.sleep_ms(20)