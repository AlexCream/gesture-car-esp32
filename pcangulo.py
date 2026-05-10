import serial
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque

ser = serial.Serial('COM8', 115200, timeout=1)

max_puntos = 200
angulo_x = deque(maxlen=max_puntos)
angulo_y = deque(maxlen=max_puntos)

fig, ax1 = plt.subplots(figsize=(10, 4))
fig.suptitle('Inclinación MPU-6050')

def actualizar(frame):
    while ser.in_waiting:
        try:
            linea = ser.readline().decode('utf-8').strip()
            valores = linea.split(',')
            if len(valores) == 2:
                angulo_x.append(float(valores[0]))
                angulo_y.append(float(valores[1]))
        except:
            pass

    ax1.clear()
    ax1.plot(angulo_x, label='Ángulo X', color='red')
    ax1.plot(angulo_y, label='Ángulo Y', color='blue')
    ax1.set_ylabel('Grados (°)')
    ax1.set_ylim(-180, 180)
    ax1.legend(loc='upper right')
    ax1.grid(True)

ani = animation.FuncAnimation(fig, actualizar, interval=50)
plt.tight_layout()
plt.show()
ser.close()