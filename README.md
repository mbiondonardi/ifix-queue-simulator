# Simulador de Colas · i-Fix

Simulador interactivo de **eventos discretos** desarrollado en Python y Streamlit que modela la operación diaria de **i-Fix**, un taller de servicio técnico atendido por un único especialista bajo un esquema de **colas con prioridad e interrupción (*preemptive-resume*)**.

---

## Problema modelado

El taller **i-Fix** opera de **10:00 a 18:00 hs** (jornada de atención de 480 minutos por día) con un único técnico que cumple dos roles incompatibles en simultáneo: **recepción de clientes** en mostrador y **reparación de equipos** en el taller.

### Reglas de operación y prioridad

1. **Atención en recepción (Prioridad Alta · con interrupción):**
   - Cada vez que llega un cliente, si el técnico está **Libre**, lo atiende de inmediato para diagnosticar el equipo y emitir un presupuesto.
   - Si el técnico está **Reparando**, **interrumpe** la reparación actual, guarda el tiempo restante exacto y pasa a atender al cliente. Al vaciarse la cola de recepción, retoma la reparación interrumpida desde el punto donde la dejó.
   - Si ya está **Atendiendo** a otro cliente, el recién llegado ingresa a la cola FIFO de recepción.

2. **Decisión de presupuesto:**
   - Al finalizar la atención en recepción, existe una probabilidad configurable (por defecto `30%`) de que el presupuesto resulte elevado.
   - Ante un presupuesto elevado, el cliente puede rechazar el servicio y retirarse con su equipo (por defecto `50%` de rechazo). En caso contrario —o si el presupuesto no es elevado— el equipo ingresa a la cola FIFO de reparación.

3. **Reparación en taller (Prioridad Baja):**
   - El técnico solo repara equipos cuando no hay clientes siendo atendidos ni esperando en recepción.
   - Si hay una reparación pausada, siempre se reanuda antes de tomar un nuevo equipo de la cola.

4. **Política de cierre diario (18:00 hs):**
   - Al cumplirse los 480 minutos de apertura diaria se cierran las puertas y se detienen nuevas llegadas hasta la apertura del día siguiente (960 minutos después).
   - Los clientes que aún aguardaban en la **cola de recepción** se contabilizan como **rechazados por cierre** y deben retirarse.
   - El técnico continúa trabajando fuera de horario hasta completar la reparación en curso y todos los equipos pendientes en la cola de taller, registrándose ese tiempo como horas extra de reparación.

---

## Variables aleatorias y distribuciones

| Variable | Distribución | Parámetro por defecto | Método de generación |
| :--- | :--- | :--- | :--- |
| Tiempo entre llegadas de clientes | Exponencial negativa | Media = `45.0` min | Transformada inversa: $-\mu \cdot \ln(1 - RND)$ |
| Duración de atención / diagnóstico | Uniforme continua | `[10.0, 20.0]` min | $a + RND \cdot (b - a)$ |
| Tiempo de reparación en taller | Exponencial negativa | Media = `90.0` min | Transformada inversa: $-\mu \cdot \ln(1 - RND)$ |
| Presupuesto elevado | Bernoulli | `p = 0.30` | Comparación $RND \le p$ |
| Rechazo ante presupuesto elevado | Bernoulli | `p = 0.50` | Comparación por umbral de rechazo |

---

## Diagramas de estados del modelo

### Técnico / Encargado (Servidor)

```mermaid
stateDiagram-v2
    [*] --> Libre
    Libre --> Atendiendo : Llegada Cliente
    Libre --> Reparando : Equipo en cola (sin clientes)
    Atendiendo --> Atendiendo : Fin Atención [hay clientes en cola]
    Atendiendo --> Reparando : Fin Atención [cola clientes vacía ∧ reparación pausada o en cola]
    Atendiendo --> Libre : Fin Atención [sin clientes ni equipos]
    Reparando --> Atendiendo : Llegada Cliente [PRIORIDAD · pausa reparación]
    Reparando --> Reparando : Fin Reparación [hay más equipos en cola]
    Reparando --> Libre : Fin Reparación [cola reparaciones vacía]
```

### Equipo en taller

```mermaid
stateDiagram-v2
    [*] --> EnColaReparacion : Cliente acepta y deja equipo
    EnColaReparacion --> EnReparacion : Técnico libre sin clientes
    EnReparacion --> Interrumpido : Llegada Cliente [técnico pasa a recepción]
    Interrumpido --> EnReparacion : Fin Atención [cola clientes vacía · retoma tiempo restante]
    EnReparacion --> Reparado : Fin Reparación
    Reparado --> [*]
```

### Flujo de atención del cliente

```mermaid
flowchart LR
    A["Llegada de Cliente"] --> B{"Estado del técnico"}
    B -- "Libre / Reparando (interrumpe)" --> C["Atención en Recepción<br/>U(10, 20) min"]
    B -- "Atendiendo" --> D["Cola de Recepción"]
    D -- "Técnico disponible" --> C
    D -- "Cierre 18:00 hs" --> E["Rechazado por Cierre"]
    C --> F{"¿Presupuesto alto?<br/>(30%)"}
    F -- "No (70%)" --> G["Deja equipo en Taller"]
    F -- "Sí (30%)" --> H{"¿Rechaza presupuesto?<br/>(50%)"}
    H -- "No" --> G
    H -- "Sí" --> I["Se retira con equipo"]
```

---

## Parámetros configurables

Todos los parámetros del sistema son editables desde la pestaña **Parámetros**:

| Sección | Parámetro | Valor por defecto | Descripción |
| :--- | :--- | :---: | :--- |
| **Generales** | Tiempo a simular `X` | `10000.00` min | Horizonte máximo de reloj a simular |
| **Generales** | Iteraciones máximas `N` | `100000` | Límite máximo de eventos procesados (corta por `X` o `N`, lo que ocurra primero) |
| **Llegadas y Atención** | Media entre llegadas | `45.00` min | Media de la distribución exponencial de arribos |
| **Llegadas y Atención** | Mínimo / Máximo atención | `10.00` / `20.00` min | Cotas de la distribución uniforme de diagnóstico |
| **Reparación y Decisiones** | Media reparación | `90.00` min | Media de la distribución exponencial de reparación |
| **Reparación y Decisiones** | Prob. presupuesto alto | `0.30` | Probabilidad de emitir un presupuesto elevado |
| **Reparación y Decisiones** | Prob. rechazo si alto | `0.50` | Probabilidad de que el cliente rechace un presupuesto elevado |
| **Visualización** | Mostrar `i` iteraciones | `50` | Cantidad de filas visibles en la ventana del vector de estado |
| **Visualización** | A partir de hora `j` | `0.00` hs | Hora inicial (convertida a minutos de reloj) desde la cual capturar el vector |

---

## Métricas y visualizaciones

### Indicadores clave (KPIs)
- **Clientes rechazados por cierre (18:00):** total de clientes en espera de recepción al cerrarse el local.
- **% Tiempo en Recepción:** porcentaje del tiempo operativo dedicado a atender clientes.
- **% Tiempo en Reparación:** porcentaje del tiempo operativo dedicado a reparar dispositivos.
- **Permanencia promedio en taller (min):** tiempo medio transcurrido desde que el equipo ingresa al taller hasta que finaliza su reparación (espera + interrupciones + reparación).

### Vector de estado y exportación
- Tabla evento por evento con números aleatorios (`RND`), tiempos generados, agenda de próximos eventos, estado del servidor, longitudes de colas, acumuladores y columnas dinámicas por cada equipo activo en el sistema.
- Fila resumen fija al pie con el estado final de la simulación.
- Exportación directa a **Excel (`.xlsx`)** del vector de estado capturado.

### Gráficos interactivos (Altair)
- **Distribución de tiempos del servidor:** gráfico de dona (Reparación vs. Atención vs. Libre).
- **Presupuesto alto (se queda vs. se va):** proporción de aceptación y rechazo.
- **Series mensuales (bloques de 30 días):**
  - Clientes no atendidos por cierre por mes.
  - Horas extra de reparación posteriores al cierre por mes.
  - Promedio de personas en cola de recepción por mes.
  - Promedio de dispositivos activos en el sistema por mes.

---

## Estructura del proyecto

```text
ifix-queue-simulator/
├── .streamlit/
│   └── config.toml          # Tema oscuro y barra de herramientas minimalista
├── simulacion/
│   ├── __init__.py
│   ├── generadores.py       # Generadores de variables aleatorias (Exponencial y Uniforme)
│   ├── modelos.py           # Entidades del dominio: Cliente, Equipo y Encargado
│   └── motor.py             # Motor de eventos discretos, vector de estado y métricas
├── main.py                  # Interfaz web interactiva con Streamlit y Altair
├── requirements.txt         # Dependencias del proyecto
├── .gitignore
└── README.md
```

---

## Stack técnico

- **Python 3.11+**
- **Streamlit** — Interfaz web interactiva, formularios, tablas estilizadas y descarga de reportes
- **Pandas** — Construcción y transformación del vector de estado y agregaciones diarias/mensuales
- **Altair** — Visualizaciones estadísticas interactivas
- **OpenPyXL** — Exportación del vector de estado a formato `.xlsx`

---

## Ejecución local

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/<tu-usuario>/ifix-queue-simulator.git
   cd ifix-queue-simulator
   ```

2. **Crear y activar un entorno virtual:**
   ```bash
   python -m venv .venv
   # En Windows (PowerShell):
   .venv\Scripts\Activate.ps1
   # En macOS / Linux:
   source .venv/bin/activate
   ```

3. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Ejecutar la aplicación:**
   ```bash
   streamlit run main.py
   ```

La aplicación quedará disponible en `http://localhost:8501`.
