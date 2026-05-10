from machine import Pin, I2C
import time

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
        gx = leer_palabra(0x43) / 131.0
        gy = leer_palabra(0x45) / 131.0
        gz = leer_palabra(0x47) / 131.0
        print("{:.2f},{:.2f},{:.2f},{:.1f},{:.1f},{:.1f}".format(ax, ay, az, gx, gy, gz))
    except OSError:
        pass
    time.sleep_ms(20)