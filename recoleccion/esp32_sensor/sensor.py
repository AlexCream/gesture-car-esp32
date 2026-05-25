from machine import Pin, I2C

class SensorMPU6050:
    def __init__(self, scl_pin=22, sda_pin=21, freq=400000):
        self.i2c = I2C(0, scl=Pin(scl_pin), sda=Pin(sda_pin), freq=freq)
        self.MPU_ADDR = 0x68
        self.inicializar_sensor()

    def inicializar_sensor(self):
        self.i2c.writeto_mem(self.MPU_ADDR, 0x6B, b'\x00')
        self.i2c.writeto_mem(self.MPU_ADDR, 0x1C, b'\x00')
        self.i2c.writeto_mem(self.MPU_ADDR, 0x1B, b'\x00')

    def leer_palabra(self, reg):
        datos = self.i2c.readfrom_mem(self.MPU_ADDR, reg, 2)
        valor = (datos[0] << 8) | datos[1]
        if valor > 32767:
            valor -= 65536
        return valor

    def leer_datos(self):
        ax = self.leer_palabra(0x3B) / 16384.0
        ay = self.leer_palabra(0x3D) / 16384.0
        az = self.leer_palabra(0x3F) / 16384.0
        # gx = self.leer_palabra(0x43) / 131.0
        # gy = self.leer_palabra(0x45) / 131.0
        # gz = self.leer_palabra(0x47) / 131.0
        return ax, ay, az #gx, gy, gz