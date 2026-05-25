from machine import Pin, PWM

class ManejadorMovimientos:
    def __init__(self, velocidad=700):
        self.in1 = Pin(16, Pin.OUT)
        self.in2 = Pin(17, Pin.OUT)
        self.in3 = Pin(18, Pin.OUT)
        self.in4 = Pin(19, Pin.OUT)
        self.ena = PWM(Pin(25), freq=1000)
        self.enb = PWM(Pin(26), freq=1000)
        self.velocidad = velocidad

    def parar(self):
        self.in1.off()
        self.in2.off()
        self.in3.off()
        self.in4.off()
        self.ena.duty(0)
        self.enb.duty(0)

    def adelante(self, velocidad=None):
        if velocidad is None:
            velocidad = self.velocidad
        self.in1.on()
        self.in2.off()
        self.in3.on()
        self.in4.off()
        self.ena.duty(velocidad)
        self.enb.duty(velocidad)

    def adelante_izquierda(self, velocidad=None):
        # Motor A (izq) lento, Motor B (der) rapido → curva izquierda
        if velocidad is None:
            velocidad = self.velocidad
        self.in1.on()
        self.in2.off()
        self.in3.on()
        self.in4.off()
        self.ena.duty(velocidad // 3)
        self.enb.duty(velocidad)

    def adelante_derecha(self, velocidad=None):
        # Motor A (izq) rapido, Motor B (der) lento → curva derecha
        if velocidad is None:
            velocidad = self.velocidad
        self.in1.on()
        self.in2.off()
        self.in3.on()
        self.in4.off()
        self.ena.duty(velocidad)
        self.enb.duty(velocidad // 3)

    def atras(self, velocidad=None):
        if velocidad is None:
            velocidad = self.velocidad
        self.in1.off()
        self.in2.on()
        self.in3.off()
        self.in4.on()
        self.ena.duty(velocidad)
        self.enb.duty(velocidad)

    def atras_izquierda(self, velocidad=None):
        # Motor A (izq) lento, Motor B (der) rapido → curva izquierda hacia atras
        if velocidad is None:
            velocidad = self.velocidad
        self.in1.off()
        self.in2.on()
        self.in3.off()
        self.in4.on()
        self.ena.duty(velocidad // 3)
        self.enb.duty(velocidad)

    def atras_derecha(self, velocidad=None):
        # Motor A (izq) rapido, Motor B (der) lento → curva derecha hacia atras
        if velocidad is None:
            velocidad = self.velocidad
        self.in1.off()
        self.in2.on()
        self.in3.off()
        self.in4.on()
        self.ena.duty(velocidad)
        self.enb.duty(velocidad // 3)

    def ejecutar_comando(self, comando):
        if comando == "P":
            self.parar()
        elif comando == "D":
            self.adelante()
        elif comando == "R":
            self.atras()
        elif comando == "DL":
            self.adelante_izquierda()
        elif comando == "DR":
            self.adelante_derecha()
        elif comando == "RL":
            self.atras_izquierda()
        elif comando == "RR":
            self.atras_derecha()
        else:
            self.parar()
