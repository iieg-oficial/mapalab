# Changelog — línea 2.x

Todos los cambios notables del proyecto se documentan en este archivo. La historia `0.x` y `1.x`
está en [`changelog/v1.md`](changelog/v1.md).

El formato esta basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/),
y este proyecto se adhiere a [Versionado Semantico](https://semver.org/lang/es/).

## [2.13.5] - 2026-12-18

En `production` salió como 2.12.21 (hotfix #291).

### Corregido

- Imagen base `nginx` 1.30.6-alpine → 1.30.9-alpine: CVEs CRITICAL de nginx y HIGH de libxml2, libxslt y OpenSSL (Trivy).
- `dhi.io/nginx` 1.31.9 → 1.31.11-alpine3.24: CVE-2026-107494 (OpenSSL, HIGH).

## [2.13.4] - 2026-12-14

En `production` salió como 2.12.20 (hotfix #286).

### Corregido

- CVEs HIGH de Trivy en el frontend: `react-router` 8.3.0 → 8.5.3, `vite` 8.2.0 → 8.2.4, `dompurify` → 3.5.x, `nanoid` → 3.3.x y `source-map-js` → 1.2.x.
- CVEs del demo de video (`demo/video`): `cross-spawn` → 7.1.x y `ws` → 8.23.0 por override (lo fija `@remotion/renderer`).
- `vite` 8.2.4 → 8.2.6 en el frontend y 8.2.0 → 8.2.6 en el widget: CVE-2026-140097 (CRITICAL), ejecución remota de código en el dev server expuesto con `--host`. Trivy no lo detecta porque el aviso solo vive en el repo de vite.

## [2.13.3] - 2026-12-08

En `production` salió como 2.12.19 (hotfix #281).

### Corregido

- La selección por municipio dice AMG (Área Metropolitana de Guadalajara) en lugar de ZMG, como
  el documento de la fuente.

## [2.13.2] - 2026-12-08

En `production` salió como 2.12.18 (hotfix #278).

### Cambiado

- El botón de la vista por municipio va en naranja también sin selección: relleno `#FFF2E5`,
  contorno y texto `#FF8300`.

### Corregido

- La búsqueda del backend (`GET /layers/search`) y las del MCP (`search_layers`, por tema) omiten
  las capas ocultas en el menú y todo lo que cuelga de ellas.

## [2.13.1] - 2026-12-07

En `production` salió como 2.12.16 (hotfix #272) y 2.12.17 (#275); abajo 2.12.16 ya era el arreglo del CI.

### Agregado

- El buscador devuelve también temas, categorías, grupos y etiquetas como resultado propio: la fila
  muestra la ruta y cuántas capas tiene, y al desplegarla se activan sus capas desde ahí.
- La nota al pie de las estadísticas («* …») aparece también en las estadísticas del panel de capas
  activas y en el panel desmontable, como en el modal de detalle.

### Cambiado

- Con un municipio, región o la ZMG seleccionados, el botón de la vista por municipio se pinta en
  naranja: relleno `#FFF2E5`, contorno y texto `#FF8300`.

## [2.13.0] - 2026-12-04

### Agregado

- MCP lite en `/mapalab/mcp-lite` para modelos chicos self-host: cinco tools (`buscar_capas`,
  `municipio`, `cifras`, `crear_mapa`, `comparar`) con descripciones de una frase y respuestas
  recortadas, ~2.2 k caracteres contra ~19 k del MCP completo. Usa las mismas funciones que
  `/mapalab/mcp`, que no cambia.

## [2.12.16] - 2026-12-04

### Corregido

- CI corre en todos los PR, también en los que no cambian archivos (bajadas de `production` a
  `staging` y `develop` con solo commits de merge): sin `paths-ignore`, `alcance` decide y
  `test / test` reporta aunque se salte, y el PR ya no queda bloqueado.

## [2.12.15] - 2026-12-04

### Corregido

- La telemetría del buscador registra también las búsquedas sin resultados: `layer_search` lleva
  `results` con el número de capas encontradas, para medir qué busca la gente y no encuentra.

## [2.12.14] - 2026-12-03

### Cambiado

- Con el sider contraído el buscador vuelve a ser el icono «Buscador» dentro del contenedor gris; al
  expandir se convierte en el input.

## [2.12.13] - 2026-12-03

### Cambiado

- La lupa del buscador también se pone morada cuando el input tiene el foco.

## [2.12.12] - 2026-12-03

### Cambiado

- El icono del buscador vuelve a la lupa simple: gris y morado solo con el input seleccionado.

## [2.12.11] - 2026-12-03

### Cambiado

- El icono del buscador es el de los temas: gris con detalle y morado solo con el input seleccionado.

## [2.12.10] - 2026-12-03

### Cambiado

- El buscador de capas vive dentro del sider, debajo del logo; el subpanel aparece solo con resultados.
  Con el sider contraído queda el icono suelto; al expandirlo el input toma el foco. Atajos Ctrl+K y /.
- La búsqueda encuentra capas por su tema, subtema y grupo, por plurales y por frases escritas con `_`;
  ordena primero por cuántas palabras coinciden. El catálogo ignora acentos.
- El botón para quitar todos los municipios del selector es una X como la de cada municipio, y el segmento
  tiene más aire.
- En la opción ZMG, «6 municipios más» muestra sus nombres en un tooltip y la fuente del IIEG pasa a un
  enlace debajo, «¿Por qué son 10 municipios?».

## [2.12.9] - 2026-12-03

### Agregado

- Con dos o más municipios elegidos a mano, un botón junto a «Municipios» en el selector los quita todos.
- La opción ZMG enlaza la fuente del IIEG (Análisis General del Área Metropolitana de Guadalajara 2020)
  que sostiene los diez municipios.
- El tooltip de la píldora flotante, del botón del panel de descargas y del selector de municipios de la
  gráfica lista los nombres cuando hay varios elegidos.

### Cambiado

- La selección múltiple se rotula «N municipios» en lugar de «Municipios».
- El título de la pestaña ZMG pasa a «Vista metropolitana».

### Corregido

- Los títulos del selector de municipios ya no saltan de línea.
- El enlace del metadato ya no duplica `metadata/txt/` ni `metadata/xlsx/` cuando mariachi guarda la ruta
  completa del objeto; 58 enlaces de producción daban 404 (mortalidades, localidades indígenas y otras).

## [2.12.8] - 2026-12-03

### Corregido

- Una capa vectorial nunca filtra por `TIME`, aunque tenga `time_enabled`. El visor mandaba el filtro
  de fecha como `TIME=<expresión CQL>` y GeoServer respondía `Invalid date`: en producción, mortalidad
  adulta y participación ciudadana tenían la casilla encendida y el periodo no cambiaba el mapa.
  `timeEnabled` sale apagado en el árbol para `point`, `line` y `polygon`; los rásters y las capas sin
  clasificar lo conservan. El caché del árbol sube a esquema 7 y se reconstruye solo.

## [2.12.7] - 2026-12-02

### Corregido

- `refresh_layer_periodicity()` ya no borra las filas de periodicidad de esquemas que no existen en dataengine. Las escribe el job nocturno de dataengine desde otras bases (`mapalab_vmats`); antes, `POST /periodicity/refresh` las borraba hasta la siguiente corrida.

## [2.12.6] - 2026-12-02

### Corregido

- **Insignia de capa de polígonos.** El triángulo naranja se leía como una señal de advertencia junto al nombre de la capa. Ahora es un pentágono irregular con el mismo trazo, vértices y relleno que las insignias de puntos, líneas y ráster.

## [2.12.5] - 2026-12-02

### Corregido

- **Fechas de los mapas compartidos.** Un compartido guardaba el filtro de fecha con la columna `fecha` y producción la renombró a `fecha_periodo_seleccion`: GeoServer respondía error y la capa no se pintaba. Al abrir el compartido, el filtro se reescribe con la columna vigente de la capa.
- **Capas compartidas sin fecha.** Una capa con fecha por defecto que se compartía sin filtro de fecha se quedaba en `1=0` y nunca se pintaba. Ahora toma su fecha por defecto, igual que al abrirla desde la URL.

## [2.12.4] - 2026-12-01

### Corregido

- **Columna de municipio por contrato.** Producción renombró la clave de municipio a `cvegeo_municipio` (contrato del ETL, como `fecha_periodo_seleccion`) y 72 capas filtraban por una columna que ya no existe: la capa salía en blanco con municipio en el visor, el MCP y el complemento. El árbol de capas ahora lee las columnas reales (`pg_attribute`): respeta el `municipio_field` configurado si existe y, si no, usa `cvegeo_municipio` como clave. Aplica también al árbol privado; el esquema del caché sube a 6 para reconstruirlo tras el deploy.

## [2.12.3] - 2026-12-01

### Corregido

- **La selección de municipio sale de BETA.** El botón del selector, la restauración desde `?municipios=` y los mapas compartidos con municipios ya no dependen de `VITE_APP_ENV`: se ven en cualquier entorno, sin la insignia BETA. El hexbin sigue en BETA.

## [2.12.2] - 2026-12-01

### Agregado

- Selección de varios municipios en la pestaña Municipios del selector, como ya permitían la URL y el MCP.
- MCP: `municipios` con `bbox=true` devuelve la caja de cada municipio, y `group_by` por municipio trae clave y nombre.
- MCP: `layer_table` y `layer_stats` aceptan `municipios` (lista); `describe_layer` expone `municipioFieldType`.

### Corregido

- El filtro WMS al actualizar usa `buildLayerCqlSegment`: la capa temporal suelta y el `1=0` de `defaultDate` ya no se pierden.
- La ZMG incluye Acatlán de Juárez (14002): diez municipios.
- «Buscar» del selector funciona; el error de carga ya no muestra además «Sin coincidencias», y mientras baja la lista se ve un indicador de carga.
- La ZMG o una selección múltiple restauradas desde la URL se marcan y se pueden quitar.
- La lista de municipios ya no se pide al abrir el visor; se carga al entrar al modo, al abrir el panel o la tabla de atributos.
- El encuadre funciona aunque a una clave le falte geometría.
- Si la lista falla, el chip de municipio lo avisa en lugar de vaciar la capa en silencio.
- `/municipios/geometries` calcula `ST_Union` una sola vez; las descripciones usan la clave de 5 dígitos y el refresco de las 06:00.
- MCP: acepta claves cortas (`39`, `039`) y enteros; las capas sin campo de municipio se filtran por BBOX como en el visor.
- MCP: `create_map` y `create_swipe` informan `capas_sin_municipio`, y el encuadre avisa cuando cae a Jalisco.

## [2.12.1] - 2026-11-23

### Cambiado

- Imágenes base a Python 3.15 y Node 26. `asyncpg` 0.32.0 y `pydantic` 2.14.4, las primeras con ruedas para 3.15.
- Proxy del socket de Docker en `dhi.io/nginx:1.31.9-alpine3.24`, la imagen hardened de mainline, en lugar de `nginx:1.30.6-alpine`.

## [2.12.0] - 2026-11-20

### Cambiado

- **Barra divisora y estadísticas salen de preliberación.** Ya no dependen de `VITE_APP_ENV=pre`: se ven en cualquier entorno, sin la insignia BETA, y el MCP registra `create_swipe` y el parámetro `estadisticas` siempre. Se van `isLiberada`, `useIsLiberada` y `PRELIBERADAS` del frontend y `liberada` del MCP; `pre` queda igual que `prod`.

## [2.11.4] - 2026-11-20

### Agregado

- **Foco directo en el buscador.** Al abrir «Buscador» el cursor queda en el campo de texto, y `Ctrl+K` (`⌘K` en Mac) lo abre o lo enfoca desde cualquier parte del visor.

### Corregido

- **El buscador ya no encuentra capas ocultas en el menú.** Las capas, subtemas y temas con «Oculta en menú» quedan fuera del índice de búsqueda, igual que del menú.

## [2.11.3] - 2026-11-18

### Corregido

- **Enlace a la licencia IIEG 2026.** El PDF de `iieg.gob.mx/ns/wp-content` ya no existe; apunta a la declaración de abril de 2026 en el acervo del portal. `MapAttribution` usa ahora la misma constante `LICENCIA_URL` que el tooltip y la descarga.

## [2.11.2] - 2026-11-17

### Corregido

- **Imágenes sin HIGH de Trivy.** El backend y el MCP hacen `apt-get upgrade` al construir (`zlib1g` deb13u1) y el nginx `apk upgrade` (`libxslt`).

## [2.11.1] - 2026-11-11

### Corregido

- **El selector de fechas embebido muestra los meses.** En capas con fechas por día, un filtro que llegaba de fuera
  (fecha por defecto, loop o URL) dejaba la vista en el nivel de días y solo aparecían el año y «regresar». Ahora se
  queda en los meses del año.
- **La columna de fecha se ve al publicar.** `POST /layers/refresh-cache`, que mariachi llama al aprobar o editar capas,
  recalcula `public.layer_periodicity` en segundo plano. Antes el visor seguía filtrando con `fecha` hasta el cron de
  las 03:00.

### Cambiado

- **`fecha_periodo_seleccion` es la columna de fecha por contrato.** La función de periodicidad la toma antes que
  `fecha` cuando es de tipo fecha; la columna configurada en mariachi y el comentario `mapalab:fecha` siguen ganando.

## [2.11.0] - 2026-11-10

### Agregado

- **El panel de estadísticas viaja en el compartido.** El enlace guarda `estadisticas: {capa, modo?, comparados?}` y al
  abrirlo el panel se abre con esa capa, en el modo y con los municipios comparados. El backend valida el bloque.
- **MCP: grupo de municipios y estadísticas.** `create_map` y `create_swipe` aceptan `municipios` (lista de nombres o
  claves, filtrada con `IN`) en lugar de `municipio`, y `estadisticas=true` para abrir el panel con la capa de
  `selected`, la primera o la del lado A. `estadisticas` solo se registra donde la herramienta está liberada (`pre`, dev y
  beta).

## [2.10.0] - 2026-11-09

### Agregado

- **Promedio por lado de la barra.** El ranking agrupa también los slots `avg` y devuelve `pesos` (registros por
  municipio); cada lado calcula Σ(promedio × peso) / Σpeso, exacto para cualquier promedio. Sale en el detalle de la
  pastilla y en el modo ranking.
- **Una capa distinta en cada lado.** Si la capa del panel está en un solo lado, se busca en el otro la primera capa
  visible con estadísticas (`useCapaOtroLado`). Cada lado reparte su propia capa con su fecha y el panel las muestra en
  columnas, sin Δ. Tocar la fecha de la otra capa abre su selector.

### Cambiado

- `@fecha` toma la columna de `public.layer_periodicity.date_column` (o `layers.date_column` si la capa la declara),
  la misma que usa el visor para filtrar: config, comentario `mapalab:fecha` y luego el nombre `fecha`. Un cambio de
  nombre en el contrato ya no toca las `stats_config`.

## [2.9.1] - 2026-11-09

### Cambiado

- **Encabezado del panel de estadísticas en dos filas.** Arriba ícono, título, minimizar y la X estándar; abajo la pastilla
  de lado (cuando la capa está en uno solo), la del ámbito y los modos. Los botones pasan a 32 px.
- **Panel de fechas del swipe bajo su pastilla.** Se ancla a la pastilla de A o B y se ajusta a la pantalla; en móvil va a
  lo ancho. Las fechas de la tabla A | B del panel también lo abren.
- **Capas comparadas se abre donde vive el panel de estadísticas**, abajo al centro, en vez de a un costado de la barra.
- La X de los paneles de capas y de fechas queda centrada verticalmente.

### Corregido

- La columna Δ ya no aparece cuando A y B tienen la misma fecha.
- Las columnas de comparar municipios crecen con la cifra más larga (`minmax(78px, max-content)`) en vez de desbordarse.

## [2.9.0] - 2026-11-09

### Agregado

- **Cifras por lado de la barra divisora.** Con la capa en los dos lados y el panel de estadísticas abierto, cada lado
  suma los municipios que le quedan, con su fecha, en una pastilla junto al nodo. Un municipio cortado cuenta completo
  del lado con más área y se dibuja rayado del color de su lado. Se recalcula en vivo al arrastrar (~2 ms con las
  siluetas) y solo reparte indicadores sumables. Hover muestra el principal y clic, todos; en móvil el detalle se abre
  dentro del panel.
- **Controles del swipe en el nodo.** Capas comparadas, orientación y cerrar pasan a botones bajo el nodo; la X aparece
  con hover. Las fechas de A y B van junto al nodo. En móvil, fechas y capas abren como hoja inferior.
- `LottieSpinner` acepta `color`; el nodo muestra la carga en blanco mientras se calculan las cifras.
- `data-pila-inferior` y `avisarLayout`: el panel abierto se acomoda sobre el dock de pastillas y lo marcado.

### Cambiado

- El panel de estadísticas lleva el ícono y el título del panel del swipe (`PanelHeader grande`), el ámbito en
  pastilla y A · fecha y B · fecha en una sola fila. En móvil el encabezado va en dos filas.
- Minimizar el panel ya no quita las cifras ni el rayado de la barra.
- El scroll horizontal es solo de la tabla; el panel crece hasta 80 % de la altura.

### Eliminado

- La pastilla de controles del swipe al pie del mapa y su aviso «Barra de acciones».

## [2.8.0] - 2026-11-09

### Agregado

- **Estadísticas en la barra divisora.** Si la capa está en los dos lados, el resumen del panel muestra A | B | Δ
  con la fecha de cada lado (`ResumenLados`); si está en uno, el panel sigue a ese lado. Comparar, ranking y crear
  trabajan sobre el lado activo. Fuera del comparador el panel manda la fecha del mapa.
- **Token `@fecha` en `stats_config`.** Se liga a `layers.date_column` (`fecha` por defecto) igual que `@municipio`.
  Sin fecha en la petición se usa el `default_date` de la capa, así que la numeralia no suma todos los periodos. El
  constructor agrega el filtro solo cuando la capa lo usa.

### Cambiado

- Las capas cuya configuración no usa fecha descartan `fecha_inicio`/`fecha_fin`: sus números no cambiaban y el
  ámbito decía un periodo que no se calculó.

### Corregido

- El constructor rechazaba seis condiciones: el filtro de municipio contaba contra el tope del motor. El usuario
  conserva seis y el motor deja lugar para los filtros fijos.

## [2.7.0] - 2026-11-09

### Agregado

- **Panel de estadísticas preliberado.** `estadisticas` entra a `PRELIBERADAS`: en `pre` se encienden el panel y el
  botón que desacopla las estadísticas desde el detalle de capa, sin la etiqueta BETA. Producción no cambia.

## [2.6.0] - 2026-11-05

### Agregado

- **Entorno `pre` (preproducción).** `VITE_APP_ENV=pre` se ve como producción más las funciones que ya van a
  salir, listadas en `PRELIBERADAS` del visor y del MCP. La primera es la barra divisora: el menú de
  herramientas, los enlaces compartidos del comparador y `create_swipe` del MCP (sin `vista_3d`) se encienden en
  `pre`. Fuera de `dev`/`beta` las herramientas ya no llevan la etiqueta BETA. Producción no cambia.

### Cambiado

- **Nodo nuevo de la barra divisora.** Contenedor `#FF8300` de 82 × 68 (68 × 82 en horizontal), radio de 18 px y
  sombra `0 3px 6px #00000026`, con los iconos del comparador embebidos en `SwipeBar/IconoComparador.jsx`. En
  reposo lleva A|B dentro y flechas afuera; en hover, flechas dentro y A y B a los lados. Los dos estados comparten
  lienzo, marco y línea, así que no cambian de tamaño. La línea pasa de 2 a 6 px.
- **Los lados del comparador vuelven a A y B** (`slotLabel`): handle, fechas, panel de capas, periodicidad e imagen
  descargada.

### Corregido

- **Fuentes con varios enlaces.** El detalle de capa separa los enlaces aunque vengan unidos por espacio, coma o
  punto y coma, y cada uno lleva su nombre: el de su posición si la etiqueta trae tantos como enlaces, o la
  etiqueta numerada.

### Eliminado

- Iconos `swipe_handle_chevrons_h` y `swipe_handle_chevrons_v` de `Icon.jsx`.

## [2.5.0] - 2026-10-30

### Agregado

- **Alias de valores en la tarjetita.** Los renglones, las cifras y las etiquetas aceptan `valueMap` para
  mostrar un texto en lugar del valor exacto, por ejemplo `0` como «Sin registros». El alias no pasa por el
  formato de números. `infoboxPlan.js` se sincroniza con mariachi.

## [2.4.1] - 2026-10-27

### Corregido

- **Clientes `unknown` en la telemetría del MCP.** Con `stateless_http` solo el `initialize` trae
  `clientInfo`, así que `tools/call`, `tools/list` y las notificaciones salían sin cliente. Sin
  `clientInfo`, `client_name` toma el producto del `User-Agent` con prefijo (`ua:python-httpx`,
  `ua:Claude-User`), sin versión ni el resto de la cadena; uno que no empiece con letras, números, `.`,
  `_` o `-` queda nulo.

## [2.4.0] - 2026-10-27

### Agregado

- **Errores de tool del MCP en el log.** Cada error de dominio deja una línea `mcp.tool_error tool=<tool>
  origen=<archivo>:<línea>` con el punto que lo lanzó. No lleva el mensaje: repite lo que mandó el cliente y
  la telemetría promete no guardar argumentos.
- **Página del conector de IA** en `/conector`: la URL del MCP con botón para copiarla, cómo conectarlo
  desde Claude, Claude Code u otro cliente, las seis herramientas de producción, preguntas de ejemplo y qué
  datos se guardan. Es la documentación pública que pide el Connectors Directory. El footer de la portada
  pasa a `components/Footer.jsx` y su configuración a `constants/footerConfig.js` para compartirlo
- El proxy de capas privadas (`/api/privado`) puede autenticarse ante GeoServer con un token de servicio de minerva (`client_credentials`) en vez de usuario y contraseña: `GEOSERVER_AUTH_MODE=minerva` y `GEOSERVER_MINERVA_AUDIENCE=sextante`. Usa `MINERVA_ISSUER_URL`, `MINERVA_CLIENT_ID` y `MINERVA_CLIENT_SECRET`; renueva el token antes de que venza y reintenta una vez ante 401. La cuenta de servicio de mapalab solo necesita el rol que GeoServer traduce a `MAPALAB_PRIVADA`. **Las dos variables son obligatorias en el compose**: cada `.env` tiene que declarar `GEOSERVER_AUTH_MODE` (`basic` para seguir como antes) y `GEOSERVER_MINERVA_AUDIENCE`.
- **Capas no consultables.** El clic y la selección por polígono omiten las capas con
  `wmsConfig.queryable === false`, y una de ellas ya no descarta las de `general`. Se configura en
  mariachi.
- **Tema de Día de Muertos.** Si un evento vigente trae `decoracion: 'dia-de-muertos'` (mariachi 2.151.0),
  el borde del sider muestra un pan de muerto que enciende el tema; arranca apagado en cada visita y el
  aviso «¡Día de Muertos!» sale una vez por visitante. Encendido, el pan lleva una mordida y aparecen:
  una lluvia lenta de cempasúchil que se acumula en el borde inferior (doce flores como tope, la más vieja
  se desvanece), macetas de barro detrás del logo del IIEG, a todo lo ancho del sider y sin hacerlo
  crecer, una de maravillas y las demás de cempasúchil, cuyas flores se tumban con un clic (el «Acerca
  de» del logo pasa a un «>» gris en el borde mientras el tema está encendido), y papel picado bajo
  Capas activas, en cordel o en pila si el panel está contraído, que se agita con el
  hover. Sobre «Contribuciones ©», en escritorio, una ofrenda chica: cirios y veladoras encendidos,
  pan de muerto, un cafecito con vapor, mazapán, cocada, dulce de calabaza y una mandarina.
  Los estilos del tema salen de `index.css` a `DiaDeMuertos/muertos.css`.
  Mientras el tema está encendido el mapa base pasa a CARTO oscuro (`oscuro`, fuera de la lista de
  mapas base) y al apagarlo vuelve al que había; si el visitante elige otro, se respeta. Mientras está
  desplegado, «Carto Dark» aparece marcado en «Mapas base», y ese panel se abre solo al encender el tema
  para que el visitante pueda cambiar de mapa. Todo vive en `components/DiaDeMuertos/` y respeta `prefers-reduced-motion`
- El logo del IIEG del sider sale a `DiaDeMuertos/LogoIieg.jsx`

### Corregido

- **MCP: `search_layers` encuentra lo que se pide en lenguaje natural.** Busca palabra por palabra
  (sin acentos, con plurales y unos pocos sinónimos) en nombre, id, etiquetas y ruta del árbol, y ordena
  por relevancia: quedan las capas que cubren más palabras, con la etiqueta exacta primero. Antes era un
  `LIKE '%frase%'` en orden alfabético y «escuelas primarias», «población total» u «hospital» daban
  vacío. Vive en `servers/busqueda.py`, sobre el árbol en memoria; también la usa la `query` de
  `create_map`. La resolución estricta de ids no cambia
- **MCP: los rásters ya no se anuncian como consultables.** `describe_layer` daba
  `consultableWfs: true` a las capas con `geometryType: 'raster'` y `layer_table`/`layer_stats`
  fallaban con un «HTTP 400» de GeoServer; ahora el error dice que es ráster
- **MCP: los rásters mensuales tienen periodicidad.** Se lee `rasterPeriodicity` del árbol cuando
  `layer_periodicity` no tiene la capa, y en una capa `timeEnabled` el filtro `date` de `create_map`
  es el instante `TIME` (el último mes del año si no hay `month`), nunca CQL
- **MCP: `layer_stats` acepta `month`**, como ya decía la documentación; antes salía un error crudo
  de pydantic
- **MCP: detalles.** `municipios` respeta `limit` también sin `query`, y las coordenadas crudas
  (`x_6368`, `y_6368`) ya no salen en las columnas por defecto de `layer_table` ni como campo sumable
  de `layer_stats` (siguen pidiéndose en `columnas`)
- **MCP: los conteos y tablas ya no se agotan.** Se quitó el techo global de 60/min y 5000/día de
  `layer_table` y del conteo de `layer_stats`: sin la IP del cliente cortaba a todos, y contar los 36
  delitos de un municipio lo agotaba en la llamada 31. En nginx, `burst=50` sin `nodelay`: una ráfaga
  espera en cola en vez de recibir 429
- **La fecha por defecto de año completo se marca en el selector.** Con `defaultDate: { year }` en una
  capa mensual, el mapa se filtraba por el año pero el panel de capas activas y el modal de detalle no
  marcaban nada: el año no existe en un catálogo de meses. `keysInCatalog` lo abre en los meses que tiene;
  en selección única se queda con el último.
- **La fecha por defecto de un grupo se aplica al grupo.** En grupos como los de delitos contra el
  patrimonio (*Con violencia*, *Sin violencia*, *Sin especificar*), la fecha configurada en los hijos se
  aplicaba a cada hijo: el selector del grupo no la veía y, como el filtro propio del hijo le gana al
  del grupo, cambiar el año no los movía. Ahora va al grupo, con la del grupo o la del primer hijo que
  la tenga, y los hijos la heredan.
- **`layer_table` del MCP devolvía las columnas con su nombre crudo** cuando la capa no tiene alias en
  `atributos.columnas`. Ahora la etiqueta sale del alias de la tabla de datos y, si no hay, de la
  etiqueta que la tarjetita (`littleCard`) le da al campo, con su formato (el año de `fecha`); el nombre
  crudo queda solo como último recurso
- **MCP: ids de grupo y ids ambiguos.** `poblacion` o `cultivos` (grupos del árbol) daban `KeyError` en
  `layer_table`/`layer_stats` y compartidos con grupos; `robo` se resolvía en silencio a la primera capa
  alfabética. Ahora un grupo responde con sus capas, un texto ambiguo con la lista de ids y uno resuelto
  lleva `resuelto_de`. Los municipios se buscan sin acentos y con error si hay varios (`Zapotlan`)
- **MCP: `year` y `month` se validan contra la periodicidad** en `layer_table`, `layer_stats`, `create_map`
  y `create_swipe`, con la columna de fecha de cada capa. Antes un año inexistente daba `0` como dato,
  `month` sin `year` se ignoraba y en mapas de varias capas el filtro caía también en las no temporales
- **MCP: `municipio` filtra de verdad.** Cada capa con `hasMunicipio` lleva `filters.municipio`; antes solo
  se guardaba `payload.municipios`, que el visor ignora fuera de BETA, y el mapa mostraba todo Jalisco
- **MCP: el swipe por años perdía `annotations` y `position`** y aceptaba el mismo año en los dos lados
- **MCP: paginación de `layer_table`.** `paginas` coherente con el tope de 5000 filas, desempate por `fid`,
  `descendente` sin `orden`, error en páginas fuera de rango y `contiene` sin comodines (`strIndexOf`)
- **MCP: telemetría.** El loop ya no muere si falta la configuración, los textos del cliente se recortan
  y una tool que falla cuenta como `error`
- **El `antialias` de las capas WMS viajaba duplicado en pantallas de alta densidad.** Se mandaba como
  `format_options` y OpenLayers agregaba su `FORMAT_OPTIONS=dpi:…` aparte; GeoServer se queda con el
  último y perdía el otro. Ahora va en `FORMAT_OPTIONS` y OpenLayers le suma el `dpi` en la misma clave
- **Las leyendas del panel de capas activas se veían pixeladas.** Se pedían a `dpi:100` y en pantallas de
  alta densidad el navegador las estiraba. Ahora se piden al doble y se muestran a la mitad: mismo tamaño
  de icono y letra, con el doble de detalle


### Cambiado

- **Las macetas de Día de Muertos pasan a la ofrenda de Contribuciones.** El logo del IIEG queda limpio y
  la ofrenda gana una grada con dos macetas de maravilla y una de cempasúchil; panes, dulces y velas van al
  frente. Las flores se siguen tumbando con un clic
- **Colibrí y Novedades tampoco salen a producción.** Con `VITE_APP_ENV` distinto de `dev` o `beta` se
  ocultan el botón flotante de reportes y, en la tarjeta de la marca IIEG, «Novedades» y «Reportar problema o
  sugerencia». Caminar el instituto ya estaba oculto
- **El MCP entra con privilegios mínimos.** Usa el rol `mapalab_mcp` de dataengine (`0059`; `MCP_DB_USER`
  y el secreto `mcp_db_password`), ya no manda credencial a GeoServer, corre como `appuser` y deja de
  recibir los secretos de acervo y GeoServer
- **El MCP de producción no expone lo BETA.** Con `MAPALAB_APP_ENV` (el `VITE_APP_ENV` del entorno) fuera
  de `dev`/`beta` no se registra `create_swipe`, `create_map` no tiene `vista_3d` y no se devuelve
  `embed_html`. `create_map` acepta `month`
- **Errores del MCP como errores de la tool** (`ToolError`, `isError: true`) y los no previstos sin
  detalle (`mask_error_details`). Las tools llevan título en español y `readOnlyHint`; `serverInfo` da la
  versión de mapalab
- **Topes del MCP antes de trabajar:** hasta 60 capas, 8 palabras de búsqueda y longitud máxima en
  todos los textos; el cupo de compartidos se cobra al entrar y los techos se reparten entre workers.
  Anotaciones con números finitos y coordenadas en la región. `Origin` ajeno da 403, cuerpo de más de
  256 KB da 413 y nginx corta a 120 s
- `servers/` se reparte en `servidor`, `herramientas_lectura`, `herramientas_mapas`, `compartidos` y
  `borde` para no pasar de 300 líneas
- **El MCP no publica datos de contacto.** Los textos de las anotaciones y las etiquetas del comparador
  rechazan páginas web, correos y teléfonos: un compartido vive en el dominio oficial y no debe servir
  para dirigir a la gente a otro lado
- **`mapalab-mcp` sale de `iieg-network` en producción.** Solo se llega a él por el nginx de mapalab
  (`/mcp`, detrás del gateway), con sus límites de tasa y de cuerpo; antes `:8000` se alcanzaba directo
  desde cualquier contenedor de esa red
- **El loop de fechas corre sobre zootropo.** `useDateLoop` conserva su API (`toggleLoop`, `stopLoop`,
  `dateLoops`, preferencias por capa, lado del comparador) pero la secuencia, los temporizadores, la
  espera a que la capa termine de cargar y el tope de 30 s salen de zootropo, que se instala
  desde npm. El sondeo cada 100 ms de `loadingLayers` se sustituye por
  `loading()`/`ready()` del reproductor. Primer paso de `planes/migracion-a-zootropo.md`.
- **El filtro de fecha se lee por rangos, no por el texto exacto.** `helpers/dateKeys.js` convierte
  cualquier CQL de fecha (cualquier columna, rangos fundidos, días como rango o igualdad, horas) en
  llaves de zootropo; `parseCQLToSelections`, `cqlToDateRange` y `describeDateFilter` pasan por ahí, así
  que la píldora, el nombre y el rango de las descargas y `?fecha=` entienden el formato viejo y el
  nuevo. `generateCQLFilter` genera con zootropo: meses o días contiguos salen como un solo rango y el
  día deja de ser `fecha = '…'`. Los enlaces y sesiones guardados con el formato anterior se siguen
  leyendo.
- **El selector de año y mes guarda su estado en zootropo.** `SimpleDateSelector` usa
  `useDateSelector`, un reproductor local de zootropo con las reglas de siempre (en ráster el clic en
  el año conserva o elige un mes; «Regresar» deja el año entero en vectoriales; al quitar el último mes
  queda el año). La selección se reconstruye del filtro vigente por llaves, así que sigue al loop, a
  los enlaces y al otro lado del comparador sin efectos propios. Los años y meses llevan `role="option"`,
  `aria-selected` y `data-key`.
- **El árbol de fechas del modo avanzado también usa zootropo** (0.3.0, `multiple: 'mixed'`). Los gestos no
  cambian: clic navega, doble clic marca y clic sobre algo marcado lo quita. Al marcar una fecha se quitan
  las que la contienen y las que contiene, así que el CQL no repite periodos (antes, marcar un año
  dejaba también sus meses). zootropo pasa a 0.3.0.
- **En el comparador cada lado anima por su cuenta, y se pueden sincronizar.** El loop de una capa ya no
  pertenece a un solo lado: A y B corren a la vez, cada uno con su fecha, y las capas activas muestran
  los controles de los dos. En el panel de periodicidad del comparador, «Sincronizar A y B» une los dos
  lados en un reloj de zootropo (`createPlayerGroup`): el play arranca ambos desde la fecha del lado
  donde se pulsó y pausar cualquiera pausa los dos. `getLoopState` y `stopLoop` aceptan el lado.
- **Las capas ráster entienden el `TIME` en intervalos.** `parseTimeDimensionToPeriodicity` usa el
  catálogo de zootropo: una dimensión anunciada como `inicio/fin/periodo` (presentación «Interval» de
  GeoServer) o como rango continuo ya da meses, y antes dejaba la capa sin fechas. zootropo pasa a 0.7.0, desde npm (antes vendorizado).
- **La columna de fecha ya no tiene que llamarse `fecha`.** Una tabla o vista entra a la periodicidad si
  tiene una columna `fecha` o una columna con el comentario `mapalab:fecha`
  (`COMMENT ON COLUMN esquema.tabla.col IS 'mapalab:fecha'`); el comentario gana. `layer_periodicity`
  guarda `date_column`, `/periodicity/` la devuelve en `column` y `/periodicity/columns` la da por lote.
  El visor arma el CQL, el loop y la fecha por defecto con esa columna. No hace falta migración: la tabla
  la amplía el propio backend. El catálogo (`/catalogo`) también: el `?fecha=`, el año por defecto de los
  polígonos y los selectores usan la columna que devuelve `/periodicity/`.
- **La columna de fecha también se elige en mariachi.** `refresh_layer_periodicity()` toma primero
  `mapalab.layers.date_column` de una capa que apunte a la tabla (dataengine `0058`, campo «Columna de fecha»
  del editor de capas), luego la columna con el comentario `mapalab:fecha` y al final `fecha`. Si la
  columna configurada no existe en la tabla, cae a las otras dos; sin la migración, la función ignora ese
  paso.
- **`ScrollContainer` corre sobre scroll-edges**, la librería headless que salió de él (`scroll-edges`
  0.1.1, desde npm). Se ve igual; ya no mide con cada cambio de clase de sus hijos, observa
  los que llegan después de montar y el sider engancha su máscara aunque su contenido se monte tarde.
  Salen seis props sin uso y `useScrollOverflow`

### Eliminado

- `useDateSelections` y `computeSelectorInitialState`: el árbol y el selector de fechas guardan la
  selección en zootropo.

## [2.3.0] - 2026-10-06

### Agregado

- **Resaltar la capa al pasar el mouse en Capas activas.** Las demás capas visibles bajan al 20 % de su
  opacidad en 150 ms y vuelven al salir; también en el comparador y en la vista 3D, que copia esas
  opacidades. Si la capa comparte imagen WMS con otras de su workspace, tras 200 ms se pide una imagen
  solo con ella (cancelada si el puntero sale antes, reutilizada si el mapa no se movió) y la compartida
  se atenúa cuando llega. Las funciones de aislar una capa salen del pulso de selección a
  `helpers/layers/aislarCapa.js`
  Hovers seguidos no acumulan atenuado: el regreso pendiente se completa antes del siguiente.
  Las capas H3 agrupadas (varias capas del visor en una sola capa vectorial) se reconocen por sus
  `memberIds`: la capa con el puntero ya no atenúa sus propios hexágonos.
  Si las capas cambian durante el hover (el switch H3 rechazado por exceso de elementos regresa la capa
  a WMS), el resaltado restaura y se vuelve a aplicar sobre las capas nuevas.
  Seleccionar una capa con el puntero encima suelta el resaltado al instante antes de la pulsación, que
  así devuelve las demás a su opacidad real y no al 20 %.
- **La marca del IIEG es permanente** y lleva el pin del mapa incrustado (`ico_iieg_mapa.svg`, el de
  portalito) en lugar del cuadro morado: se ve siempre desde el zoom 15, sin tener que tocar el logo. El
  logo sigue volando a ella y abriendo su tarjeta
- **Caminar el instituto (BETA, fuera de producción).** El botón con la persona en la columna de acciones de
  la tarjeta de la marca del IIEG (gris y con el motivo en el tooltip si el navegador no tiene WebGL2; enciende la
  vista 3D si está apagada) carga el edificio del IIEG desde `GET /instituto/edificio` (schema `instituto` de dataengine) y lo
  dibuja con three.js sobre el relieve: muros, techos, la planta alta sobre Dirección General, la
  azotea con pretil y la escalera de dos tramos con descanso. Se camina en primera o tercera persona
  con un avatar genérico (W A S D o flechas, Q E para girar, Shift para correr, arrastrar para mirar,
  V cambia la vista, Esc sale), con colisión contra muros y un tope de 60 cm de desnivel por paso. Una
  pastilla arriba dice en qué piso y espacio se está. Mientras se camina se apagan el relieve, las capas
  temáticas, las etiquetas y el sombreado (vuelven al salir; con el relieve de 15 m exagerado la cámara
  quedaba sobre el techo) y el mapa solo se repinta cuando algo cambia: a la altura de una
  persona y mirando al horizonte pedían cientos de mosaicos y redibujaban todo en cada cuadro. Es la prueba de viabilidad del frente 19
  (recorridos 3D). Necesita dataengine 1.49.0 y la carga del edificio aplicada antes
- **Inicio de sesión y capas privadas.** El visor entra con minerva (app propia `mapalab`, en una
  ventana emergente; si el navegador la bloquea, por redirect completo). El botón vive en el borde del
  sider, arriba del botón de estado (también en móvil): sin sesión entra directo; con sesión muestra iniciales,
  correo, cuántas capas privadas hay y Salir. El árbol público deja fuera los nodos `privada` y sus
  descendientes (esquema del caché 4); `GET /sesion/capas` entrega por usuario el complemento que le
  toca, y el frontend lo cuelga de su padre. Las capas privadas pasan por `/privado/{workspace}/wms`
  y `/wfs`, que validan la cookie y el acceso y reenvían a GeoServer con la credencial de servicio.
  Resolver, metadatos, periodicidad, estadísticas, descarga y catálogo responden 404 a quien no la
  puede ver. Un enlace con capas privadas que no puedes ver avisa con una pastilla y ofrece entrar.
  Pide en el `.env` `MINERVA_ISSUER_URL`, `MINERVA_PUBLIC_BASE`, `MINERVA_CLIENT_ID` y
  `MAPALAB_SESSION_HOURS`, y los secretos `minerva_client_secret` y `mapalab_session_secret`.
  Necesita dataengine 1.47.0 y mariachi con la pestaña de acceso desplegados antes
- **Las águilas pueden seguir una ruta.** Un dato curioso cuyo destino trae puntos de avance encuadra
  el recorrido completo en vez de centrar el punto final, y el visor dibuja la línea de avance sobre el
  mapa, con guiones en movimiento y un vértice por punto. El dato queda pineado en el último punto y la
  línea se quita al cerrarlo o al regresar. Con movimiento reducido la línea se dibuja quieta.
- **Telemetría del mapa incrustado.** El backend agrega por llave y sitio los Web Vitals y el tiempo
  hasta listo que manda el iframe (antes se tiraban), la latencia de `/embed/config` y del proxy WMS, y
  las cargas, errores JS, timeouts y denegados, y los manda cada 60 s a mariachi
  (`/internal/mapalab/keys/rendimiento` y `/sitios`), que los muestra en la pestaña Uso de la llave. El
  iframe manda el «listo» en cuanto ocurre, y el widget avisa desde el sitio anfitrión cuando se cansa de
  esperar o recibe un error, con `sendBeacon` en texto plano para no pedir preflight. Las denegaciones de
  llaves inexistentes ya dejan fila en la auditoría con el prefijo visible de la llave, y el registro de
  accesos deja de escribir una fila por cada tesela WMS y cada envío de telemetría. Dentro del embed los
  errores ya no se reportan también a `/log/client-error`, para no contar doble. Requiere mariachi
  2.136.0 desplegado antes.
- **Grabar una vuelta de la vista 3D (BETA).** Descargar elige primero qué bajar, Imagen o Animación,
  también en «Descargar imagen» del catálogo y también fuera de 3D. Animación ofrece Vuelta 3D (entra a
  3D si hace falta y graba) o Ruta en dron (abre el modo dron con el minimapa grande para trazar la ruta
  y grabarla con REC; solo en el visor). En el comparador la animación queda apagada. La vuelta se graba
  en tiempo real con la órbita del botón de play, a la velocidad de Ajustes 3D: el video (MP4 o WebM,
  720p o 1080p) dura lo que la vuelta, y el GIF cuadrado de 480 px toma cuadros a lo largo de ella y
  dura 3 o 5 s en loop. El formato que el navegador no pueda generar sale apagado. Barra de avance y
  Cancelar. Cada cuadro lleva el logo largo de MapaLab, la flecha del norte, el minimapa del visor con
  los logos de IIEG y Jalisco encima, la capa con rumbo, inclinación y zoom, y la atribución del mapa
  base. mediabunny y gifenc se cargan solo al grabar.
- **Grabar el vuelo del dron (BETA).** Botón REC en las acciones del minimapa del dron: se elige la
  cámara (1ª persona, 3ª persona o la del cono) y graba video en tiempo real hasta 1 min (30 s en
  celular), con el contador sobre el minimapa. REC otra vez detiene y descarga; ocultar la pestaña o salir del dron también.
  La cámara del cono pone la vista desde el dron hacia el suelo con la inclinación del cono, como un
  dron de mapeo, y el recuadro muestra la huella en el suelo. El minimapa marca el dron con su rumbo.
- Las acciones del minimapa del dron (expandir y rumbo arriba a la derecha; acercar y alejar abajo a la
  izquierda) aparecen al pasar el cursor con el minimapa contraído y quedan fijas con el minimapa grande;
  en pantallas táctiles quedan visibles.
- En las grabaciones el logo de MapaLab va a la mitad del tamaño, la flecha del norte queda a una
  distancia del borde que la deja girar sin salirse, y el recuadro, el minimapa y la atribución bajan
  al mismo margen que los demás elementos (4 % del lado corto).
- En el video del dron van, sin fondo, los mismos instrumentos que el dron en pantalla (altura,
  velocidad y el tercer instrumento de cada aeronave) bajo el nombre de la capa y su contador, y debajo
  el perfil del terreno. Los logos largos de IIEG y Jalisco van arriba del minimapa, que vuelve a ser el
  del visor (silueta con el municipio), más chico. Sin tiempo en el cuadro: el reproductor ya lo muestra.
  La flecha del norte es más chica. El minimapa contraído del dron es un poco más grande.
- La pastilla MANUAL/AUTO del dron va siempre arriba de los instrumentos, con sus opciones encima al
  pasar el cursor, en vez de flotar sobre el dron.
- La pastilla del dron cambia: botones sin fondo, en el gris y tamaño de los de zoom, que se pintan de
  morado al activarse; el primero abre y minimiza los instrumentos (el panel ya no tiene botón propio:
  contraído se abre con un clic y muestra si la altura está fija y la velocidad) y el segundo abre junto
  a la pastilla la tarjeta de grabar (cámara, formato y el PNG del recorrido). La velocidad se cambia con
  un clic en el velocímetro (1, 2, 3 y de vuelta) y la altura sobre el terreno se fija con un clic en el
  altímetro, que muestra un candado. En la pastilla 3D, el botón del dron y el engrane también van sin
  fondo y en gris. Las pastillas de zoom, 3D y dron comparten medidas: cada botón ocupa 40 px de alto,
  sin separación extra, y el fondo del seleccionado es un círculo de 28 px.
- Elegir el centro de la vuelta 3D: la vista actual o un punto que se marca con un clic en el mapa. Una
  pastilla arriba del mapa dice qué está pasando (eligiendo el centro, preparando, grabando con su
  avance, guardando) y deja cancelar; antes no se veía nada mientras arrancaba. La vuelta ya no lleva
  diales: solo la capa.
- Grabar una ruta la recorre completa: el dron vuela hasta 20 veces más rápido mientras graba y, si aún
  no cabe en un minuto, se toman menos cuadros. El minimapa del video dibuja el trazo que ya voló.
- La pastilla de trazos del minimapa va pegada a la derecha: primero la información, en su pastilla, y
  luego sus botones sueltos, con uno nuevo para grabar el trazo. Con el minimapa grande sus botones se
  ven siempre; contraído, al pasar el cursor. El minimapa del dron tiene una sombra más suave, como la
  de los instrumentos.
- El contador REC sobre el minimapa también detiene y descarga al darle clic. La grabación ya no tiene
  botón en el minimapa: se abre desde la pastilla, desde la pastilla de trazos o desde Descargar.
- Descargar → Animación → Ruta en dron ofrece «Grabar esta ruta» si ya hay una trazada, o «Crear la ruta
  y grabar»: abre el minimapa con la tarjeta de grabar lista y resaltada en naranja unos segundos, el
  dron vuela la ruta y el video se detiene al llegar al último punto.
- La ruta ya no se descarga aparte: se vuela y se graba con REC, y el PNG del recorrido quedó como
  enlace en la tarjeta de grabar.
- El botón de Colibrí para reportar lleva el badge BETA en la esquina superior derecha. Sale en el
  visor, el catálogo, el embebido y el inicio.
- Los badges BETA de Colibrí y del Catálogo van en la misma posición, en pill y en icono. En celular
  son más compactos para que no se junten.
- Al pasar el cursor, el botón de Colibrí se pinta de lila igual que la pill del Catálogo; antes solo
  oscurecía el icono y casi no se notaba.

### Cambiado

- **Producción solo enseña lo estable.** Con `VITE_APP_ENV` distinto de `dev` o `beta` se ocultan la vista 3D (y con ella el dron, las grabaciones y «Animación» en Descargar), los hexágonos, el minimapa, el botón N, la tabla de datos, el inicio de sesión y las capas privadas, el catálogo (la ruta `/catalogo` lleva al mapa), «Insertar en otra página», la barra divisora, la vista por municipio y el panel desacoplado de estadísticas con sus herramientas. Los enlaces compartidos y la URL tampoco los activan: un enlace del comparador abre su panel activo como mapa normal. Colibrí se queda. En `dev` y `beta` todo sigue visible, y «ver como producción» de las devtools enseña cómo queda. Cada puerta de entrada a algo oculto lleva su badge BETA (se sumaron el botón N, la sesión, el cubo de 3D en Capas activas, desacoplar estadísticas y el minimapa), así que en beta lo que tiene BETA es justo lo que producción no enseña. Sin «Vista por municipio», el botón de la barra superior crece a «Descargar mapa» y llena el ancho, alineado con Capas activas.
- **Al entrar a la vista 3D se apagan cuerpos de agua y curvas de nivel.** Siguen en Capas activas con el ojo
  apagado para volver a prenderlas; no aportan al relieve y alentaban el arranque. Al volver a 2D se encienden
  las que se apagaron así (`CAPAS_OCULTAS_EN_3D` en `helpers/view3d.js`)

- **El dominio se escribe una vez en el `.env`.** `DOMINIO`, `DOMINIO_MINERVA` y `SITIO` arriba del archivo;
  las URLs públicas, de acervo y de minerva se arman con ellas. El manifiesto de minerva ya no lleva hosts:
  `scripts/manifiesto-minerva.sh <env>` lo rellena con `DOMINIO` antes de importarlo
- El minimapa del visor ya no se oculta en 3D ni en el dron: se recorre a la derecha de la pastilla 3D
  (o de la del dron). En 3D un clic en él mueve el mapa 3D; en el dron no responde al clic, porque la
  posición la lleva el vuelo.
- La simulación de lluvia e inundación de la vista 3D solo sale en `dev` y `beta`; en producción el botón
  no aparece y la pastilla queda en tres o cuatro filas. Es un plano de agua que no inunda calles y puede
  leerse como información de riesgo: vuelve cuando exista el ráster HAND por cuencas. Se quitó la mención
  de las notas de la versión 2.0.0.
- El minimapa traza los límites estatal y municipal al doble de grosor cuando está de cerca (zoom 12
  o más), los dos con halo blanco, para que no se pierdan sobre el mapa. También en el minimapa grande
  de celular.
- De cerca, el minimapa no se acerca más de lo necesario para que el municipio quepa completo con su
  borde: dentro de un municipio grande se veía como un cuadro lila liso.
- El nombre del municipio va escrito sobre el propio municipio en el minimapa, en vez de la píldora de
  abajo. De cerca, el límite estatal queda de fondo en 1 px gris.
- De cerca, el minimapa encuadra el municipio completo y se queda fijo sobre él: al moverse hacia sus
  orillas solo se desplaza el rectángulo naranja, aunque salga del cuadro.
- De cerca, el municipio del minimapa lleva un velo blanco al 85 %: sobre el mapa base real se perdía
  entre las líneas del mapa. La silueta del estado sigue sin fondo.
- El minimapa viene encendido; la × lo apaga y se recuerda (`mapalab.minimapa = apagado`).
- La vista de municipio del minimapa entra un nivel antes: desde zoom 12, no 13.
- El minimapa mide lo mismo que la píldora de zoom y va alineado con ella; sigue su alto cuando la
  píldora gana o pierde botones.
- La píldora del Catálogo lleva el título en el gris de «Contribuciones».
- El colibrí de reportar va en morado con el pico naranja (también en el menú del marcador), y el
  botón redondo de Contribuciones es un © morado con la C naranja.
- El ícono de Minimapa en Herramientas usa la silueta real de Jalisco, con el rectángulo sobre
  Guadalajara.
- El rectángulo de la vista del minimapa se acota al borde del lienzo: ya no se corta cuando la vista
  sale del cuadro.
- En modo municipio el límite estatal va a 2 px, y el rectángulo se quita cuando no hay municipio bajo
  la vista o cuando la vista cubre todo el cuadro.
- Con todo Jalisco (menos de zoom 10) el minimapa de escritorio ya no se oculta: queda el contorno del
  estado en gris claro, para que se note que está encendido. Las siluetas se piden al montarse.
- En modo municipio, si la vista abarca el municipio completo, su contorno va en naranja en lugar de
  dibujar un rectángulo enorme.
- El minimapa también sale en el catálogo (escritorio). En modo municipio marca con un punto discreto
  el centro del mapa, que es el que elige el municipio. `MapControls` decide pantalla chica con
  `useIsMobile`: con `useSider` el catálogo, sin `SiderProvider`, montaba el minimapa de escritorio en
  celular.
- En celular el minimapa es un botón redondo arriba de la píldora de zoom, del mismo ancho, que abre
  una hoja con el minimapa a todo lo ancho (medido al vuelo, sin pasar del 70 % del alto) y el nombre
  del municipio y la × encima, en las esquinas; tocar un punto mueve el mapa y cierra la hoja. Las siluetas se piden al abrirla. La píldora bajo el logo se retiró porque chocaba con Eventos,
  y la tarjeta de Herramientas sigue solo en escritorio.

### Corregido

- El primer inicio de sesión de una cuenta ya no se rechaza como «Tu acceso a MapaLab está suspendido»:
  el usuario nuevo nace activo en lugar de esperar al default de la base, que llega hasta el `INSERT`.
- Al recargar con el tema de Día de Muertos encendido, el mapa ya no se queda oscuro: la sesión y los
  enlaces compartidos guardan el mapa base que había antes del tema, no el `oscuro`.
- Los enlaces a la página del IIEG (footer, logo de la portada y tarjeta del IIEG en el mapa) apuntan a
  `https://iieg.jalisco.gob.mx/`. El PDF de la licencia sigue en `iieg.gob.mx`, el único que lo sirve
- El widget embebible usa por defecto `https://iieg.jalisco.gob.mx/mapalab` cuando no se le pasa
  `base-url`; antes apuntaba a `mapalab.iieg.gob.mx`, que no existe. Bundle de `public/widget/v1/` reconstruido
- **`make refresh-layer-tree` ya regenera el árbol.** Hacía el `POST /layers/refresh-cache` desde el host a
  `localhost:8000` sin `X-Internal-Token` y siempre respondía 401; en producción ese puerto ni está publicado.
  Ahora corre dentro del contenedor del backend del entorno levantado, con el token de su propia configuración

- **El logo del IIEG en la vista 3D** movía el mapa 2D escondido y la cámara 3D se quedaba donde estaba. Ahora
  la cámara vuela a la marca conservando inclinación y rumbo, y la marca se dibuja también en 3D desde el zoom 15

- **En el catálogo una capa de puntos en hexágonos no se podía levantar en 3D.** El cubo preguntaba siempre por
  el modo puntos; ahora sigue al selector Puntos/Hexágonos y los hexágonos suben por su conteo, como en el visor

- **Un grupo en hexágonos no mostraba el cubo** (Establecimientos de salud, por ejemplo): el modo vive en sus hojas
  y el cubo solo miraba al grupo. Los hexágonos suben con escala logarítmica para que una celda de 600 no aplane
  a las de 5

- **La vuelta de minerva usa el host y el protocolo de la petición.** El `redirect_uri` salía de
  `MAPALAB_PUBLIC_BASE_URL` y el nginx pisaba `X-Forwarded-Proto` con `http`: quien entraba por otro
  nombre volvía a otro host y la cookie salía sin `Secure`. Se agrega `manifest.minerva.yml` para dar de
  alta la app `mapalab` en minerva
- **Las leyendas nuevas ya aparecen tras «Vaciar cachés» en mariachi.** El gateway guarda cada `GetLegendGraphic` seis horas, así que una leyenda recién subida no salía. El `wmsConfig` de cada capa trae ahora `legendVersion` (de `mapalab.workspaces.legend_version`, dataengine 1.48.0) y el visor la agrega a la URL de la leyenda como `&lv=`; GeoServer ignora el parámetro, pero la URL nueva no está en la caché del gateway. El ETag del árbol incluye esas versiones y `_TREE_SCHEMA` pasa a 5: sin eso, subir la versión no cambiaba el ETag y el navegador seguía con el árbol viejo por un 304. El catálogo arma su leyenda desde su propia API y no lo cubre.
- **Los dominios permitidos de una llave del embed no restringían nada.** La llave se validaba en la
  petición a `/embed/config` que hace el propio iframe, y el origen de esa petición es siempre el de
  mapalab: había que poner `iieg.jalisco.gob.mx` en la lista y, con eso, la llave servía en cualquier
  sitio. Ahora el HTML de `/embed` sale con `frame-ancestors` armado con los dominios de la llave
  (nginx lo pide a `GET /embed/marco` con `auth_request`), así que el navegador no deja incrustarlo
  en otro sitio, y la API del iframe compara la llave contra el sitio que lo contiene (`parent`, que
  solo cuenta cuando la petición sale del propio mapalab). Las llaves ya no necesitan
  `iieg.jalisco.gob.mx` salvo que se usen en páginas del instituto.

## [2.2.0] - 2026-09-29

### Agregado

- El minimapa tiene evento propio, `minimapa` con `action: encender|apagar|abrir|ir`, y sigue sumando a `map_interaction`. Antes solo llegaba como `map_interaction` con `action: minimapa_*`, que ningún rollup lee, y no aparecía en el tablero. Requiere mariachi 2.114.0.

## [2.1.0] - 2026-09-29

### Agregado

- Telemetría del modo dron y de la simulación de agua, como acciones de `view3d` (mariachi ya las acepta desde 2.104.0): `dron_start` con la aeronave, `dron_end` con la aeronave y la duración, `lluvia` al empezar a llover e `inundacion` con su modo cuando el nivel pasa de 0. El deslizador del nivel no genera un evento por paso.

## [2.0.0] - 2026-09-29

Abre la línea 2.x con lo construido en el ciclo tamal-rojo: de `1.117.0` (2026-08-10) a `1.223.4`
(2026-09-29), sobre la base de tamal-verde `1.116.x`. No cambia código respecto a `1.223.4`; el
detalle de cada versión está en [`changelog/v1.md`](changelog/v1.md).

### Agregado

- **Vista 3D**: terreno con las capas WMS encima, capas de puntos de pie y como billboards,
  coropléticos levantados, sol, cielo, niebla y órbita en un panel de ajustes. También dentro del
  comparador y en el catálogo, y viaja en los enlaces compartidos.
- **Modo dron, lluvia e inundación** (BETA) en la vista 3D: ocho aeronaves con instrumentos,
  minimapa con rutas y descarga del recorrido; lluvia en partículas e inundación por elevación.
- **Tabla de datos**: tabla de atributos acoplable a los bordes, columnas configurables, filtros,
  selección múltiple y descarga de lo que muestra. También en el catálogo.
- **Panel de estadísticas**: numeralia por municipio y rango de fechas, comparador de municipios con
  gráfica, ranking estatal y estadísticas armadas en el visor.
- **Hexágonos H3** para capas de puntos, con conteos precalculados y paleta propia.
- **Selección**: conteo, suma, promedio y reparto por clase dentro del polígono; descarga de solo lo
  seleccionado y elección del polígono a descargar.
- **Mediciones**: sobre el terreno en 3D, panel de resultados con gráfica de alturas y «Mis
  mediciones» con borrado total.
- **Catálogo**: filtro por municipio, hexágonos y 3D, editor de tarjetas como lienzo y reportes.
- **Minimapa** (BETA) junto a la píldora de zoom, apagado por defecto.
- **Rotación del mapa 2D** con clic derecho y brújula para volver al norte.
- **MCP abierto**: sin API key, con `layer_stats`, `layer_table` y la vista 3D en los compartidos.

### Cambiado

- La documentación del repo se centralizó en `context-ame-esta`; `docs/` solo guarda el changelog.
- El changelog se parte por línea mayor: este archivo es la 2.x y la 1.x queda en
  [`changelog/v1.md`](changelog/v1.md).
- Íconos del panel de Herramientas homologados en morado con detalle naranja.

### Eliminado

- La API key del MCP y la herramienta `query_wfs`.

