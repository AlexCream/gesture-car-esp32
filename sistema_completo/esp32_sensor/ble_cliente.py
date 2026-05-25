import bluetooth

_IRQ_SCAN_RESULT                 = 5
_IRQ_SCAN_DONE                   = 6
_IRQ_PERIPHERAL_CONNECT          = 7
_IRQ_PERIPHERAL_DISCONNECT       = 8
_IRQ_GATTC_SERVICE_RESULT        = 9
_IRQ_GATTC_CHARACTERISTIC_RESULT = 11

NOMBRE_CARRO   = "ESP32-AUTOMOVIL"
_UUID_SERVICIO = bluetooth.UUID("6E400001-A1B5-C4F2-D5BA-1427B53AD843")
_UUID_RX       = bluetooth.UUID("6E400002-A1B5-C4F2-D5BA-1427B53AD843")


def _nombre_adv(adv_data):
    i = 0
    while i < len(adv_data) - 1:
        n = adv_data[i]
        if n == 0:
            break
        if adv_data[i + 1] in (0x08, 0x09) and i + 1 + n <= len(adv_data):
            return bytes(adv_data[i + 2: i + 1 + n]).decode("utf-8", "ignore")
        i += 1 + n
    return None


class BLECliente:
    def __init__(self, manager):
        # Reutiliza la misma instancia BLE del BluetoothManager
        self._ble     = manager.ble
        self._manager = manager
        manager.set_central_irq(self._irq)

        self._conectado   = False
        self._conn_handle = None
        self._rx_handle   = None
        self._buscando    = False

    def _irq(self, event, data):
        if event == _IRQ_SCAN_RESULT:
            addr_type, addr, adv_type, rssi, adv_data = data
            if _nombre_adv(bytes(adv_data)) == NOMBRE_CARRO:
                self._ble.gap_scan(None)
                self._buscando = False
                self._ble.gap_connect(addr_type, addr)
                print("Carro encontrado, conectando...")

        elif event == _IRQ_SCAN_DONE:
            self._buscando = False

        elif event == _IRQ_PERIPHERAL_CONNECT:
            self._conn_handle = data[0]
            self._manager.pausar_publicidad()
            self._ble.gattc_discover_services(self._conn_handle)

        elif event == _IRQ_PERIPHERAL_DISCONNECT:
            self._conectado   = False
            self._conn_handle = None
            self._rx_handle   = None
            self._manager.reanudar_publicidad()
            print("Carro desconectado")

        elif event == _IRQ_GATTC_SERVICE_RESULT:
            conn, start, end, uuid = data
            if uuid == _UUID_SERVICIO:
                self._ble.gattc_discover_characteristics(conn, start, end)

        elif event == _IRQ_GATTC_CHARACTERISTIC_RESULT:
            conn, _, val_h, _, uuid = data
            if uuid == _UUID_RX:
                self._rx_handle   = val_h
                self._conectado   = True
                print("Carro listo")

    def buscar(self):
        if not self._buscando and not self._conectado:
            self._buscando = True
            try:
                self._ble.gap_scan(5000, 50000, 30000, True)
            except TypeError:
                self._ble.gap_scan(5000, 50000, 30000)
            print("Buscando carro...")

    def enviar(self, comando: str) -> bool:
        if self._conectado and self._rx_handle is not None:
            try:
                self._ble.gattc_write(self._conn_handle, self._rx_handle, comando.encode(), 1)
                return True
            except OSError:
                self._conectado = False
        return False

    @property
    def conectado(self):
        return self._conectado
