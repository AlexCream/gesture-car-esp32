import serial
import math
import time
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque

ser = serial.Serial('COM8', 115200, timeout=1)

max_puntos = 200
fus_x = deque(maxlen=max_puntos)
fus_y = deque(maxlen=max_puntos)
acel_x_data = deque(maxlen=max_puntos)
acel_y_data = deque(maxlen=max_puntos)

angulo_x = 0.0
angulo_y = 0.0
alfa = 0.98
ultimo_tiempo = time.time()

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6))
fig.suptitle('Filtro complementario vs Acelerómetro')

def actualizar(frame):
    global angulo_x, angulo_y, ultimo_tiempo

    while ser.in_waiting:
        try:
            linea = ser.readline().decode('utf-8').strip()
            valores = linea.split(',')
            if len(valores) == 6:
                ax_val = float(valores[0])
                ay_val = float(valores[1])
                az_val = float(valores[2])
                gx_val = float(valores[3])
                gy_val = float(valores[4])

                ahora = time.time()
                dt = ahora - ultimo_tiempo
                ultimo_tiempo = ahora

                # Ángulos del acelerómetro
                acel_x = math.atan2(ay_val, az_val) * 180 / math.pi
                acel_y = math.atan2(-ax_val, az_val) * 180 / math.pi

                # Filtro complementario
                angulo_x = alfa * (angulo_x + gx_val * dt) + (1 - alfa) * acel_x
                angulo_y = alfa * (angulo_y + gy_val * dt) + (1 - alfa) * acel_y

                fus_x.append(angulo_x)
                fus_y.append(angulo_y)
                acel_x_data.append(acel_x)
                acel_y_data.append(acel_y)
        except:
            pass

    ax1.clear()
    ax1.plot(fus_x, label='Fusionado', color='blue', linewidth=2)
    ax1.plot(acel_x_data, label='Solo acel', color='red', alpha=0.5)
    ax1.set_ylabel('Ángulo X (°)')
    ax1.set_ylim(-180, 180)
    ax1.legend(loc='upper right')
    ax1.grid(True)

    ax2.clear()
    ax2.plot(fus_y, label='Fusionado', color='blue', linewidth=2)
    ax2.plot(acel_y_data, label='Solo acel', color='red', alpha=0.5)
    ax2.set_ylabel('Ángulo Y (°)')
    ax2.set_ylim(-180, 180)
    ax2.legend(loc='upper right')
    ax2.grid(True)

ani = animation.FuncAnimation(fig, actualizar, interval=50)
plt.tight_layout()
plt.show()
ser.close()