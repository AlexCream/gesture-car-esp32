from machine import Pin, PWM
import time

# Pines de dirección
in1 = Pin(16, Pin.OUT)
in2 = Pin(17, Pin.OUT)
in3 = Pin(18, Pin.OUT)
in4 = Pin(19, Pin.OUT)

# PWM para velocidad (0-1023)
ena = PWM(Pin(25), freq=1000)
enb = PWM(Pin(26), freq=1000)

def adelante(velocidad=700):
    in1.on()
    in2.off()
    in3.on()
    in4.off()
    ena.duty(velocidad)
    enb.duty(velocidad)

def atras(velocidad=700):
    in1.off()
    in2.on()
    in3.off()
    in4.on()
    ena.duty(velocidad)
    enb.duty(velocidad)

def izquierda(velocidad=700):
    in1.off()
    in2.on()
    in3.on()
    in4.off()
    ena.duty(velocidad)
    enb.duty(velocidad)

def derecha(velocidad=700):
    in1.on()
    in2.off()
    in3.off()
    in4.on()
    ena.duty(velocidad)
    enb.duty(velocidad)

def parar():
    in1.off()
    in2.off()
    in3.off()
    in4.off()
    ena.duty(0)
    enb.duty(0)

# Secuencia de prueba
print("Adelante")
adelante()
time.sleep(2)

print("Parar")
parar()
time.sleep(1)

print("Atras")
atras()
time.sleep(2)

print("Parar")
parar()
time.sleep(1)

print("Izquierda")
izquierda()
time.sleep(2)

print("Parar")
parar()
time.sleep(1)

print("Derecha")
derecha()
time.sleep(2)

print("Parar")
parar()
print("Prueba terminada")