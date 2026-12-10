# Mapa de detenciones en Saltillo, 2020–2023

Mapa interactivo por colonia de las detenciones registradas por la policía municipal de Saltillo, Coahuila, según la colonia de residencia de la persona detenida (enero de 2020 a enero de 2023).

Permite:

- Elegir el indicador: tasa por 1,000 habitantes al año, número de detenciones o porcentaje que representa un motivo dentro de cada colonia.
- Filtrar por periodo (todo el periodo, 2020, 2021, 2022 o enero de 2023) y por motivo (10 grupos).
- Ver el ranking de las 15 colonias con valores más altos y buscar una colonia por nombre.
- Abrir la ficha de una colonia: población, grado de marginación, motivos, evolución anual y perfil (mujeres, menores, edad mediana, disposición al Juez Calificador, horario nocturno y reincidencia).

## Publicarlo con GitHub Pages

1. Sube el contenido de esta carpeta a la raíz de un repositorio nuevo.
2. En el repositorio ve a **Settings → Pages**, elige **Deploy from a branch**, rama `main` y carpeta `/ (root)`.
3. En uno o dos minutos el mapa queda en `https://<tu-usuario>.github.io/<nombre-del-repo>/`.

Para verlo en tu computadora no abras `index.html` con doble clic (el navegador bloquea la carga de datos). Desde esta carpeta ejecuta `python -m http.server` y abre `http://localhost:8000`.

## Archivos

| Archivo | Contenido |
| --- | --- |
| `index.html` | La página completa (Leaflet 1.9.4 desde cdnjs; mapa base de OpenStreetMap, con Esri como alternativa). |
| `data/colonias.json` | GeoJSON de 568 colonias de Saltillo (WGS84) con población, grado de marginación CONAPO 2020 y conteos agregados por año y grupo de motivo. |
| `data/resumen.json` | Totales municipales y tasa de empate de colonias. |
| `data/colonias_sin_empatar.csv` | Nombres de colonia capturados que no se pudieron ubicar en el catálogo, con su número de registros. |
| `scripts/preparar_datos.py` | Script que genera los archivos de `data/` a partir de la base unificada y del catálogo de colonias. |

### Campos de cada colonia (`properties`)

- `id`: nombre normalizado; `nombre`: nombre del catálogo; `pob`: población total; `gm`: grado de marginación 2020.
- `m`: detenciones por periodo (`2020`, `2021`, `2022`, `2023` = solo enero) y grupo, en este orden: faltas de orden público, petición familiar, alcohol/tóxicos en vía pública, riña, posesión de drogas, tránsito, lesiones y amenazas, robo y daños, violencia familiar, otros.
- `n`: total de registros; `muj`: mujeres; `men`: menores de 18 años; `ed`: edad mediana; `jc`: remitidos al Juez Calificador; `noc`/`hn`: detenciones entre 20:00 y 05:59 / con hora válida; `rep`/`idn`: registros de personas detenidas 2+ veces en toda la base / con nombre identificable.

## Fuente y advertencias

- **Fuente:** bases de detenidos proporcionadas por la comandancia de policía de Saltillo (2020–2023), unificadas y anonimizadas. Catálogo de colonias con población y grado de marginación CONAPO 2020 (polígonos en UTM 14N reproyectados a WGS84).
- **Periodo:** de febrero a diciembre de 2023 la base solo contiene motivo y disposición, por lo que el mapa llega a enero de 2023 (37 meses). Agosto y noviembre de 2020 están capturados solo hasta el día 22.
- **Colonia:** corresponde al domicilio del detenido, no necesariamente al lugar de la detención. El empate con el catálogo es por nombre normalizado más una lista de equivalencias revisada a mano (`ALIAS` en el script); ubica al 86 % de los registros con colonia.
- **Tasa:** se anualiza según los meses del periodo y se omite en colonias con menos de 500 habitantes. La población del catálogo está interpolada por polígono.
- **Motivos:** clasificados a partir del texto libre del registro mediante palabras clave.
- **Reincidencia:** estimada por nombre (con riesgo de homónimos y variantes de escritura).
- **Privacidad:** este repositorio solo contiene datos agregados por colonia. La base a nivel de registro no se publica: aun sin nombres, la combinación de colonia, edad, sexo, fecha y hora puede permitir identificar personas.

## Regenerar los datos

Requiere Python 3 con `pandas`, `openpyxl`, `shapely` y `pyproj`. Coloca la base unificada como `data/base.csv` y el libro de 2023 (hoja `Hoja 14`) como `data/2023.xlsx` en una carpeta de trabajo fuera del repositorio y ejecuta:

```bash
python scripts/preparar_datos.py ruta/al/repo/data
```

## Autoría

Mtro. Gonzalo Villanueva Ibarra. Elaborado con apoyo de Claude (Anthropic).
