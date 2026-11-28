import io
import altair as alt
import pandas as pd
import streamlit as st
from simulacion.motor import MotorSimulacion

st.set_page_config(page_title="Simulador de Colas · i-Fix", layout="wide")

st.title("Simulador de Colas · i-Fix")
st.caption(
    "Simulación de eventos discretos para un taller técnico con atención prioritaria e interrupción de reparaciones."
)

if "df_estado" not in st.session_state:
    st.session_state.df_estado = None
    st.session_state.metricas = None
    st.session_state.parametros_usados = None
    st.session_state.ultima_fila = None
    st.session_state.daily_df = None

if "active_tab" not in st.session_state:
    st.session_state.active_tab = "Parámetros"

if "tabs_key_version" not in st.session_state:
    st.session_state.tabs_key_version = 0

if "mostrar_alerta_exito" not in st.session_state:
    st.session_state.mostrar_alerta_exito = False

tab_parametros, tab_tabla, tab_graficos = st.tabs(
    [
        "Parámetros",
        "Tabla de Resultados",
        "Gráficos",
    ],
    default=st.session_state.active_tab,
    key=f"main_tabs_{st.session_state.tabs_key_version}",
)

with tab_parametros:
    st.header("Parámetros de Simulación")
    with st.form("form_parametros"):
        st.subheader("Generales")
        col_gen_1, col_gen_2 = st.columns(2)
        with col_gen_1:
            tiempo_X = st.number_input("Tiempo a simular X (minutos)", value=10000.00, format="%.2f", step=0.01)
        with col_gen_2:
            iteraciones_N = st.number_input("Iteraciones máximas N", value=100000, min_value=1, step=1, format="%d")

        st.subheader("Llegadas y Atención")
        col_lleg_1, col_lleg_2, col_lleg_3 = st.columns(3)
        with col_lleg_1:
            media_llegada = st.number_input("Media entre llegadas (min)", value=45.0, format="%.2f", step=0.01)
        with col_lleg_2:
            min_atencion = st.number_input("Mínimo atención (min)", value=10.0, format="%.2f", step=0.01)
        with col_lleg_3:
            max_atencion = st.number_input("Máximo atención (min)", value=20.0, format="%.2f", step=0.01)

        st.subheader("Reparación y Decisiones")
        col_rep_1, col_rep_2, col_rep_3 = st.columns(3)
        with col_rep_1:
            media_reparacion = st.number_input("Media reparación (min)", value=90.0, format="%.2f", step=0.01)
        with col_rep_2:
            prob_alto = st.number_input("Prob. presupuesto alto", value=0.3, min_value=0.0, max_value=1.0, step=0.01, format="%.2f")
        with col_rep_3:
            prob_rechazo = st.number_input("Prob. rechazo si alto", value=0.5, min_value=0.0, max_value=1.0, step=0.01, format="%.2f")

        st.subheader("Visualización")
        col_vis_1, col_vis_2 = st.columns(2)
        with col_vis_1:
            mostrar_cantidad_i = st.number_input("Mostrar i iteraciones", value=50, min_value=1, step=1, format="%d")
        with col_vis_2:
            mostrar_desde_j_horas = st.number_input("A partir de qué hora j (en horas)", value=0.0, format="%.2f", step=0.01)

        ejecutar = st.form_submit_button("Ejecutar Simulación", type="primary")

    if ejecutar:
        parametros = {
            'tiempo_X': tiempo_X,
            'mostrar_cantidad_i': mostrar_cantidad_i,
            'mostrar_desde_j': mostrar_desde_j_horas * 60,  # Lo pasamos a minutos para el reloj
            'iteraciones_N': iteraciones_N,
            'media_llegada': media_llegada,
            'min_atencion': min_atencion,
            'max_atencion': max_atencion,
            'media_reparacion': media_reparacion,
            'prob_alto': prob_alto,
            'prob_rechazo': prob_rechazo,
        }

        with st.spinner("Simulando vector de estado..."):
            motor = MotorSimulacion(parametros)
            df_estado, metricas, ultima_fila, daily_df = motor.simular()

            # Guardado en el estado de la sesión
            st.session_state.df_estado = df_estado
            st.session_state.metricas = metricas
            st.session_state.parametros_usados = parametros
            st.session_state.ultima_fila = ultima_fila
            st.session_state.daily_df = daily_df
            st.session_state.active_tab = "Tabla de Resultados"
            st.session_state.mostrar_alerta_exito = True
            st.session_state.tabs_key_version += 1

            st.rerun()

with tab_tabla:
    if st.session_state.df_estado is not None:
        if st.session_state.mostrar_alerta_exito:
            st.success("¡Simulación completada con éxito!")
            st.session_state.mostrar_alerta_exito = False

        df_estado = st.session_state.df_estado
        metricas = st.session_state.metricas
        param_actuales = st.session_state.parametros_usados
        ultima_fila = st.session_state.ultima_fila

        st.subheader("Métricas de la Simulación")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Clientes rechazados por cierre (18:00)", metricas["rechazados_cierre"])
        col2.metric("% Tiempo en Recepción", f"{metricas['porcentaje_recepcion']}%")
        col3.metric("% Tiempo en Reparación", f"{metricas['porcentaje_reparacion']}%")
        col4.metric("Perm. Prom. en Taller (min)", f"{metricas['promedio_permanencia']}")

        st.subheader(
            f"Vector de Estado (Mostrando hasta {param_actuales['mostrar_cantidad_i']} filas a partir del minuto de reloj {param_actuales['mostrar_desde_j']})"
        )

        st.markdown(
            """
            <style>
            .stDataFrame thead th {
                position: sticky;
                top: 0;
                z-index: 1;
                background-color: #0f1116;
            }
            .stDataFrame tbody tr:last-child td {
                position: sticky;
                bottom: 0;
                z-index: 3;
                background-color: #0f1116;
                font-weight: 700;
                border-top: 2px solid #4f4f4f;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        # Aumentamos el height a 800 y ocultamos el índice para mejor visualización
        df_display = df_estado.copy()
        string_cols = {
            "evento",
            "es presupuesto alto",
            "se queda",
            "estado encargado",
        }
        for col in df_display.columns:
            if col in string_cols or "estado" in col:
                continue
            df_display[col] = pd.to_numeric(df_display[col], errors="coerce")

        ultima_df = pd.DataFrame([ultima_fila]).reindex(columns=df_display.columns)
        for col in ultima_df.columns:
            if col in string_cols or "estado" in col:
                continue
            ultima_df[col] = pd.to_numeric(ultima_df[col], errors="coerce")

        df_table = pd.concat([df_display, ultima_df], ignore_index=True)

        def resaltar_ultima_fila(fila):
            if fila.name == len(df_table) - 1:
                return [
                    "position: sticky; bottom: 0; z-index: 3; background-color: #0f1116; font-weight: 700; border-top: 2px solid #4f4f4f;"
                ] * len(fila)
            return [""] * len(fila)

        df_style = (
            df_table.style
            .format(na_rep="", precision=2)
            .apply(resaltar_ultima_fila, axis=1)
            .set_properties(**{"text-align": "center"})
            .set_table_styles([{"selector": "th", "props": [("text-align", "center")]}])
        )
        st.dataframe(df_style, width="stretch", height=800, hide_index=True)

        st.subheader("Última Fila")
        ultima_fila_style = (
            ultima_df.style
            .format(na_rep="", precision=2)
            .set_properties(**{"text-align": "center"})
            .set_table_styles([{"selector": "th", "props": [("text-align", "center")]}])
        )
        st.dataframe(ultima_fila_style, width="stretch", height=82, hide_index=True)

        # Botón para descargar a Excel
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df_estado.to_excel(writer, index=False, sheet_name='Vector de Estado')

        st.download_button(
            label="Descargar Vector de Estado a Excel",
            data=buffer.getvalue(),
            file_name="simulacion_ifix.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    else:
        st.caption("Ejecutá una simulación desde la pestaña Parámetros para ver los resultados.")

with tab_graficos:
    st.header("Gráficos")
    if st.session_state.df_estado is None:
        st.caption("Ejecutá una simulación para ver los gráficos.")
    else:
        metricas = st.session_state.metricas
        daily_df = st.session_state.daily_df

        pie_data = pd.DataFrame([
            {"estado": "Reparación", "tiempo": metricas["tiempo_reparacion"]},
            {"estado": "Atención", "tiempo": metricas["tiempo_recepcion"]},
            {"estado": "Libre", "tiempo": metricas["tiempo_libre"]},
        ])
        total_tiempo = pie_data["tiempo"].sum()
        if total_tiempo > 0:
            pie_data["porcentaje"] = (pie_data["tiempo"] / total_tiempo) * 100
        else:
            pie_data["porcentaje"] = 0.0
        pie_data["estado_leyenda"] = pie_data.apply(
            lambda fila: f"{fila['estado']}: {fila['porcentaje']:.1f}%",
            axis=1,
        )

        pie_chart = (
            alt.Chart(pie_data)
            .mark_arc(innerRadius=50)
            .encode(
                theta=alt.Theta(field="tiempo", type="quantitative"),
                color=alt.Color(field="estado_leyenda", type="nominal", title=None),
                tooltip=[
                    alt.Tooltip("estado:N", title="Estado"),
                    alt.Tooltip("tiempo:Q", title="Tiempo"),
                    alt.Tooltip("porcentaje:Q", title="Porcentaje", format=".1f"),
                ],
            )
            .properties(title="Distribución de tiempos del servidor")
        )

        presupuesto_total = metricas["presupuesto_alto_total"]
        presupuesto_quedan = metricas["presupuesto_alto_quedan"]
        presupuesto_se_van = metricas["presupuesto_alto_se_van"]
        if presupuesto_total > 0:
            presupuesto_data = pd.DataFrame([
                {"resultado": "Se queda", "porcentaje": round((presupuesto_quedan / presupuesto_total) * 100, 2)},
                {"resultado": "Se va", "porcentaje": round((presupuesto_se_van / presupuesto_total) * 100, 2)},
            ])
        else:
            presupuesto_data = pd.DataFrame([
                {"resultado": "Se queda", "porcentaje": 0.0},
                {"resultado": "Se va", "porcentaje": 0.0},
            ])

        presupuesto_chart = (
            alt.Chart(presupuesto_data)
            .mark_bar()
            .encode(
                x=alt.X("resultado:N", title="Resultado"),
                y=alt.Y("porcentaje:Q", title="%"),
                color=alt.Color("resultado:N", legend=None),
                tooltip=["resultado", "porcentaje"],
            )
            .properties(title="Presupuesto alto: se queda vs se va")
        )

        col_left, col_right = st.columns(2)
        with col_left:
            st.altair_chart(pie_chart, width="stretch")
        with col_right:
            st.altair_chart(presupuesto_chart, width="stretch")

        if daily_df is None or daily_df.empty:
            st.info("No hay datos diarios disponibles para graficar.")
        else:
            daily_df = daily_df.sort_values("dia")
            monthly_df = (
                daily_df.assign(
                    mes=((pd.to_numeric(daily_df["dia"], errors="coerce") - 1) // 30 + 1).astype(int),
                )
                .groupby("mes", as_index=False)
                .agg(
                    rechazados_cierre=("rechazados_cierre", "sum"),
                    extra_reparacion=("extra_reparacion", "sum"),
                    cola_personas=("cola_personas", "mean"),
                    equipos_sistema=("equipos_sistema", "mean"),
                )
            )
            monthly_df["extra_reparacion_horas"] = monthly_df["extra_reparacion"] / 60
            monthly_df["mes_label"] = monthly_df["mes"].apply(lambda mes: f"Mes {mes}")

            rechazados_chart = (
                alt.Chart(monthly_df)
                .mark_bar()
                .encode(
                    x=alt.X("mes_label:N", title="Mes", sort=alt.SortField(field="mes", order="ascending")),
                    y=alt.Y("rechazados_cierre:Q", title="Clientes"),
                    tooltip=[
                        alt.Tooltip("mes_label:N", title="Mes"),
                        alt.Tooltip("rechazados_cierre:Q", title="Clientes"),
                    ],
                )
                .properties(title="Clientes no atendidos por cierre por mes")
            )

            extra_chart = (
                alt.Chart(monthly_df)
                .mark_bar()
                .encode(
                    x=alt.X("mes_label:N", title="Mes", sort=alt.SortField(field="mes", order="ascending")),
                    y=alt.Y("extra_reparacion_horas:Q", title="Horas"),
                    tooltip=[
                        alt.Tooltip("mes_label:N", title="Mes"),
                        alt.Tooltip("extra_reparacion_horas:Q", title="Horas", format=".2f"),
                    ],
                )
                .properties(title="Tiempo extra de reparación por mes")
            )

            cola_chart = (
                alt.Chart(monthly_df)
                .mark_line(point=True)
                .encode(
                    x=alt.X("mes_label:N", title="Mes", sort=alt.SortField(field="mes", order="ascending")),
                    y=alt.Y("cola_personas:Q", title="Personas"),
                    tooltip=[
                        alt.Tooltip("mes_label:N", title="Mes"),
                        alt.Tooltip("cola_personas:Q", title="Personas", format=".2f"),
                    ],
                )
                .properties(title="Cola de personas por mes")
            )

            equipos_chart = (
                alt.Chart(monthly_df)
                .mark_line(point=True)
                .encode(
                    x=alt.X("mes_label:N", title="Mes", sort=alt.SortField(field="mes", order="ascending")),
                    y=alt.Y("equipos_sistema:Q", title="Dispositivos"),
                    tooltip=[
                        alt.Tooltip("mes_label:N", title="Mes"),
                        alt.Tooltip("equipos_sistema:Q", title="Dispositivos", format=".2f"),
                    ],
                )
                .properties(title="Dispositivos en sistema por mes")
            )

            col_a, col_b = st.columns(2)
            with col_a:
                st.altair_chart(rechazados_chart, width="stretch")
            with col_b:
                st.altair_chart(extra_chart, width="stretch")

            col_c, col_d = st.columns(2)
            with col_c:
                st.altair_chart(cola_chart, width="stretch")
            with col_d:
                st.altair_chart(equipos_chart, width="stretch")
