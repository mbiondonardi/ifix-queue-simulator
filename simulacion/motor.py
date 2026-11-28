import pandas as pd
import random
from .generadores import generar_llegada_exponencial, generar_atencion_uniforme, generar_reparacion_exponencial
from .modelos import Cliente, Encargado, Equipo


class MotorSimulacion:
    def __init__(self, params):
        self.params = params

    def simular(self):
        # Parámetros iniciales
        tiempo_max = self.params['tiempo_X']
        iteraciones_max = self.params['iteraciones_N']
        hora_cierre = 480.0

        # Objetos del sistema
        encargado = Encargado()
        cola_recepcion = []  # Lista de objetos Cliente
        cola_reparacion = []  # Lista de objetos Equipo

        # Variables de estado del reloj y eventos
        reloj = 0.0
        evento_actual = "Inicio sim."
        iteracion = 0
        contador_clientes = 0
        equipos_activos = {}
        equipos_para_remover = set()

        # Próximos eventos
        rnd_llegada, tiempo_llegada = generar_llegada_exponencial(self.params['media_llegada'])
        prox_llegada = reloj + tiempo_llegada
        prox_fin_atencion = float('inf')
        prox_fin_reparacion = float('inf')
        prox_cierre = hora_cierre
        prox_apertura = float('inf')

        # Acumuladores para estadísticas
        tiempo_atendiendo_acum = 0.0
        tiempo_reparando_acum = 0.0
        tiempo_no_operativo = 0.0
        clientes_rechazados_cierre = 0
        tiempo_permanencia_acum = 0.0
        equipos_reparados = 0
        presupuesto_alto_total = 0
        presupuesto_alto_quedan = 0
        presupuesto_alto_se_van = 0

        vector_estado = []
        filas_agregadas = 0
        ultima_fila = None

        daily_data = {}
        last_cierre_day = None
        last_cierre_time = None
        pending_after_close = False

        # Variables temporales para la fila actual (se capturan del evento anterior)
        c_llegada = ""
        r_lleg = rnd_llegada
        t_lleg = tiempo_llegada
        c_atenc = ""
        r_atenc = ""
        t_atenc = ""
        r_pres = ""
        p_alto = ""
        r_perm = ""
        s_queda = ""
        r_rep = ""
        t_rep_val = ""

        reloj_anterior = 0.0
        reloj_evento_anterior = 0.0
        estado_anterior = encargado.estado

        while iteracion < iteraciones_max and reloj <= tiempo_max:
            # Preparar fila
            fila_actual = {
                "iteracion": iteracion,
                "evento": evento_actual,
                "reloj": round(reloj, 2),
                "ID Cliente": encargado.cliente_en_atencion.id_cliente if encargado.cliente_en_atencion else None,
                "rnd llegada": round(r_lleg, 2) if r_lleg != "" else None,
                "tiempo entre llegadas": round(t_lleg, 2) if t_lleg != "" else None,
                "proxima llegada": round(prox_llegada, 2) if prox_llegada != float('inf') else None,
                "rnd atencion": round(r_atenc, 2) if r_atenc != "" else None,
                "tiempo atencion": round(t_atenc, 2) if t_atenc != "" else None,
                "fin atencion": round(prox_fin_atencion, 2) if prox_fin_atencion != float('inf') else None,
                "rnd presupuesto alto": round(r_pres, 2) if r_pres != "" else None,
                "es presupuesto alto": p_alto,
                "rnd permanencia": round(r_perm, 2) if r_perm != "" else None,
                "se queda": s_queda,
                "rnd reparacion": round(r_rep, 2) if r_rep != "" else None,
                "tiempo reparacion": round(t_rep_val, 2) if t_rep_val != "" else None,
                "tiempo restante reparacion": round(encargado.tiempo_restante_reparacion, 2) if encargado.tiempo_restante_reparacion > 0 else None,
                "fin reparacion": round(prox_fin_reparacion, 2) if prox_fin_reparacion != float('inf') else None,
                "estado encargado": encargado.estado,
                "cola clientes": len(cola_recepcion),
                "cola reparaciones": len(cola_reparacion),
                "acumulador tiempo atencion": round(tiempo_atendiendo_acum, 2),
                "acumulador tiempo reparacion": round(tiempo_reparando_acum, 2),
                "acumulador permanencia": round(tiempo_permanencia_acum, 2),
                "equipos reparados": equipos_reparados,
                "promedio permanencia": round(tiempo_permanencia_acum / equipos_reparados, 2) if equipos_reparados > 0 else None
            }

            for equipo_id in sorted(equipos_activos):
                equipo = equipos_activos[equipo_id]
                estado_equipo = None
                if equipo.estado in ("En reparacion", "En reparación"):
                    estado_equipo = "En reparación"
                elif equipo.estado in ("En cola reparacion", "En cola reparación"):
                    estado_equipo = "En cola reparación"
                elif equipo.estado == "Interrumpido":
                    estado_equipo = "Interrumpido"
                fila_actual[f"equipo {equipo_id} estado"] = estado_equipo
                fila_actual[f"equipo {equipo_id} hora ingreso taller"] = round(equipo.hora_ingreso_taller, 2) if equipo.hora_ingreso_taller is not None else None

            # Registrar estado en el vector
            if reloj >= self.params['mostrar_desde_j'] and filas_agregadas < self.params['mostrar_cantidad_i']:
                vector_estado.append(fila_actual)
                # Sólo contamos las iteraciones que no sean la de Inicio sim.
                if fila_actual["evento"] != "Inicio sim.":
                    filas_agregadas += 1

            ultima_fila = fila_actual

            if equipos_para_remover:
                for equipo_id in equipos_para_remover:
                    equipos_activos.pop(equipo_id, None)
                equipos_para_remover.clear()

            # Variables Reset para el próximo evento
            c_llegada = ""
            r_lleg = ""
            t_lleg = ""
            c_atenc = ""
            r_atenc = ""
            t_atenc = ""
            r_pres = ""
            p_alto = ""
            r_perm = ""
            s_queda = ""
            r_rep = ""
            t_rep_val = ""

            # Determinar el próximo evento
            tiempos = {
                "Llegada Cliente": prox_llegada,
                "Fin Atencion": prox_fin_atencion,
                "Fin Reparacion": prox_fin_reparacion,
                "Cierre Local": prox_cierre,
                "Apertura Local": prox_apertura
            }
            evento_actual = min(tiempos, key=tiempos.get)
            reloj = tiempos[evento_actual]

            # Acumular tiempo del estado anterior DESPUÉS de procesar el evento
            if iteracion > 0:
                delta_t = reloj - reloj_anterior
                if estado_anterior == "Atendiendo":
                    tiempo_atendiendo_acum += delta_t
                elif estado_anterior == "Reparando":
                    tiempo_reparando_acum += delta_t

            reloj_evento_anterior = reloj_anterior
            reloj_anterior = reloj

            rnd_llegada = None

            # --- LÓGICA DE EVENTOS ---
            if evento_actual == "Llegada Cliente":
                contador_clientes += 1
                c_llegada = contador_clientes
                nuevo_cliente = Cliente(contador_clientes)
                nuevo_equipo = Equipo(contador_clientes)
                nuevo_cliente.equipo = nuevo_equipo
                nuevo_cliente.estado = "Llegada"
                nuevo_equipo.estado = "En recepcion"
                equipos_activos[nuevo_equipo.id_equipo] = nuevo_equipo

                r_lleg, t_lleg = generar_llegada_exponencial(self.params['media_llegada'])
                prox_llegada = reloj + t_lleg

                if encargado.estado == "Libre":
                    encargado.atender(nuevo_cliente)
                    c_atenc = nuevo_cliente.id_cliente
                    r_atenc, t_atenc = generar_atencion_uniforme(self.params['min_atencion'], self.params['max_atencion'])
                    prox_fin_atencion = reloj + t_atenc

                elif encargado.estado == "Atendiendo":
                    nuevo_cliente.estado = "En cola recepcion"
                    nuevo_equipo.estado = "En cola recepcion"
                    cola_recepcion.append(nuevo_cliente)

                elif encargado.estado == "Reparando":
                    # Se interrumpe la reparación
                    encargado.pausar_reparacion(prox_fin_reparacion - reloj)
                    prox_fin_reparacion = float('inf')

                    encargado.atender(nuevo_cliente)
                    c_atenc = nuevo_cliente.id_cliente
                    r_atenc, t_atenc = generar_atencion_uniforme(self.params['min_atencion'], self.params['max_atencion'])
                    prox_fin_atencion = reloj + t_atenc

            elif evento_actual == "Fin Atencion":
                cliente_procesado = encargado.finalizar_atencion()

                # Evaluación del presupuesto
                r_pres = random.random()
                cliente_procesado.presupuesto_alto = (r_pres <= self.params['prob_alto'])
                p_alto = "Si" if cliente_procesado.presupuesto_alto else "No"
                if cliente_procesado.presupuesto_alto:
                    presupuesto_alto_total += 1

                if cliente_procesado.presupuesto_alto:
                    r_perm = random.random()
                    # Se queda solo si rnd está >= prob_rechazo y < 0.99
                    cliente_procesado.se_queda = (r_perm >= self.params['prob_rechazo'] and r_perm < 0.99)
                    s_queda = "Si" if cliente_procesado.se_queda else "No"
                    if cliente_procesado.se_queda:
                        presupuesto_alto_quedan += 1
                        cliente_procesado.estado = "Deja equipo"
                        cliente_procesado.equipo.hora_ingreso_taller = reloj
                        cliente_procesado.equipo.estado = "En cola reparacion"
                        cola_reparacion.append(cliente_procesado.equipo)
                    else:
                        presupuesto_alto_se_van += 1
                        cliente_procesado.estado = "Se retira"
                        cliente_procesado.equipo.estado = "Retirado"
                        equipos_para_remover.add(cliente_procesado.equipo.id_equipo)
                else:
                    cliente_procesado.se_queda = True
                    s_queda = "-"
                    cliente_procesado.estado = "Deja equipo"
                    cliente_procesado.equipo.hora_ingreso_taller = reloj
                    cliente_procesado.equipo.estado = "En cola reparacion"
                    cola_reparacion.append(cliente_procesado.equipo)

                # Evaluar qué sigue
                if len(cola_recepcion) > 0:
                    proximo_a_atender = cola_recepcion.pop(0)
                    encargado.atender(proximo_a_atender)
                    c_atenc = proximo_a_atender.id_cliente
                    r_atenc, t_atenc = generar_atencion_uniforme(self.params['min_atencion'], self.params['max_atencion'])
                    prox_fin_atencion = reloj + t_atenc
                else:
                    prox_fin_atencion = float('inf')

                    if encargado.tiempo_restante_reparacion > 0:
                        encargado.reanudar_reparacion()
                        prox_fin_reparacion = reloj + encargado.tiempo_restante_reparacion
                        encargado.tiempo_restante_reparacion = 0.0

                    elif len(cola_reparacion) > 0:
                        proximo_a_reparar = cola_reparacion.pop(0)
                        encargado.reparar(proximo_a_reparar)
                        r_rep, t_rep_val = generar_reparacion_exponencial(self.params['media_reparacion'])
                        prox_fin_reparacion = reloj + t_rep_val

            elif evento_actual == "Fin Reparacion":
                equipo_reparado = encargado.finalizar_reparacion()

                # Calcular la permanencia para este equipo (estuvo esperando + reparando)
                if equipo_reparado and equipo_reparado.hora_ingreso_taller is not None:
                    tiempo_permanencia_acum += (reloj - equipo_reparado.hora_ingreso_taller)
                    equipos_reparados += 1
                if equipo_reparado is not None:
                    equipos_para_remover.add(equipo_reparado.id_equipo)

                if len(cola_reparacion) > 0:
                    proximo_a_reparar = cola_reparacion.pop(0)
                    encargado.reparar(proximo_a_reparar)
                    r_rep, t_rep_val = generar_reparacion_exponencial(self.params['media_reparacion'])
                    prox_fin_reparacion = reloj + t_rep_val
                else:
                    prox_fin_reparacion = float('inf')

            elif evento_actual == "Cierre Local":
                rechazados_cierre = len(cola_recepcion)
                clientes_rechazados_cierre += rechazados_cierre
                day_index = int(reloj // 960)
                daily_data[day_index] = {
                    "dia": day_index + 1,
                    "rechazados_cierre": rechazados_cierre,
                    "cola_personas": len(cola_recepcion),
                    "equipos_sistema": len(equipos_activos),
                    "extra_reparacion": 0.0,
                }

                last_cierre_day = day_index
                last_cierre_time = reloj
                pending_after_close = (
                    encargado.estado == "Reparando"
                    or len(cola_reparacion) > 0
                    or encargado.tiempo_restante_reparacion > 0
                )
                for cliente in cola_recepcion:
                    cliente.estado = "Rechazado cierre"
                    if cliente.equipo is not None:
                        cliente.equipo.estado = "Retirado"
                        equipos_para_remover.add(cliente.equipo.id_equipo)
                cola_recepcion.clear()

                apertura_manana = reloj + 960
                prox_cierre = float('inf')
                prox_apertura = apertura_manana
                prox_llegada = float('inf')

            elif evento_actual == "Apertura Local":
                tiempo_no_operativo += reloj - reloj_evento_anterior
                prox_apertura = float('inf')
                prox_cierre = reloj + 480

                r_lleg, t_lleg = generar_llegada_exponencial(self.params['media_llegada'])
                prox_llegada = reloj + t_lleg

                if pending_after_close and last_cierre_day is not None and last_cierre_time is not None:
                    extra = max(0.0, reloj - last_cierre_time)
                    if last_cierre_day in daily_data:
                        daily_data[last_cierre_day]["extra_reparacion"] = round(extra, 2)
                    pending_after_close = False

            iteracion += 1
            estado_anterior = encargado.estado

            if (
                pending_after_close
                and last_cierre_day is not None
                and last_cierre_time is not None
                and reloj >= last_cierre_time
                and encargado.estado != "Reparando"
                and len(cola_reparacion) == 0
                and encargado.tiempo_restante_reparacion == 0.0
            ):
                extra = max(0.0, reloj - last_cierre_time)
                if last_cierre_day in daily_data:
                    daily_data[last_cierre_day]["extra_reparacion"] = round(extra, 2)
                pending_after_close = False

        tiempo_total_operativo = reloj - tiempo_no_operativo
        porcentaje_recepcion = (tiempo_atendiendo_acum / tiempo_total_operativo) * 100 if tiempo_total_operativo > 0 else 0
        porcentaje_reparacion = (tiempo_reparando_acum / tiempo_total_operativo) * 100 if tiempo_total_operativo > 0 else 0
        promedio_permanencia = (tiempo_permanencia_acum / equipos_reparados) if equipos_reparados > 0 else 0
        tiempo_libre = max(0.0, tiempo_total_operativo - tiempo_atendiendo_acum - tiempo_reparando_acum)

        metricas = {
            "rechazados_cierre": clientes_rechazados_cierre,
            "porcentaje_recepcion": round(porcentaje_recepcion, 2),
            "porcentaje_reparacion": round(porcentaje_reparacion, 2),
            "promedio_permanencia": round(promedio_permanencia, 2),
            "tiempo_total": round(tiempo_total_operativo, 2),
            "tiempo_recepcion": round(tiempo_atendiendo_acum, 2),
            "tiempo_reparacion": round(tiempo_reparando_acum, 2),
            "tiempo_libre": round(tiempo_libre, 2),
            "presupuesto_alto_total": presupuesto_alto_total,
            "presupuesto_alto_quedan": presupuesto_alto_quedan,
            "presupuesto_alto_se_van": presupuesto_alto_se_van,
        }

        df = pd.DataFrame(vector_estado)
        df = df.fillna("-").astype(str).replace({"None": "-", "nan": "-", "": "-"})

        daily_df = pd.DataFrame(list(daily_data.values()))
        return df, metricas, ultima_fila, daily_df
