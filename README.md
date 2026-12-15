# gesture-car-esp32

A gesture-controlled RC car. A small neural network running **on an ESP32 microcontroller** reads a motion sensor on the hand, classifies the gesture and drives the car over Bluetooth Low Energy. No phone app, no buttons: tilt your hand and the car moves.

![Car driven by hand gestures](media/demo.gif)

Full demo video (muted, 76 s): [media/demo.mp4](media/demo.mp4)

## How it works

```
[Hand]                                   [Car]
ESP32 + MPU-6050                         ESP32 + L298N + 2 DC motors
1. Read accelerometer + gyroscope        4. Receive command over BLE
2. Run the MLP on-device                 5. Drive the motors
3. Send the command over BLE  ------->
```

- **Sensor:** MPU-6050 (6 axes) over I2C, sampled every 100 ms.
- **Model:** multilayer perceptron 6 -> 64 -> 32 -> 7 trained with Keras on 12,000 labelled samples, 7 gestures (stop, forward, back and four diagonal turns).
- **Accuracy:** 98 % on the held-out test set (20 % stratified split).
- **On-device inference:** weights exported to an 11 KB binary and evaluated in plain MicroPython (`struct` + `math`), no TensorFlow Lite or ulab. Predictions below 0.75 confidence are ignored.
- **Link:** the hand ESP32 is a BLE central that finds the car (`ESP32-AUTOMOVIL`) and writes commands; it also notifies a PC with the command and confidence for live monitoring.
- **Car:** H-bridge (L298N) with PWM speed control.

## Repository layout

| Folder | Runs on | Contents |
|---|---|---|
| `neurona/` | PC | data collection, training, weight export, dataset (`datos_gestos.csv`) |
| `LecturaDeDatos/` | hand ESP32 | sensor driver, MLP inference, BLE central and peripheral, main loop |
| `CodigoPequeñoAuto/` | car ESP32 | BLE peripheral and motor control |
| `BluetoothPcPython/` | PC | BLE monitor and manual command sender |
| `docs/` | | wiring, architecture and upload notes (Spanish) |

## Pipeline

1. `neurona/recolectar.py`: record labelled sensor readings over BLE.
2. `neurona/entrenar_modelo.py`: train the MLP and report test accuracy.
3. `neurona/exportar_pesos.py`: export weights and normalisation to `pesos_modelo.bin`.
4. Upload `LecturaDeDatos/` to the hand ESP32 and `CodigoPequeñoAuto/` to the car with `mpremote` (see [docs/UPLOAD.es.md](docs/UPLOAD.es.md)).

```bash
pip install pyserial bleak mpremote esptool keras numpy pandas scikit-learn
```

## Hardware

2x ESP32, MPU-6050, L298N motor driver, 2 DC motors and chassis, 7.4 V LiPo (9 V battery for testing). Wiring in [docs/PROJECT.es.md](docs/PROJECT.es.md).

## Stack

MicroPython, Python, Keras, scikit-learn, BLE, I2C, ESP32.

## Team

Built in 2026 by [AlexCream](https://github.com/AlexCream), [Wenchez](https://github.com/Wenchez) and [GordoomHub](https://github.com/GordoomHub). See the commit history for individual contributions.
