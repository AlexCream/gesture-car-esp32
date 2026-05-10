# Proyecto: Auto Inteligente con Control por Gestos

## Descripción General
Vehículo controlado por gestos de la mano usando un sensor MPU-6050 montado en la mano del usuario. Un modelo de inteligencia artificial debe interpretar los datos del sensor para determinar la dirección del vehículo.

---

## Hardware Utilizado

| Componente | Descripción |
|---|---|
| **ESP32** | Microcontrolador principal (con Bluetooth BLE integrado) |
| **MPU-6050** | Sensor de 6 ejes (acelerómetro + giroscopio), comunicación I2C |
| **HW-095 (L298N)** | Módulo driver de motores, soporta 5V-35V, 2 canales |
| **Batería 9V Duracell** | Alimentación temporal (para pruebas) |
| **Batería LiPo 2S 7.4V** | Alimentación recomendada para uso definitivo |

---

## Conexiones Físicas

### MPU-6050 → ESP32
```
VCC → 3.3V
GND → GND
SDA → GPIO 21
SCL → GPIO 22
INT → GPIO 19 (opcional, para interrupciones)
AD0 → GND (dirección I2C = 0x68)
XDA, XCL → Sin conectar (se usarían para un magnetómetro externo)
```

### L298N (HW-095) → ESP32
```
IN1 → GPIO 16
IN2 → GPIO 17
IN3 → GPIO 18
IN4 → GPIO 19
ENA → GPIO 25 (jumper removido, control PWM)
ENB → GPIO 26 (jumper removido, control PWM)
```

### Alimentación
```
Batería (+) → VIN del L298N (+12V) y VIN del ESP32
Batería (-) → GND del L298N → GND del ESP32 (tierra común)
```

> **Nota:** Para pruebas se usa una Duracell 9V. Para uso final se recomienda LiPo 2S (7.4V) por mayor corriente y duración.

---

## Software

### Entorno de desarrollo
- **MicroPython** flasheado en el ESP32 (usando esptool)
- **VS Code** como IDE
- **mpremote** para subir y ejecutar código en el ESP32
- Los scripts de Python están en: `D:\GitHubDesktop\Inteligencia Artificial\AutoInteligente`

### Comando para subir código al ESP32
```bash
mpremote connect COM8 cp main.py :main.py
mpremote connect COM8 run main.py
```

> **Nota:** Si mpremote no es reconocido, usar la ruta completa:
> `C:\Users\alcog\AppData\Roaming\Python\Python314\Scripts\mpremote.exe`

---

## Código del ESP32 (main.py) — Envía datos crudos por serial

```python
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
        print("{:.4f},{:.4f},{:.4f},{:.2f},{:.2f},{:.2f}".format(ax, ay, az, gx, gy, gz))
    except OSError:
        pass
    time.sleep_ms(10)
```

## Código de control de motores (probado)

```python
from machine import Pin, PWM

in1 = Pin(16, Pin.OUT)
in2 = Pin(17, Pin.OUT)
in3 = Pin(18, Pin.OUT)
in4 = Pin(19, Pin.OUT)

ena = PWM(Pin(25), freq=1000)
enb = PWM(Pin(26), freq=1000)

def adelante(velocidad=700):
    in1.on(); in2.off(); in3.on(); in4.off()
    ena.duty(velocidad); enb.duty(velocidad)

def atras(velocidad=700):
    in1.off(); in2.on(); in3.off(); in4.on()
    ena.duty(velocidad); enb.duty(velocidad)

def izquierda(velocidad=700):
    in1.off(); in2.on(); in3.on(); in4.off()
    ena.duty(velocidad); enb.duty(velocidad)

def derecha(velocidad=700):
    in1.on(); in2.off(); in3.off(); in4.on()
    ena.duty(velocidad); enb.duty(velocidad)

def parar():
    in1.off(); in2.off(); in3.off(); in4.off()
    ena.duty(0); enb.duty(0)
```

## Código BLE (para comunicación inalámbrica)

El ESP32 puede enviar datos por Bluetooth Low Energy usando el servicio UART Nordic:
- **UUID Servicio:** 6E400001-B5A3-F393-E0A9-E50E24DCCA9E
- **UUID TX:** 6E400003-B5A3-F393-E0A9-E50E24DCCA9E
- **Nombre BLE:** ESP32-MPU6050
- **Librería PC:** bleak (`pip install bleak`)

---

## Lo que falta: Modelo de IA para clasificación de gestos

### Objetivo
Crear un modelo que reciba los 6 valores del sensor (ax, ay, az, gx, gy, gz) y clasifique el gesto en uno de 7 comandos:

| Comando | Gesto |
|---|---|
| **Pare** | Mano horizontal (neutra) |
| **Adelante** | Inclinar mano hacia adelante |
| **Atrás** | Inclinar mano hacia atrás |
| **Adelante izquierda** | Inclinar adelante + izquierda |
| **Adelante derecha** | Inclinar adelante + derecha |
| **Atrás izquierda** | Inclinar atrás + izquierda |
| **Atrás derecha** | Inclinar atrás + derecha |

### Valores aproximados esperados del sensor

```
Pare:              ax ≈ 0.0   ay ≈ 0.0   az ≈ 1.0
Adelante:          ax ≈ 0.0   ay ≈ 0.5   az ≈ 0.8
Atrás:             ax ≈ 0.0   ay ≈-0.5   az ≈ 0.8
Adelante izq:      ax ≈ 0.5   ay ≈ 0.5   az ≈ 0.7
Adelante der:      ax ≈-0.5   ay ≈ 0.5   az ≈ 0.7
Atrás izq:         ax ≈ 0.5   ay ≈-0.5   az ≈ 0.7
Atrás der:         ax ≈-0.5   ay ≈-0.5   az ≈ 0.7
```

### Pasos sugeridos

1. **Recolectar datos:** Script en PC que lee el serial/BLE, el usuario hace cada gesto y se etiqueta. Guardar en CSV con columnas: ax, ay, az, gx, gy, gz, etiqueta
2. **Entrenar modelo:** Red neuronal pequeña o Random Forest que clasifique los 7 gestos
3. **Inferencia en tiempo real:** El modelo corre en la PC, lee los datos del sensor y envía el comando al ESP32 para mover los motores

### Consideraciones técnicas
- El sensor tiene ruido considerable, por eso se optó por IA en vez de umbrales fijos
- Se puede usar un filtro complementario para fusionar acelerómetro y giroscopio: `ángulo = 0.98 × (ángulo + giro × dt) + 0.02 × ángulo_acelerómetro`
- El eje Z (yaw) no tiene referencia absoluta sin magnetómetro, se acumula drift
- Para el MVP, los ejes X e Y del acelerómetro son suficientes para los 7 comandos
- La velocidad del motor se controla por PWM (0-1023)

---

## Arquitectura del sistema

```
[Mano con MPU-6050] → [ESP32 #1 (BLE)] → [PC con IA] → [ESP32 #2 (motores)]
                                              ↓
                                    Clasifica gesto →  Envía comando
```

O versión con cable:

```
[Mano con MPU-6050] → [ESP32 (serial USB)] → [PC con IA] → Comando → [ESP32 (motores)]
```

---

## Dependencias en la PC

```bash
pip install pyserial matplotlib bleak mpremote esptool
```

## Puerto serial
- **COM8** (puede cambiar si se usa otro USB)
- **Baudrate:** 115200
- **Driver USB:** CH340 o CP2102 (instalar ambos si no se identifica el chip)
