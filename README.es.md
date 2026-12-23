# Balance: ¿cuánto dejo en cada tienda?

*[English](README.md) · Español · [Deutsch](README.de.md)*

**[Pruébalo](https://huggingface.co/spaces/JesusRLGonzalez/predix)** | **[App de ruta para el celular](https://jesusrlgonzalez.github.io/balance-route-orders/ruta/)** | **[Página del proyecto](https://jesusrlgonzalez.github.io/balance-route-orders/)**

**La pregunta.** Una tienda pide leche, pan y huevo cada lunes y jueves. ¿Cuánto pide?

**La respuesta: lo que la gente va a querer, no lo que se vendió la semana pasada.** En las tiendas de ejemplo, pedir con un pronóstico cuesta 46 % menos que la regla que ya usa el dueño. Las tiendas y sus cifras son **sintéticas**: sirven para enseñar el método, no son un resultado con un cliente.

## Cómo lo pensé

1. **Lo que parecía.** Bastaba con pedir lo que se vendió la semana pasada.
2. **Lo que me detuvo.** Si el pan se agota a mediodía, la venta registrada es menor que la demanda. La semana siguiente se pide menos, y se agota antes.
3. **Contra qué lo comparé.** Contra esa regla y contra la del dueño, que ya es razonable: surtir siempre hasta un mismo nivel.
4. **Lo que descarté.** Decir que el ahorro viene de mi forma de tratar los días agotados. Lo probé: aquí solo el 3 % de los días se agota algo, y un modelo que no los corrige ahorra lo mismo (21,401 contra 22,826 pesos de costo).
5. **Lo que haría.** Anotar en cada visita si el producto ya estaba agotado. Cuando eso pasa seguido, la corrección sí cambia el pedido: en la ruta de ejemplo, con 38 % de visitas agotadas, el error baja de 18 % a 10 %.

## ¿Y si solo pido lo de la semana pasada?

Con la misma demanda, de julio a diciembre:

| Regla | Costo de reponer mal (pesos) |
|---|---:|
| Lo vendido la semana pasada | 220,489 |
| Lo mismo, con el mejor margen para cada producto | 54,320 |
| La regla actual del dueño | 42,119 |
| Pedido con pronóstico | **22,826** |

La primera regla empieza vendiendo 97 % de lo que la gente quería y termina el año en 63 %. En la demo, pestaña «Política de inventario», puedes mover el margen y ver la caída semana por semana. La cifra del pronóstico cambia unos 60 pesos según la versión de las librerías.

![Lo que la gente quería, lo vendido con pronóstico y lo vendido pidiendo lo de la semana pasada](reports/figures/semana_pasada.png)

## Qué haría falta en tu empresa

| Necesitas | Detalle |
|---|---|
| Visitas | Fecha, tienda, producto, piezas dejadas y piezas caducadas recogidas |
| Una marca | Si el producto estaba agotado al llegar. Es el dato que casi nadie anota |
| Una persona | Quien decide el pedido y puede probarlo en la mitad de las tiendas |

**¿Esto te pasa en tu trabajo?** [Escríbeme](https://jesusrlgonzalez.github.io/landing/productos/).

> **Procedencia.** Versión 2 de un proyecto propio iniciado en octubre de 2026, que antes se llamaba «Predix». El historial conserva las fechas originales; se unificaron los datos del autor.

---

# Detalle técnico

Python (pandas, statsmodels, SciPy) · binomial negativa censurada · simulación de inventario · Streamlit

> **Datos sintéticos.** Tres tiendas ficticias, cinco productos básicos, 2024–2025. `predix/generate.py` simula la demanda (día de la semana, quincena, diciembre, precio y crecimiento) y la operación con la regla de pedido actual del dueño, incluidas caducidad y faltantes. Las cifras no corresponden a ningún negocio real.

## Resumen ejecutivo

**Con la regla actual ("surtir hasta X piezas lunes y jueves"), en 6 de cada 10 lunes cada tienda se queda sin leche, pan o huevo antes de cerrar, y al mismo tiempo tira el 3 % del pan. Un pedido calculado con el pronóstico de demanda reduce 46 % el costo de reponer mal y libera 30 % del capital en inventario.**

| Indicador, julio a diciembre 2025 (simulación con la misma demanda) | Regla actual | Propuesta | Cambio |
|---|---|---|---|
| Unidades que se dejaron de vender | 2,195 | 831 | −62 % |
| Días con faltante (tienda × producto) | 104 | 74 | −29 % |
| Merma (MXN a costo) | 17,109 | 8,171 | −52 % |
| Inventario promedio (MXN a costo) | 49,756 | 34,959 | −30 % |
| **Costo de reponer mal** (margen perdido + merma + costo de inventario) | **42,119** | **22,826** | **−46 %** |

Incertidumbre: remuestreando las 27 semanas del periodo de evaluación (bootstrap, 2,000 repeticiones) la reducción va de **32 % a 58 %** (intervalo de 95 %), o de 12,300 a 26,800 MXN ahorrados en los seis meses. El intervalo refleja la variación semanal de la demanda, no la incertidumbre de los parámetros del modelo.

![Ventas registradas frente a demanda estimada](reports/figures/ventas_vs_demanda.png)

## Qué hace diferente este análisis

1. **Trata los faltantes como censura.** Un día agotado no dice "la demanda fue 40", sino "la demanda fue *al menos* 40". El modelo de demanda (binomial negativa) usa P(D ≥ venta) en esos días, una verosimilitud censurada al estilo Tobit para conteos. Como los datos son simulados se puede medir el sesgo de cada método:

   | Efecto | Valor real | Ventas como demanda | Excluyendo días agotados | **Censurado** |
   |---|---|---|---|---|
   | Sábado vs. lunes | 1.42 | 1.57 | 1.46 | **1.41** |
   | Elasticidad precio del huevo | −0.60 | −0.50 | −0.60 | **−0.60** |
   | Diciembre | 1.12 | 1.10 | 1.11 | **1.12** |

2. **Valida fuera de muestra.** Entrena con enero 2024 a junio 2025 y evalúa julio a diciembre 2025:

   | Pronóstico diario | WAPE | Sesgo |
   |---|---|---|
   | Mismo día de la semana pasada | 31.7 % | −0.7 % |
   | Promedio de 4 semanas | 25.4 % | −1.6 % |
   | Binomial negativa (ventas como demanda) | 22.3 % | −2.3 % |
   | **Binomial negativa censurada** | **22.1 %** | **−0.3 %** |

   Las ventas perdidas estimadas quedan a 6 % de las reales, que solo se conocen porque los datos son simulados.

3. **No usa un nivel de servicio único.** El nivel objetivo de cada pedido es la demanda pronosticada hasta la siguiente entrega más un colchón calculado con la varianza del modelo. El nivel de servicio de cada producto se elige por simulación (es el problema del *newsvendor*):
   - pan, que caduca en 5 días: ≈ 70 %;
   - leche: 90–95 %;
   - huevo, arroz y aceite: 98 %.

<p>
  <img src="reports/figures/utilidad_por_nivel_de_servicio.png" width="49%" alt="Utilidad según el nivel de servicio">
  <img src="reports/figures/pronostico_leche_tienda_c.png" width="49%" alt="Pronóstico con intervalo de 80 %">
</p>

![Comparación de políticas](reports/figures/comparacion_politicas.png)

El análisis completo está en [`notebooks/analisis_predix.ipynb`](notebooks/analisis_predix.ipynb).

## Aplicación de pedido por ruta (MVP)

**[Abrir la aplicación](https://jesusrlgonzalez.github.io/balance-route-orders/ruta/)** · funciona sin señal después de la primera visita · los datos se quedan en el dispositivo

Para distribuidores y preventa que definen el pedido de cada tienda. Sube el historial de visitas (CSV: fecha, tienda, producto, piezas dejadas, caducadas recogidas y si estaba agotado al llegar) y obtén:

1. **Una hoja de carga** para la siguiente visita, con las devoluciones y ventas perdidas que espera el modelo con el pedido sugerido contra la regla actual.
2. **Una pantalla por tienda en el celular**: piezas a dejar por producto, la marca «agotado al llegar» con un toque y un contador de caducadas recogidas. Al marcar un agotado la sugerencia se actualiza en el momento, porque un intervalo agotado solo dice que la demanda fue *al menos* lo que se dejó.
3. **Un cierre de ruta** que exporta lo registrado en el mismo formato del historial, para que la próxima semana use las marcas de hoy, y un **piloto con grupo de control** opcional (la mitad de las tiendas, al azar, conserva la regla actual).

Cómo decide: venta entre visitas = piezas dejadas − caducadas recogidas; los intervalos agotados son observaciones censuradas de una demanda binomial negativa por tienda y producto, con más peso a las semanas recientes y una dispersión por producto estimada con la verosimilitud censurada. El pedido es la menor cantidad que alcanza hasta la siguiente visita con la probabilidad elegida (70 % por omisión), o la razón crítica margen contra devolución si es mayor.

En la ruta simulada incluida (23 tiendas, 5 productos, 12 semanas de visitas lunes y jueves, 38 % de intervalos agotados), la estimación censurada baja el error de la demanda de 18 % a 10 %, y el modelo espera 27 % menos devoluciones con las mismas ventas perdidas (costo de reabastecer mal: 7,231 contra 9,655 MXN por día de visita). Protocolo de piloto: [`docs/MVP_PILOTO.md`](docs/MVP_PILOTO.md). Diseño: archivo de Figma «Predix · MVP 3», dirección B «Señal de campo» (negro, blanco y un solo amarillo de señal, pensada para leerse a pleno sol).

## Tablero

`streamlit_app.py` tiene cuatro pestañas:
- **Pedido sugerido:** para cada día de pedido, inventario al cierre, demanda esperada hasta la siguiente entrega, nivel objetivo y pedido sugerido frente al de la regla actual. Se descarga en CSV.
- **Pronóstico:** a 14 días con intervalo de 80 %, por tienda y producto.
- **Patrones:** día de la semana, quincena y todos los efectos del modelo.
- **Política de inventario:** simulación de las dos reglas, con un control para cambiar el nivel de servicio de cada producto, y la comparación con pedir lo de la semana pasada.

## Cómo ejecutarlo

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows · en macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

python -m predix.generate          # opcional: regenera data/ (semilla fija)
pytest                             # 19 pruebas: datos, modelo, inventario y semana pasada
streamlit run streamlit_app.py
jupyter lab notebooks/analisis_predix.ipynb
```

## Estructura

```
├── predix/
│   ├── config.py      # tiendas, productos, calendario y supuestos
│   ├── generate.py    # demanda simulada + inventario FIFO con caducidad
│   ├── model.py       # binomial negativa censurada, pronóstico y métodos de referencia
│   ├── inventory.py   # regla actual, nivel objetivo dinámico, simulación y ajuste del nivel de servicio
│   ├── semana_pasada.py  # la regla «lo de la semana pasada», simulada con sus propias ventas
│   └── plots.py
├── data/              # ventas_diarias.csv (10,965 filas) y catalogo.csv
├── notebooks/
├── reports/figures/
├── tests/
└── streamlit_app.py
```

`ventas_diarias.csv` tiene una fila por tienda, producto y día:
- `precio_mxn`
- `inventario_inicial`, después de recibir y retirar lo caducado
- `recibido`
- `merma`
- `ventas`
- `inventario_final`: si es 0, el producto se agotó y la venta es un mínimo de la demanda
- `pedido`, que llega al día siguiente

## Supuestos y limitaciones

- **Pedidos y entregas:** se pide los lunes y jueves y se recibe al día siguiente; el costo de mantener inventario es 25 % anual.
- **Ventas perdidas:** se asume que se pierden, sin que el cliente sustituya por otra marca. Si sustituye, el beneficio real es menor.
- **Alcance:** una tienda real tiene cientos de productos y promociones cruzadas. El método escala, pero los parámetros deben estimarse con datos propios.
- **Datos que conviene empezar a registrar:** la hora en que se agota cada producto. Con ese dato la demanda censurada se estima todavía mejor.

---

**Jesús R. L. González**: Analista y Científico de Datos · Operaciones y Calidad · [LinkedIn](https://www.linkedin.com/in/jesus-r-l-gonzalez)

## Aptitudes demostradas

| Aptitud | Evidencia |
|---|---|
| Experiment design (A/B pilot) / Diseño de experimentos | `site/ruta/model.js` (`pilotGroup`: tiendas piloto y control), `site/ruta/app.js` |
| Operations research (newsvendor) / Investigación de operaciones | `predix/inventory.py` |
| Monte Carlo simulation / Simulación de Monte Carlo | `predix/inventory.py`, `predix/plots.py` |
| Demand forecasting / Previsión de la demanda | `predix/model.py` (binomial negativa censurada) |
| Inventory management, JavaScript / Gestión de inventarios | `predix/inventory.py`, `site/ruta/` |
| Data visualization, Git, CI, testing / Visualización de datos, Git, integración continua, pruebas | `streamlit_app.py`, `.github/workflows/`, `tests/` |

