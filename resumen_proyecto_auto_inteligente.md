# CarroListo — Resumen del Proyecto

## Idea general

Un carro RC controlado por gestos de la mano. No hay app ni botones: se mueve según cómo inclines la mano. Un ESP32 con sensor MPU-6050 lee el movimiento, una red neuronal corriendo **en el mismo ESP32** decide qué gesto es, y lo manda por BLE al ESP32 del carro que mueve los motores.

---

## Hardware utilizado

| Componente | Descripción |
|---|---|
| **ESP32** (x2) | Microcontrolador principal (con Bluetooth BLE integrado) |
| **MPU-6050** | Sensor de 6 ejes (acelerómetro + giroscopio), comunicación I2C |
| **HW-095 (L298N)** | Módulo driver de motores, soporta 5V-35V, 2 canales |
| **Batería 9V Duracell** | Alimentación temporal (para pruebas) |
| **Batería LiPo 2S 7.4V** | Alimentación recomendada para uso definitivo |

---

## Conexiones físicas

### MPU-6050 → ESP32 mano
```
VCC → 3.3V
GND → GND
SDA → GPIO 21
SCL → GPIO 22
AD0 → GND  (dirección I2C = 0x68)
INT → GPIO 19 (opcional)
```

### L298N (HW-095) → ESP32 carro
```
IN1 → GPIO 16
IN2 → GPIO 17
IN3 → GPIO 18
IN4 → GPIO 19
ENA → GPIO 25  (jumper removido, control PWM)
ENB → GPIO 26  (jumper removido, control PWM)
```

### Alimentación
```
Batería (+) → VIN del L298N y VIN del ESP32
Batería (-) → GND del L298N → GND del ESP32  (tierra común)
```

> Para pruebas se usa una Duracell 9V. Para uso final se recomienda LiPo 2S (7.4V) por mayor corriente y duración.

---

## Arquitectura del sistema

```
[Mano]                              [Carro]
ESP32 + MPU-6050                    ESP32 + L298N + motores
─────────────────                   ──────────────────────────────
1. Lee acelerómetro/giroscopio      4. Recibe comando por BLE
2. Corre red neuronal               5. Mueve motores según comando
3. Envía comando BLE ──────────────►

              (opcional: PC monitorea en tiempo real)
              ESP32-mano ──notify──► PC
```

---

## ESP32 de la mano (maestro) — COM9

### Archivos que necesita
| Archivo | Rol |
|---|---|
| `sensor.py` | Lee el MPU-6050 vía I2C |
| `inferencia.py` | Red neuronal MLP en Python puro |
| `pesos_modelo.bin` | Pesos entrenados (~11 KB) |
| `ble_manager.py` | BLE periférico (notifica a la PC para monitoreo) |
| `ble_cliente.py` | BLE central (se conecta al carro y le manda comandos) |
| `main.py` | Loop principal que une todo |

### Cómo funciona paso a paso

**1. sensor.py — SensorMPU6050**
- Conecta al MPU-6050 por I2C (SCL=22, SDA=21, freq=400 kHz)
- `leer_datos()` devuelve 6 valores normalizados: aceleración X/Y/Z (en g) y velocidad angular X/Y/Z (en °/s)
- Ejemplo: mano quieta horizontal → `ax≈0, ay≈0, az≈1.0, gx≈0, gy≈0, gz≈0`

**2. inferencia.py — ModeloGestos**
- Carga `pesos_modelo.bin` una sola vez en RAM (~11 KB de floats en binario)
- Al llamar `predecir([ax, ay, az, gx, gy, gz])`:
  1. Normaliza los 6 valores con media y desviación estándar guardadas en el `.bin`
  2. Hace un forward pass por 3 capas densas: **6 → 64 → 32 → 7**
  3. Aplica ReLU en capas ocultas, softmax en la salida
  4. Devuelve `(comando, confianza)` — ej: `("D", 0.94)`
- No usa TensorFlow ni ulab, todo con `struct` y `math` de MicroPython

**3. Comandos reconocidos**
| Gesto | Comando BLE | Descripción |
|---|---|---|
| parar | `P` | Mano horizontal (neutra) |
| adelante | `D` | Inclinar hacia adelante |
| atrás | `R` | Inclinar hacia atrás |
| adelante izquierda | `DL` | Inclinar adelante + izquierda |
| adelante derecha | `DR` | Inclinar adelante + derecha |
| atrás izquierda | `RL` | Inclinar atrás + izquierda |
| atrás derecha | `RR` | Inclinar atrás + derecha |

**4. ble_manager.py — BluetoothManager (periférico)**
- El ESP32 mano actúa como periférico BLE con nombre `ESP32-MPU6050`
- La PC puede conectarse para ver en tiempo real el comando y confianza (`"D,0.94"`)
- Internamente reenvía eventos BLE centrales (scan, connect al carro) al `BLECliente` vía `set_central_irq`

**5. ble_cliente.py — BLECliente (central)**
- Busca en el aire al carro por su nombre BLE `ESP32-AUTOMOVIL`
- Descubre el servicio GATT y la característica de escritura (RX handle)
- `enviar(comando)` manda el string al carro
- Si se desconecta, el loop principal reintenta buscar cada 5 segundos

**6. main.py — Loop principal**
```
cada 100 ms:
  1. leer sensor → [ax, ay, az, gx, gy, gz]
  2. predecir → (cmd, confianza)
  3. si confianza < 0.75 → cmd = "?"  (ignorar)
  4. notificar a PC vía BLE notify
  5. si carro conectado y cmd cambió → enviar cmd al carro
  6. si carro no conectado y pasaron 5 s → reintentar buscar
```

---

## ESP32 del carro (esclavo)

### Archivos que necesita
| Archivo | Rol |
|---|---|
| `ble_manager.py` | BLE periférico, espera conexión del ESP32 mano |
| `movimientos.py` | Controla 4 pines de dirección + PWM de velocidad |
| `main.py` | Loop que recibe comandos y ejecuta movimiento |

### Cómo funciona

**ble_manager.py** — mismo `BluetoothManager` pero con nombre `ESP32-AUTOMOVIL` y UUID `A1B5-C4F2-D5BA-1427B53AD843`. Actúa solo como periférico (espera que el mano se conecte). Guarda el último comando recibido en `ultimo_recibido`.

**movimientos.py — ManejadorMovimientos**
- Controla un puente H L298N con 4 pines de dirección (16, 17, 18, 19) y 2 PWM de velocidad (25, 26)
- Velocidad por defecto: 700/1023 (~68%)
- `ejecutar_comando(cmd)` despacha al método correspondiente:
  - `D` → ambos motores adelante
  - `R` → ambos motores atrás
  - `DL` → motor derecho adelante, izquierdo atrás (gira izquierda)
  - `DR` → motor izquierdo adelante, derecho atrás (gira derecha)
  - `RL/RR` → variantes de atrás con giro
  - `P` o desconocido → parar (todos los pines off, PWM en 0)

**main.py**
```
loop:
  1. bluetooth_manager.recibir_datos() → cmd o None
  2. si hay cmd → ejecutar_comando(cmd)
  3. si no hay cmd → esperar
  4. sleep(1)
```

---

## Entorno de desarrollo

- **MicroPython** flasheado en ambos ESP32 (usando esptool)
- **VS Code** como IDE
- **mpremote** para subir y ejecutar código en los ESP32

### Subir archivos al ESP32
```bash
mpremote connect COM9 fs cp <archivo> :<archivo>
```

### Dependencias en la PC
```bash
pip install pyserial matplotlib bleak mpremote esptool keras numpy scikit-learn
```

---

## Estado actual del proyecto

### Listo
- [x] Red neuronal entrenada en PC (`neurona/entrenar_modelo.py`)
- [x] Pesos exportados a binario (`pesos_modelo.bin`)
- [x] Inferencia corriendo en ESP32 mano sin librerías externas
- [x] Comunicación BLE mano ↔ PC funcional
- [x] Código del carro completo (`CodigoPequeñoAuto/`)
- [x] ESP32 carro con sus 3 archivos subidos

### Pendiente
- [ ] Subir `ble_cliente.py` al ESP32 mano (COM9):
  ```
  mpremote connect COM9 fs cp LecturaDeDatos/ble_cliente.py :ble_cliente.py
  ```
- [ ] Probar conexión BLE mano → carro y verificar prints: `"Buscando carro..."`, `"Carro listo"`
- [ ] Validar que los gestos mueven el carro correctamente

---

## Estructura de archivos del repo

```
CarroListo/
├── neurona/                  # Entrenamiento en PC (Python/Keras)
│   ├── recolectar.py         # Captura datos del sensor via BLE
│   ├── entrenar_modelo.py    # Entrena la red neuronal
│   ├── exportar_pesos.py     # Convierte Keras → pesos_modelo.bin
│   ├── 3_inferencia.py       # Prueba del modelo en PC
│   └── datos_gestos.csv      # Dataset de gestos
│
├── LecturaDeDatos/           # Código para el ESP32 mano
│   ├── main_modelo.py        # → se sube como main.py
│   ├── sensor.py
│   ├── inferencia.py
│   ├── ble_manager.py
│   ├── ble_cliente.py
│   └── pesos_modelo.bin
│
└── CodigoPequeñoAuto/        # Código para el ESP32 carro
    ├── main.py
    ├── ble_manager.py
    └── movimientos.py
```
