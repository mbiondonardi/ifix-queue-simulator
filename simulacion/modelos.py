class Cliente:
    def __init__(self, id_cliente):
        self.id_cliente = id_cliente
        self.estado = "Nuevo"
        self.equipo = None
        self.presupuesto_alto = None
        self.se_queda = None


class Equipo:
    def __init__(self, id_equipo):
        self.id_equipo = id_equipo
        self.estado = "Nuevo"
        self.hora_ingreso_taller = None


class Encargado:
    def __init__(self):
        self.estado = "Libre"
        self.cliente_en_atencion = None
        self.equipo_en_reparacion = None
        self.tiempo_restante_reparacion = 0.0

    def atender(self, cliente):
        self.estado = "Atendiendo"
        self.cliente_en_atencion = cliente
        cliente.estado = "En recepcion"
        if cliente.equipo is not None:
            cliente.equipo.estado = "En recepcion"

    def reparar(self, equipo):
        self.estado = "Reparando"
        self.equipo_en_reparacion = equipo
        equipo.estado = "En reparacion"

    def pausar_reparacion(self, tiempo_restante):
        # Guarda el estado de la reparación actual para atender a alguien
        self.tiempo_restante_reparacion = tiempo_restante
        if self.equipo_en_reparacion is not None:
            self.equipo_en_reparacion.estado = "Interrumpido"

    def reanudar_reparacion(self):
        # Retoma exactamente donde lo dejó
        self.estado = "Reparando"
        if self.equipo_en_reparacion is not None:
            self.equipo_en_reparacion.estado = "En reparacion"

    def finalizar_atencion(self):
        cliente_saliente = self.cliente_en_atencion
        self.cliente_en_atencion = None
        self.estado = "Libre"
        return cliente_saliente

    def finalizar_reparacion(self):
        equipo_reparado = self.equipo_en_reparacion
        if equipo_reparado is not None:
            equipo_reparado.estado = "Reparado"
        self.equipo_en_reparacion = None
        self.tiempo_restante_reparacion = 0.0
        self.estado = "Libre"
        return equipo_reparado
