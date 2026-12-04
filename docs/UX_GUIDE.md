# Guía de UX — LIS Laboratorio Clínico

> **Esta guía manda sobre cualquier skill de diseño.** Los usuarios son bioquímicos acostumbrados al Excel; quieren **rapidez, pocos clics y fidelidad a su hoja**. Diseño minimalista y funcional, no "llamativo".
> Ubicación: `docs/UX_GUIDE.md`. Referenciada desde `AGENTS.md`.

## 1. Principios (en orden de prioridad)

1. **Fidelidad al Excel.** Disposición de hoja: filas `Parámetro · Resultado · Unidad · Valores de referencia · Bandera`, estudios agrupados como en las plantillas `HC-QMC-SEROL-EGO` y `HC-QMC-SERO-PROT`, mismo orden de campos que `definitions.py`.
2. **Una tarea = una pantalla.** Crear una orden no debe requerir bajar de página ni pasar por más de una confirmación.
3. **Menos clics.** Teclado primero: `Tab`/`Enter` avanzan al siguiente campo (como en Excel), `Esc` cierra diálogos, foco inicial en el primer campo útil.
4. **Densidad útil.** Se aprovecha el ancho completo de la pantalla. Sin tarjetas decorativas ni rellenos grandes.
5. **Lo importante, a la vista:** paciente, hora de inicio, estado (completo/faltan N) y banderas siempre visibles.
6. **Sin ruido.** Cero texto de desarrollo ("Fase 3", "Bloque 5", "Próximamente"), cero emojis. Sólo se permiten las animaciones LABMET y de selección descritas en §9, solicitadas por el usuario. Lo que no existe aún, **no se muestra**.

## 2. Pantallas objetivo

Resolución de referencia: **1366×768** (laptop del laboratorio) y 1920×1080. Todo el flujo principal debe funcionar sin scroll de página en 1366×768, salvo listas largas.

| Pantalla | Estructura |
|---|---|
| **Estructura general** | Menú lateral izquierdo que inicia colapsado y solo cambia al pulsar el botón de tres líneas (no se expande al pasar el cursor). Barra superior mínima: nombre de la pantalla + estado de sesión. Pie del menú: usuario, rol, "Clave", "Salir" |
| **Inicio** | Cabecera `INICIO` con relleno rojo tenue y texto negro, centrada y en negrita; control de tema con texto. El bloque de bienvenida usa fondo blanco (`#FFFFFF`) en claro y negro en oscuro y queda alineado a la izquierda: `BIENVENIDA`, debajo `LIC. Nombre Apellido` y luego `TU ESPACIO DE TRABAJO`; el SVG LABMET rojo en claro y plateado en oscuro se centra y casi ocupa toda la altura del bloque. Las acciones rápidas mantienen su orden y tamaño; Papelera y reciclaje se integra en la misma fila. **Debajo, panel horizontal "RECIENTES"** con relleno rojo tenue, viñeta lateral y texto negro. La tabla de los últimos 15 trabajos alinea todo a la izquierda y usa mayúsculas; nombres de pacientes sin negrita, estudios con su color de catálogo, estado con relleno en toda la celda y *Continuar* ocupando toda la celda |
| **Nueva orden** | **Una sola pantalla**: barra superior de relleno rojo tenue, sin viñeta lateral, **Atrás** a la izquierda, título **NUEVA ORDEN** centrado y en negrita, tema a la derecha; bloque compacto **Datos de la orden** (Paciente, médico solicitante y pieza); bloque **Asignar estudios** con **Perfiles rápidos** y **Estudios**; acción **CONFIRMAR E INICIAR**. Paciente usa la misma etiqueta y altura que Médico y Pieza; al enfocar o tocar la búsqueda se despliegan las filas recientes, sin botón de flecha separado. Cada estudio conserva su cuadrado de color a la izquierda del título. Las tarjetas de perfiles no llevan viñeta lateral y usan tipografía de peso medio; los personales llevan **TUYO**. Esquinas de bloques y tarjetas: radio compacto de 2 px. |
| **Confirmación** | Ventana modal con: **CI, nombre completo, edad, estudios a realizar, fecha y hora de inicio** (editable, precargada con ahora). Botones: *Volver* / **Empezar a calcular** → va **directo** a la captura |
| **Captura** | Barra superior fija con paciente, CI, edad, hora de inicio, estado y *Guardar*. Izquierda (≈55 %): hoja de captura densa. Derecha (≈45 %): **vista previa grande** del informe, con su propio scroll y botón de pantalla completa |
| **Pacientes** | Cabecera única **GESTIÓN DE PACIENTES**, de 56 px y título de 17 px (14 px en móvil), texto negro en claro y blanco en oscuro, relleno rojo tenue **sin viñeta**. ATRÁS reutiliza el botón de Nueva orden/Catálogo, icono y texto blanco; tema sólo con icono. Debajo, **NUEVO PACIENTE** rojo con texto siempre blanco, a la izquierda, sin repetir título. Tabla en mayúsculas y a la izquierda; datos sin negrita, encabezados en negrita, nombres sin comas. Cabecera agrupada **ACCIONES** sobre las celdas independientes NUEVA ORDEN, EDITAR y **FICHA (total de órdenes)**. FICHA conserva amarillo y texto negro en ambos temas. Sexo rellena toda la celda: azul para M y rosa para F, contenido centrado y en negrita, con tokens por tema. SOLO CON PENDIENTES en mayúsculas y casilla de 20 px. |
| **Papelera y reciclaje** | Cabecera única de 56 px: ATRÁS rojo con texto blanco, título centrado y en negrita, tema sólo con icono; relleno rojo tenue y sin viñeta. Aviso de trazabilidad y búsqueda en paneles compactos blanco hueso en claro. Tabla de auditoría desplazable horizontalmente, encabezados y datos alineados a la izquierda y en mayúsculas; el estado PAPELERA/RECICLAJE rellena toda su celda. Mantener el detalle del informe y el diálogo de justificación obligatoria; no alterar consultas, permisos ni operaciones de informes. |
| **Órdenes / Pendientes** | Tabla densa con filtros rápidos (Todas · Incompletas · Completas · Publicadas). La acción principal de la fila es **Continuar captura** |

## 3. Hoja de captura (fiel al Excel)

* Cada estudio es un bloque con encabezado (`Hemograma  9/12`) y filas de **28–32 px** de alto. En pantallas anchas los bloques se disponen en **columnas** (auto-ajuste, mínimo 420 px) como la hoja de Excel.
* Columnas: Parámetro · Resultado · Unidad · V. Ref. · Bandera. Los encabezados se muestran en mayúsculas y los resultados y textos se alinean a la izquierda, tanto en captura como en el informe.
* Calculados: fondo gris claro, solo lectura, con el valor o "No calculable".
* Valores por defecto: insignia "Sin confirmar" y botón único *Confirmar valores por defecto*.
* Los mensajes de estado dentro de celdas de salida se muestran en mayúsculas y cursiva. Las banderas ocupan toda su celda con el color correspondiente, manteniendo visible también su texto.
* Los campos numéricos aceptan `.` o `,` decimal y agrupan miles/millones al escribir; el valor enviado al backend conserva el decimal y no incluye agrupación.
* La vista previa se actualiza automáticamente tras una pausa breve al escribir. Muestra páginas Carta de la plantilla oficial, con membrete y contenido a partir de 38 mm del borde superior. Su única acción es **Pantalla completa** (cerrar con `Esc`); impresión y descarga pertenecen al informe oficial vigente.
* El dock inferior muestra los nombres de estudios asignados y disponibles en mayúsculas, con pestañas ampliables al pasar el cursor. Los controles laterales son flechas azul claro para navegar entre estudios asignados.
* Vacíos y valores por defecto sin confirmar no ocupan filas en el informe; cero capturado y «No calculable» por regla conservan su fila.
* En inmunoserología: **Prueba · Captura · Unidad (si corresponde) · V. Ref. (solo cálculos) · Resultado**. No se muestran banderas. En PCR, FR y ASTO, Captura es un desplegable Negativo/Positivo a todo el ancho de la celda, sin rótulo Reactividad; al elegir Positivo, Reactivo y Dilución aparecen debajo en dos mitades separadas por una línea vertical. En `---` o Negativo esos controles no aparecen; la tabla no se ensancha. Resultado conserva espacio para que los mensajes no se corten ni envuelvan. Al elegir sensibilidad propia, el campo numérico reemplaza el selector de reactivo y un icono de ajustes permite volver al estándar; PCR conserva su factor de dilución 1/n independiente. WIDAL conserva su disposición de Reactividad y Dilución. En el grupo titulado **SEROLOGIA**, los tres análisis cualitativos muestran **Muestra · Método** entre Prueba y Captura. Las selecciones cualitativas no tienen Unidad ni V. Ref.; el informe elimina también la columna Captura y conserva Prueba, Resultado, Muestra y Método para SEROLOGIA. **CHAGAS** es otro subestudio seleccionable.
* En **Grupo sanguíneo**, dentro de Coagulograma y Grupo Sanguíneo, la captura usa **Parámetro · Captura · Resultado**, siguiendo la tabla cualitativa de Inmunoserología. Grupo y Factor RH tienen un único selector en Captura con sus opciones del catálogo; Resultado aparece al final, en solo lectura. No se muestran Unidad, V. Ref. ni Bandera en esta sección. La vista previa y los nuevos informes muestran sólo Parámetro y Resultado; los informes publicados conservan su presentación histórica.
* En **Coagulación**, la columna Unidad es un campo de texto editable en las seis filas, incluido INR. Se muestran inicialmente las unidades del catálogo (`min`, `seg`, `%`) y el campo de INR vacío. En EGO se editan las unidades de MICROSCÓPICO; en Proteinograma se editan las unidades de los parámetros con unidad de catálogo (`g/dl`), incluida Globulina. Las ediciones y el borrado explícito de una unidad se conservan al reabrir el borrador y se reflejan en la vista previa y el informe; no convierten resultados. El resto de columnas mantiene su orden y comportamiento.
* V. Ref. se puede editar por orden en un diálogo centrado con límites inferior y superior y una unidad opcional. En captura, vista previa e informe se presenta como `inferior - superior unidad`; el valor personalizado se resalta en amarillo en captura, sin una insignia "Modificado". La edición no cambia el cálculo de las banderas.
* La opción inicial `---` significa campo sin usar. Los campos sin usar permanecen disponibles en captura, pero no aparecen en el informe ni bloquean por sí solos su publicación. No se precargan resultados negativos del catálogo. PCR, FR y ASTO negativos imprimen sólo «Negativo»; sus reactivos y referencias no se imprimen.
* EGO usa tablas propias por sección. FÍSICO presenta Parámetro · Resultado; QUÍMICA presenta Parámetro · Captura · Resultado: Captura es un desplegable de las opciones del catálogo y Resultado contiene la selección formateada (`30 mg/dL (+)`, `15 mg/dL (Trazas)`, etc.), pero se mantiene editable como texto libre. Borrar Resultado lo deja vacío y también limpia la selección. MICROSCÓPICO presenta Parámetro · Resultado · Unidad editable, sin V. Ref. ni Bandera. El informe conserva su presentación definida para cada sección. El antiguo campo `Otros` no aparece en la tabla: la nota del estudio sugiere `OTRO:` al recibir foco y sólo se guarda cuando el usuario escribe contenido.
* Las notas de cada estudio se etiquetan **NOTAS SOBRE EL ESTUDIO** y la observación final de la orden **CONCLUSION**; no cambian los campos ni contratos de guardado.
* Parasitología es un estudio independiente con Helicobacter pylori (heces), Sangre oculta en heces, Moco fecal y Coproparasitológicos simple y seriado. Las selecciones cualitativas se presentan como Parámetro · Resultado, sin Unidad, V. Ref. ni Bandera. Inmunoserología también ofrece los subestudios cualitativos de H. pylori en suero y heces y Sangre oculta en heces. Los perfiles Cardíaco y Pancreático son independientes; sus campos numéricos utilizan el mismo editor de referencias y banderas que Química. En Perfil Cardíaco, Troponina se presenta separada con solo Parámetro y Resultado; CPK, CK-MB y LDH conservan sus columnas numéricas.
* Serología es un estudio independiente. Su sección PERFIL TOXICOLOGICO presenta las pruebas AMP, BZD, COC, M-AMP y THC en una tabla Prueba · Método · Muestra · Resultado. Método es Inmunocromatografico, Muestra es Orina y Resultado permite Negativo/Positivo; no muestra Unidad, V. Ref. ni Bandera.
* Moco fecal se captura como lista de diez filas con dos celdas por fila: nombre del campo y texto libre, sin límite de caracteres. Las entradas multilínea crecen hasta 96 px y ofrecen desplazamiento para textos extensos, conservando la densidad de la hoja. Se reutiliza la captura y su guardado; los nombres, orden y formato proceden del catálogo backend. Vista previa e informe muestran las mismas dos columnas, omitiendo filas vacías.
* Curva de tolerancia presenta una tabla única de cinco tomas (hora, glucosa medida y unidad fija) y una gráfica SVG amplia con eje temporal continuo, horas reales marcadas y cuadrícula vertical en cada toma; el eje Y se muestra de 0 a 200 mg/dL en intervalos visuales de 20. Arrastrar un punto actualiza la hora/glucosa de su fila con la precisión configurada; «Restablecer» vuelve a los valores de la captura justo antes del primer arrastre. El detalle del punto se muestra al enfocarlo con teclado sin desplazar la gráfica; al pasar el cursor se usa el tooltip del punto. La tabla y el informe usan esos mismos campos y valores; la línea institucional mantiene color y grosor en impresión. Valores fuera de la escala se indican en el borde sin alterarse. Una toma sin hora o glucosa interrumpe el trazo; fechas por fila sólo aparecen si no hay fecha del estudio o si se debe aclarar un cruce de medianoche.

* Coproparasitológico simple muestra sólo el resultado de texto libre bajo el título del subestudio, sin repetir el nombre del campo ni Unidad, V. Ref. ni Bandera. Seriado utiliza Muestra · Fecha · Hora · Turno · Resultado. Las tres primeras filas permanecen; «+ Añadir muestra» incorpora la siguiente y el icono de eliminar aparece junto al resultado sólo en filas añadidas. El turno se elige entre MAÑANA, TARDE y NOCHE. El resultado ofrece en gris «No se observan formas parasitarias»: Enter o Espacio acepta la sugerencia y cualquier tecla escrita captura texto propio en lugar del placeholder. No se precarga ni guarda la sugerencia sin una de esas acciones. Una fila necesita fecha y resultado para aparecer en vista previa o informe; hora y turno son opcionales. Las filas vacías o incompletas se omiten y no bloquean otros resultados publicables. La vista previa y el PDF muestran fecha y hora en la misma columna y el turno sólo si alguna muestra lo tiene.

## 4. Color y banderas (a los bioquímicos les gustó: se conserva)

| Estado | Color de fondo | Texto/icono (obligatorio) |
|---|---|---|
| **ALTO** | rojo claro `#FEE2E2` | **`▲ ALTO`** |
| **BAJO** | azul claro `#DBEAFE` | **`▼ BAJO`** |
| **NORMAL** | verde claro `#DCFCE7` | **`NORMAL`** |
| Sin confirmar | ámbar claro `#FEF3C7` | `Sin confirmar` |
| Error de validación | rojo `#FECACA` + borde | icono + mensaje |

Nunca se comunica algo **solo con color**. Contraste de texto ≥ 4.5:1.

## 5. Tokens de diseño (CSS variables, un solo archivo)

* Tipografía: sistema (`system-ui`), base **14 px**, tablas 13–14 px, títulos 16–18 px.
* Espaciado en múltiplos de 4 px; relleno de celda 4–6 px; radio de borde 4 px.
* Página y menú lateral blancos en claro (`#FFFFFF`) y negros en oscuro (`#000000`); paneles, entradas y tablas usan grises neutros, sin tintes crema ni rosados. Los colores categóricos exactos de estudio `--study-color-*` son una excepción semántica aprobada y se reutilizan en Nueva orden y estadísticas. El rojo/vino se reserva para botones, iconos, viñetas y acentos de jerarquía. En oscuro, entradas y marcos son más claros que el fondo.
* Se conservan los colores semánticos: Bajo azul, Normal y guardado correcto verdes, pendientes ámbar, errores y Alto rojos. Cada uno tiene tokens de texto y fondo para ambos modos. Inmunoserología conserva el rosa claro en borde y check de las selecciones de subestudios, sin rellenar de rosa la tarjeta. Sin degradados ni sombras grandes.
* Foco visible en todo elemento interactivo (contorno de 2 px).
* Encabezados de todas las tablas de pantalla: fondo gris neutro `--grid-heading` (`#EEEEEE` en claro y `#262626` en oscuro), texto negro/blanco según tema, mayúsculas y negrita. Cada celda `th` conserva borde de 1 px `--grid-line`, igual que el contenido. Hover y foco no convierten el gris del encabezado en rojo/fucsia. Los PDF oficiales conservan su propia plantilla.
* Listados de pacientes, órdenes, informes, papelera, usuarios, catálogo, perfiles y trazabilidad: tablas con divisiones horizontales y verticales. En tablas de resumen, los valores numéricos y columnas de acción se alinean a la derecha; encabezados y datos textuales, a la izquierda. **Excepción: la tabla Recientes de Inicio alinea todo a la izquierda y presenta su texto en mayúsculas.** Las tablas de captura clínica conservan sus alineaciones descritas en §3. Excepción: las filas del desplegable de pacientes en Nueva orden se alinean a la izquierda y la fila completa selecciona al paciente. Los rellenos de estado van en las celdas `th`/`td`, no en insignias o recuadros flotantes.
* Nombres de secciones, menú y acciones rápidas de Inicio en mayúsculas mediante presentación CSS; se conserva el texto de los datos y nombres propios.
* Transiciones de interacción ≤ 150 ms. La selección de estudios se amplía al pasar el cursor o enfocar por teclado, sin desplazar celdas ni cambiar la selección. Los SVG LABMET conservan su geometría original; las variantes optimizadas recorren el circuito completo con una sola capa animada a 15 pasos por segundo.

## 6. Microcopy

Español claro y corto. Botones con verbo: *Continuar*, *Empezar a calcular*, *Guardar ahora*, *Descartar borrador*. Errores: qué pasó + qué hacer. Estados de guardado visibles: "Guardando…", "Guardado a las 14:32", "Error — reintentar".

## 7. Prohibido

Emojis como iconos · texto de desarrollo visible · tarjetas con más de 16 px de relleno · carruseles/animaciones ajenas a §9 · pantallas intermedias que no aporten datos · formularios más largos que la pantalla · modales dentro de modales · `localStorage`/`sessionStorage`.

## 8. Qué NO usar

La carpeta `.agents/skills/` **no se usa** en este proyecto (estilos genéricos y contradictorios). Si algo no está en esta guía, se elige la opción más sobria y se registra en `docs/SUPUESTOS.md`.

## 9. Informe oficial y cargas

* La firma del responsable con prefijo **LIC.**, sin matrícula, permanece al pie de todas las páginas. Los estudios caben completos antes de la zona de firma o empiezan en otra hoja, según `docs/DECISIONES.md` §18.
* Fecha, hora de toma y hora de entrega se presentan por separado. No se imprimen hashes ni versiones en el documento.
* Mientras se descarga el documento se muestra el indicador LABMET junto al texto de carga. No se monta una versión HTML anterior como respaldo visual.
* Por solicitud del usuario (21/11/2026), login, Inicio, menú y cargas usan los SVG animados proporcionados en `RECURSOS`, copiados a `frontend/public/branding/`. El frontend funciona sin esa carpeta de origen. No se recrea la marca en otro componente ni con efectos CSS que simulen el recurso.
* Login presenta el recurso LABMET grande y centrado sobre un fondo sólido que sigue el tema; el panel semitransparente sin desenfoque queda arriba a la izquierda, sin franja roja, e incluye el saludo institucional y el escudo SVG del Hospital Metodista. Los campos mantienen contraste y énfasis visible al enfocarlos. En pantallas pequeñas el recurso se ajusta al viewport. Inicio y menú conservan su proporción y siguen el tema activo, incluido el cambio manual. La marca usa el cuerpo rojo original en claro y un cuerpo plateado opaco en oscuro, con circuito y brillo optimizados. Se eliminan los halos y contornos anchos translúcidos para mantener bordes nítidos. El menú usa la variante estática para evitar una animación permanente durante el trabajo clínico.
* La carga usa la geometría y el color rojo originales con una sola capa de circuito en ambos temas, en el espacio de la tarea. La creación de orden incluye un indicador compacto. `prefers-reduced-motion` desactiva las animaciones internas de los SVG y la ampliación tipo dock de la selección de estudios y las pestañas de captura.
* La identidad del acceso, Inicio, menú y favicon es LABMET. El logo del Hospital Metodista se copia a `frontend/public/branding/` para el login; los membretes oficiales permanecen en sus recursos del backend.

## 10. Catálogo y desempeño

* Catálogo tiene su propia ruta y entrada de menú, independiente de Pacientes. Su primer bloque ocupa toda la fila: relleno rojo tenue, Atrás rojo con texto blanco, título centrado y en negrita, y control de tema sólo con icono. No se repite «Catálogo clínico» debajo. Los estudios se agrupan en secciones desplegables y sus campos se consultan bajo demanda; cada estudio conserva su color y muestra el número de campos y subestudios disponibles. Los encabezados «PERFILES PREDEFINIDOS» (rojo) y «PERFILES PERSONALIZADOS» (azul) llevan acento y relleno tenue. Cada perfil muestra su número de estudios entre paréntesis y un ticker con los estudios que lo componen. Los perfiles predefinidos conservan el desplegable y muestran sus campos al abrirse. Los perfiles personalizados usan un listado plano; pulsar el nombre abre el editor y los botones de edición/eliminación llevan iconos. Al borrar los subestudios de Inmunoserología se conservan los demás estudios y selecciones de la orden; si Inmunoserología queda sin subestudios no se incluye en el payload.
* Nueva orden conserva la secuencia Hemograma, Coagulograma, Química Sanguínea, Electrolitos, Perfil Lipídico, Hepatograma, Proteinograma, EGO, Perfil Cardíaco, Perfil Pancreático, Parasitología, Curva de Tolerancia, Serología e Inmunoserología. Cada tarjeta usa un ticker con los campos devueltos por el catálogo. La paleta exacta para categorías —también disponible para los gráficos de estadísticas— es: Hemograma `#3b82f6`, Coagulograma `#ef4444`, Química `#f97316`, Electrolitos `#06b6d4`, Perfil Lipídico `#8b4513`, Hepatograma `#8b5cf6`, Proteinograma `#3b82f6`, EGO `#eab308`, Perfil Cardíaco `#ef4444`, Perfil Pancreático `#f97316`, Parasitología `#84cc16`, Curva `#06b6d4`, Serología `#22c55e` e Inmunoserología `#ec4899`. Los perfiles predefinidos usan rojo (`#ef4444`) y los personalizados azul (`#3b82f6`), incluso en el catálogo. En Nueva orden, los estudios llevan su cuadrado de color a la izquierda y los perfiles no llevan marcador individual; la paleta también aparece en bordes y rellenos de interacción. Los tokens se adaptan al tema.
* Inicio: `frontend/src/components/Layout.tsx` controla la cabecera y los acentos de icono/selección del menú lateral; `frontend/src/features/home/HomePage.tsx` controla el saludo, accesos rápidos y tabla Recientes; `frontend/src/index.css` centraliza los estilos y reutiliza `--study-color-*`. La confirmación de estudios de Nueva orden reutiliza esos colores en `frontend/src/features/ordenes/NuevaOrdenPage.tsx`. Estos ajustes no cambian contratos del backend. Para roles que no supervisan, Inicio combina la consulta predeterminada de órdenes (incompletas/completas) con una consulta explícita de `PUBLICADA`, deduplica por ID y conserva las 15 más recientes; la ruta del backend ya permite ese filtro y no requiere cambios. El saludo `BIENVENIDA` sigue el texto solicitado; el modelo actual de usuario no incluye sexo para hacerlo condicional.
* Estadísticas de desempeño presenta filtros de período de inicio, responsable (ADMIN) y tiempo de respuesta, indicadores, barras de volumen, gráfico circular de estados y actividad por día o semana. Los colores responden al tema. Las cantidades y leyendas acompañan a todos los gráficos; se ofrece detalle tabular desplegable.
* Los gráficos usan agregados del backend, sin cifras ficticias ni estados decorativos. Una consulta vacía muestra ceros de conteo y tiempo «Sin datos». La definición del período y de primera entrega se muestra en pantalla. Los permisos y las reglas de conteo se describen en `DECISIONES.md` §19.

## 11. Mapa de configuración frontend y límites de cambio

La referencia visual es `docs/ORDENES NUEVOS.html`; describe jerarquía, orden y paleta, pero **no se carga en tiempo de ejecución**. La pantalla real se configura en estas rutas:

| Ruta | Responsabilidad |
|---|---|
| `frontend/src/App.tsx` | Registra `/ordenes/nueva`, la envuelve en autenticación y define el rol permitido. No cambiar permisos para un ajuste visual. |
| `frontend/src/components/Layout.tsx` | Cascarón común y cabecera de Nueva orden; oculta la barra genérica en Catálogo para que la página presente su cabecera con Atrás, título centrado y control de tema. |
| `frontend/src/features/ordenes/NuevaOrdenPage.tsx` | Estructura visual, búsqueda/selección de paciente, perfiles, estudios y confirmación. El limpiado de Inmunoserología afecta solo sus subestudios; no cambia el contrato del payload. |
| `frontend/src/features/ordenes/presentacionNuevaOrden.ts` | Orden de estudios y textos ticker; sus pruebas están en `frontend/tests/presentacionNuevaOrden.test.mjs`. |
| `frontend/src/features/ordenes/seleccionNuevaOrden.ts` | Validación de selección y armado de códigos para el payload, incluida la compatibilidad con Parasitología legada; probado en `frontend/tests/seleccionNuevaOrden.test.mjs`. |
| `frontend/src/features/catalogo/CatalogoPage.tsx` | Cabecera propia, secciones y colores del catálogo, listado de perfiles y vista separada para crear/editar; conserva las llamadas API existentes. |
| `frontend/src/components/EstudiosPerfil.tsx` | Contenido de estudios/grupos en perfiles y presentación del nombre de perfil sin prefijo redundante. |
| `frontend/src/features/ordenes/OrdenDetallePage.tsx` | Presenta el nombre del perfil en la orden sin alterar el valor guardado. |
| `frontend/src/index.css` | Única hoja global: tokens en `:root` y `[data-theme="dark"]`, reglas comunes y overrides acotados por `.lis-new-order-page` y `.lis-catalog-page`. Aquí viven la geometría, los colores y los estados visuales. |
| `frontend/src/api/pacientes.ts` | Tipos y funciones frontend para listar, consultar y crear pacientes. |
| `frontend/src/api/catalogo.ts` | Tipos y funciones frontend para estudios, perfiles de catálogo y perfiles rápidos. |
| `frontend/src/api/ordenes.ts` | Tipos y función de creación de orden; el contrato se consume desde la página, no se redefine para maquetar. |
| `frontend/src/api/client.ts` | Cliente HTTP compartido del frontend. |
| `docs/UX_GUIDE.md` | Especificación visual y reglas de consistencia para siguientes pantallas. |

### Jerarquía y reglas reutilizables

1. **Cabecera:** Nueva orden usa la de `Layout.tsx`; Catálogo la define en `CatalogoPage.tsx` y oculta la barra genérica. Ambas llevan Atrás a la izquierda, título centrado y en negrita y tema a la derecha, sin texto auxiliar junto al icono del tema. El relleno rojo tenue ocupa toda la fila y el botón Atrás va relleno en rojo con texto blanco.
2. **Bloques principales:** Datos de la orden → Asignar estudios. El acento rojo de 5 px pertenece al bloque, no a cada campo.
3. **Subbloques:** Perfiles rápidos → Estudios. Mantienen su propio acento de jerarquía. Cada estudio muestra un cuadrado de color junto al título; las tarjetas de perfiles no llevan marcador ni franja lateral. Ambos conservan su control funcional, borde fino y relleno interior de color al interactuar.
4. **Campos:** etiquetas y contenido alineados a la izquierda; Paciente, Médico solicitante y Pieza comparten peso, color y altura. Tocar o enfocar el buscador despliega la tabla debajo del campo, sin botón de flecha separado ni superposición.
5. **Tablas para módulos futuros:** alinear a la derecha los números/acciones cuando sean columnas de resumen; conservar texto y nombres a la izquierda. Las capturas clínicas siguen §3. Aplicar fondos de estado directamente a `td`/`th` y usar `--grid-heading`, `--grid-line` y `--grid-stripe`; no simular el relleno con badges redondeados. Centrar únicamente títulos o valores cuyo significado lo requiera, no toda tabla por defecto.
6. **Tipografía y tema:** títulos de estudios y perfiles en peso medio (600), sin llegar a negrita pesada; reservar 800 para títulos de jerarquía. En Nueva orden usar radio de 2 px mediante el token local `--radius`. Usar `--text-main`, `--bg-card`, `--border-color` y los tokens semánticos, no colores de tema duplicados en JSX.

### Tokens de Nueva orden

En `frontend/src/index.css`: `--order-block-accent: #ef4444`, `--order-header-bg: #fef2f2`, `--order-header-text: #b91c1c`, `--order-profile-default: #ef4444` y `--order-profile-custom: #3b82f6`. Los colores por estudio se definen en los tokens `--study-color-*` y se detallan en §10. El tema oscuro redefine los fondos y textos semánticos; mantener esos tokens y evitar valores claros/negros codificados en los selectores de página.

### Flujo conectado sin cambios de backend

`NuevaOrdenPage.tsx` consume `pacientes.ts`, `catalogo.ts` y `ordenes.ts` a través de `client.ts`; `CatalogoPage.tsx` conserva las funciones API de `catalogo.ts`. Los cambios de disposición, alineación, viñetas y color se hacen en esos componentes y en las reglas acotadas de `index.css`; no requieren cambiar `backend/`, modelos, esquemas, migraciones, endpoints ni contratos. Si una futura pantalla requiere otra conducta de datos, tratarla aparte del rediseño visual. Validar frontend con `cd frontend && npm run test:frontend` y `cd frontend && npm run build`.


### Optimización LABMET y Pacientes (30/11/2026)

* `scripts/optimizar_marca.py` genera `*-optimized.svg` y `*-static.svg` desde los originales de `frontend/public/branding/`, sin cambiar sus trazados. Volver a ejecutarlo cuando cambien los originales. Las variantes eliminan la segunda capa de luz y conservan cuerpo y biseles; la revisión de luminosidad inferior recupera una franja de reflejo. Las originales permanecen disponibles.
* `MarcaLaboratorio.tsx` comparte el tratamiento de marca y cargas: recursos con URL estable, sin reinicio por ruta; versión estática fuera del viewport, con pestaña oculta o movimiento reducido. El menú usa siempre la versión estática temática. No se infiere capacidad del dispositivo por sistema operativo ni se guarda una preferencia en el navegador.
* En Pacientes, `Layout.tsx` controla la cabecera y `PacientesPage.tsx` controla la barra de creación, filtros y tabla. Los selectores `.lis-patients-*` de `index.css` aíslan el rediseño de otros módulos. Las rutas y condiciones de rol se conservan.
* Medición inicial aislada en Chromium headless con CPU ×4, SVG claro visible durante 4 s tras 3,5 s de estabilización: `TaskDuration` original/optimizado de 1,9469/0,3370 s a 190 px y 2,5530/0,2241 s a 700 px. Son tiempos de trabajo del renderer en ese ensayo, no porcentajes de CPU del equipo ni garantías de fluidez en hardware antiguo. La comprobación visual y la prueba en dispositivos físicos corresponden al usuario.

* Comprobación técnica de Pacientes con datos ficticios en Chromium: 320, 390, 768 y 1366 px sin desbordamiento de página; alineación y pesos tipográficos, cobertura del botón de celda, temas, apertura de alta/edición, destinos de ficha/orden, filtro de sexo y vista ADMIN correctos. Verificado también el intercambio estático/animado al entrar/salir de pantalla y al activar movimiento reducido. Sin excepciones JavaScript en ese ensayo; no sustituye pruebas en Safari/Firefox ni dispositivos físicos.

### Luminosidad y preparación responsive — revisión del 30/11/2026

**Ejecutado en animaciones:** circuito rojo (`#c11720` en claro, `#ff2b3b` en oscuro/carga), vuelta de 1,6 s frente a 2,4 s; una sola franja de reflejo con recorrido de 3,2 s. Se conserva el relleno gris claro del dibujo en claro. Se mantienen 15 pasos por segundo: aumentar la velocidad del recorrido no aumentó esa frecuencia. La geometría de la marca no cambia. Las variantes temáticas recuperan su franja original; la carga roja incorpora la misma franja recortada por su silueta. No se reintroducen las veinte capas de halo ni el dibujo de entrada. Las versiones estáticas y las pausas por visibilidad/movimiento reducido se conservan.

El color fijo del trazo no añade capas ni fotogramas. El reflejo sí añade pintura; limitar su actualización reduce trabajo pero no garantiza FPS ni consumo en cualquier dispositivo. La [guía de rendimiento de web.dev](https://web.dev/articles/animations-guide) explica por qué deben medirse pintura y composición, además del peso del SVG.

Medición del nuevo recurso claro en Chromium headless con CPU ×4, tras 3,5 s de estabilización y durante 4 s: `TaskDuration` de 0,4757 s a 190 px y 0,3233 s a 700 px. Referencias anteriores: 0,3370/0,2241 s sin reflejo; 1,9469/2,5530 s con el original. Son muestras aisladas de trabajo del renderer, no porcentajes de consumo total ni certificación en equipos físicos. Comprobación XML de seis variantes: paths/viewBox originales intactos; una franja y veinte trazos de circuito en cada animada; sin esas capas móviles en las estáticas. La compilación frontend pasa, con aviso de bundle JS mayor de 500 kB. Comprobación de ejecución en Chromium: los tres recursos animados presentan el color esperado, circuito de 1,6 s y reflejo de 3,2 s; las versiones estáticas y `prefers-reduced-motion` dejan cero animaciones activas.

**Alcance responsive: análisis, todavía sin adaptación general.** Inventario de 64 archivos TS/TSX/CSS de `frontend/src`, incluidas 18 pantallas, más HTML, recursos y configuración. Las pruebas de Pacientes de la sección anterior no acreditan el resto de módulos ni otros navegadores.

La compatibilidad debe definirse por motor/versión, viewport, tacto/teclado y capacidad, además del SO. Un dispositivo antiguo con navegador actualizado no equivale a un navegador antiguo. Vite 6 instalado usa destinos JS `es2020`, Chrome 87, Edge 88, Firefox 78 y Safari 14; no hay `build.target` explícito. Estos destinos no garantizan todas las APIs y funciones CSS utilizadas: [Vite 6 distingue transformación de sintaxis y polyfills](https://v6.vite.dev/guide/build). La matriz mínima del producto sigue pendiente de acordar; no se instalaron polyfills ni dependencias nuevas.

Hallazgos concretos y prioridad:

| Prioridad | Evidencia en archivos | Preparación pendiente |
|---|---|---|
| Alta | `src/index.css`: 6.294 líneas incluidas secciones comentadas; 26 bloques `@media` activos y 57 `!important`. `.lis-form-row` pasa de autoajuste a dos columnas; captura redefine varias veces alto/flex/overflow. | Consolidar reglas por componente antes de añadir excepciones. Verificar el estilo efectivo, no sólo contar breakpoints. |
| Alta | `Layout.tsx`: el menú expandido ocupa ancho del contenido; `.lis-sidebar` mantiene `100vh`, mientras el contenedor principal termina usando `100dvh`. No hay estrategia explícita de áreas seguras o teclado visual. | Definir menú móvil superpuesto accesible, alturas con fallback y acceso a acciones con teclado/barras móviles. No asumir que cambiar todos los `vh` por `dvh` resuelve el teclado. |
| Alta | `PacienteFormModal.tsx`: formulario directo dentro de tarjeta con máximo `90vh` y `overflow: hidden`; el formulario no usa el cuerpo desplazable del modal. Filas globales de dos columnas. | Comprobar que Guardar/cerrar y el campo enfocado sean accesibles con teclado móvil, paisaje y zoom. |
| Alta | `CapturaResultadosPage.tsx`, `ModalCapturaHelpers.tsx`, `VistaPreviaInforme.tsx`: dos paneles y scrolls independientes; tabla base de mínimo 520 px. `SeccionInmunoserologia.tsx` puede requerir 640 px. | Diseñar disposición móvil de captura y acceso explícito a vista previa; conservar las columnas clínicas y scroll local. Validar dock, guardado, publicación y modales con teclado abierto. |
| Alta | `ConsultaInformesPage.tsx`: tabla directamente dentro de `.lis-table-card`, que tiene `overflow: hidden`, sin `.lis-table-responsive`. Su CSS usa flex sin ajuste de línea propio para paginación/cabecera del visor. | Evitar recorte de columnas; adaptar controles, foco y cierre del diálogo. Conservar las restricciones del canal de consulta. |
| Alta | `InformeDetallePage.tsx`: PDF vigente en iframe, impresión mediante `contentWindow.print()` y descarga por blob. | Comprobar visor, descarga e impresión en navegadores reales de escritorio y móviles. Cualquier alternativa debe servir el documento oficial autorizado. |
| Media | `TemaProvider.tsx` y `MarcaLaboratorio.tsx` usan `MediaQueryList.addEventListener`; CSS usa `color-mix()`, `:has()`, máscaras y `dvh`. | Contrastar con navegadores mínimos y preparar fallbacks específicos cuando haga falta. Compilar no prueba soporte CSS. |
| Media | Nueva orden y modales conservan filas inline de dos columnas y controles de 30–34 px; captura usa texto de 12–13 px en numerosos campos. | Validar legibilidad/zoom al enfocar en iOS, superficie táctil y fechas/horas. Mantener densidad de escritorio sin comprimir móvil hasta volverlo ilegible. |
| Media | `EntradaResultadoNumerico.tsx` ya usa `inputMode="decimal"`. `CurvaToleranciaCaptura.tsx` ya usa Pointer Events/captura del puntero; puntos visibles de radio 4–5. | Probar teclados Android/iOS, coma/punto, borrado/cursor y arrastre sin bloquear el scroll normal; ampliar área interactiva de puntos sin alterar datos. |
| Media | `App.tsx` importa anticipadamente todas las pantallas; tickers de Catálogo/Nueva orden animan filas aunque queden fuera de vista. | Medir carga inicial y tickers; valorar carga por ruta y pausa por visibilidad como trabajos independientes. El bundle actual ronda 520 kB antes de gzip. |
| Despliegue | `Caddyfile` usa TLS con CA interna y compresión gzip. | Móviles y tabletas necesitan acceso a la red/nombre y confianza en la CA del laboratorio. No desactivar HTTPS como solución de compatibilidad. |

Inventario y revisión por familia:

| Directorio | Todos los archivos de código inventariados | Preparación |
|---|---|---|
| `src` | `App.tsx`, `index.css`, `main.tsx`, `vite-env.d.ts` | Entrada/rutas y CSS común: prioridad de base compartida; los tipos no requieren maquetación. |
| `src/api` | `auth.ts`, `catalogo.ts`, `client.ts`, `consulta.ts`, `estadisticas.ts`, `informes.ts`, `ordenes.ts`, `pacientes.ts`, `resultados.ts`, `usuarios.ts` | Sin maquetación: conservar contratos, errores, cancelación y permisos; comprobar red móvil lenta. |
| `src/api/generated` | `captura.ts` | Contrato generado: no editar para adaptar pantalla. |
| `src/components` | `EntradaResultadoNumerico.tsx`, `EntradaResultadoTexto.tsx`, `EstudiosPerfil.tsx`, `Icono.tsx`, `Layout.tsx`, `MarcaLaboratorio.tsx`, `MuestrasSeriadas.tsx`, `TemaProvider.tsx`, `VistaPreviaInforme.tsx` | Componentes compartidos: formularios, tablas, modales, marca, tema y visores requieren pruebas de entrada/viewport. |
| `src/features/admin` | `ConfiguracionSesionPage.tsx`, `UsuariosPage.tsx` | Formularios, rejilla mínima de 220 px, filtros, tablas y acciones pendientes de pruebas móviles. |
| `src/features/auth` | `AuthProvider.tsx`, `CambiarPasswordPage.tsx`, `LoginPage.tsx`, `RutaProtegida.tsx` | Login tiene breakpoint a 700 px; validar teclado/paisaje. Sesión ya contempla tacto/puntero/teclado y visibilidad; mantener su política. |
| `src/features/catalogo` | `CatalogoPage.tsx` | Rejillas y breakpoints existentes; validar editor, títulos largos, selecciones y tickers fuera de vista. |
| `src/features/consulta` | `ConsultaInformesPage.module.css`, `ConsultaInformesPage.tsx` | Tabla/visor/paginación: riesgos concretos en la tabla anterior. |
| `src/features/estadisticas` | `EstadisticasPage.tsx`, `GraficosEstadistica.tsx` | Breakpoints existentes; validar leyendas, controles y detalle tabular en ambas orientaciones. |
| `src/features/home` | `HomePage.tsx` | Breakpoint móvil y tabla desplazable; probar nombre largo, roles, quince filas y menú expandido. |
| `src/features/informes` | `InformeDetallePage.tsx`, `InformesPage.tsx`, `PapeleraPage.tsx` | Listados, barras, modales, PDF e impresión; necesitan pruebas por navegador. |
| `src/features/ordenes` | `CapturaResultadosPage.tsx`, `CurvaToleranciaCaptura.tsx`, `ModalCapturaHelpers.tsx`, `NuevaOrdenPage.tsx`, `OrdenDetallePage.tsx`, `OrdenesPage.tsx`, `SeccionGrupoSanguineo.tsx`, `SeccionInmunoserologia.tsx`, `presentacionNuevaOrden.ts`, `seleccionNuevaOrden.ts` | Pantallas/tablas clínicas y curva pendientes de adaptación general; helpers de presentación/selección no requieren cambios visuales ni de datos. |
| `src/features/ordenes/captura` | `controlSolicitudes.ts`, `estadoAutoguardado.ts`, `estadoCaptura.ts` | Control de solicitudes y estado, sin dimensiones visuales: conservar y ejecutar sus pruebas al adaptar consumidores. |
| `src/features/ordenes/ego` | `SeccionEgo.tsx`, `presentacionEgo.ts` | La sección requiere pruebas de celdas/selectores; el helper de presentación se conserva. |
| `src/features/ordenes/parasitologia` | `SeccionCualitativaParasitologia.tsx`, `presentacionCualitativa.ts` | La sección requiere pruebas de fechas/horas/texto; el helper de presentación se conserva. |
| `src/features/ordenes/serologia` | `SeccionPerfilToxicologico.tsx` | Tabla específica: revisar distribución sin alterar selección clínica. |
| `src/features/pacientes` | `PacienteDetallePage.tsx`, `PacienteFormModal.tsx`, `PacientesPage.tsx` | Listado probado en Chromium 320–1366 px; ficha y formulario no quedan acreditados por esa prueba. |
| `src/features/trazabilidad` | `TrazabilidadPage.tsx` | Filtros, tabla y datos extensos pendientes de pruebas por viewport/rol. |
| `src/utils` | `formatoNumerico.ts`, `formatoTexto.ts`, `roles.ts` | Formato de datos y roles sin maquetación; conservar lógica y tests. |


Fuera de `src` se revisaron `index.html`, `package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.ts`, `Dockerfile`, `Caddyfile`, los recursos `public/branding/` y su generador `scripts/optimizar_marca.py`. El viewport HTML está configurado; los SVG son escalables. Los ficheros de configuración no sustituyen pruebas de CSS/APIs en los navegadores objetivo.

Secuencia propuesta, todavía no ejecutada:

1. **Base compartida:** definir navegadores mínimos; consolidar CSS, menú móvil, viewport/teclado, áreas seguras, foco y tamaños táctiles. Preparar fallbacks sólo donde se necesiten.
2. **Formularios y listados:** Login, Inicio, Pacientes, Órdenes/Nueva orden, Catálogo, administración y trazabilidad; scroll local de tablas, textos largos, estados vacíos/carga/error y modales accesibles.
3. **Captura clínica:** hoja/vista previa, tablas específicas, dock, fechas, teclado numérico y curva táctil. Conservar columnas, datos y documento oficial. En móvil permitir el desplazamiento necesario para mantener legibilidad.
4. **Documentos y rendimiento:** visor oficial, descarga/impresión autorizadas, estadísticas y carga inicial; medir antes de introducir nuevas optimizaciones.
5. **Pruebas de respuesta:** automatizar Chromium, Firefox y WebKit con datos ficticios; CPU ×4 y red lenta. Probar teclado, reanudación, orientación y PDF en dispositivos físicos. El asistente verifica comportamiento y métricas; la aprobación visual corresponde al usuario.

| Entorno a comprobar | Tamaños de referencia | Verificaciones |
|---|---|---|
| Windows/Linux: Chrome, Edge donde proceda y Firefox | 1366×768, 1920×1080; zoom 200 % | Teclado, Tab/Enter/Esc, scroll y documentos. |
| Android: Chrome; Samsung Internet si forma parte del uso real | 360×800 y 390×844, ambas orientaciones | Teclado, coma/punto, tacto, carga lenta y reanudación. |
| iPhone: Safari | 375×667 y 390×844, ambas orientaciones | Teclado, barras dinámicas, áreas seguras y documentos. |
| Tableta Android/iPad con sus navegadores | 768×1024 y 820×1180, ambas orientaciones | Distribución, tacto, teclado externo y vista previa. |
| Prueba de esfuerzo del diseño | 320 px y ventanas bajas | Sin acciones inaccesibles ni recorte de datos; scroll local disponible. |

Emular tamaño o agente de usuario no equivale a ejecutar Safari/iOS ni acredita los sistemas físicos. La revisión actual identifica preparación y riesgos; no declara la interfaz globalmente responsive. Fuentes para la estrategia de compatibilidad: [Vite 6](https://v6.vite.dev/guide/build), [MDN: color-mix](https://developer.mozilla.org/en-US/docs/Web/CSS/color_value/color-mix) y [MDN: MediaQueryList](https://developer.mozilla.org/en-US/docs/Web/API/MediaQueryList/addListener).


### Corrección de contraste y Pacientes — criterio vigente del 30/11/2026

Esta indicación sustituye las propuestas anteriores de cuerpo gris y texto del botón Nuevo paciente dependiente del tema. La marca es enteramente roja, conservando el cuerpo del recurso rojo original, el circuito de 1,6 s y un reflejo de 3,2 s. El generador produce las variantes temáticas desde ese mismo original; las estáticas conservan ese cuerpo sin animación.

`frontend/src/index.css` es el punto compartido para contraste. Se corrigieron los selectores generales de `td:hover` y `td:focus-within`: sólo dibujan el contorno de interacción, sin reemplazar fondo ni texto de una celda semántica. El hover de fila sigue usando rojo tenue donde las celdas son transparentes; los rellenos de estado, acciones y sexo permanecen legibles. Los botones rojo/amarillo conservan sus pares de fondo/texto también con foco de teclado. No se simula una celda semántica mediante una insignia flotante.

Los campos de búsqueda y captura usan el par `--field-focus-bg` / `--field-text`: claro `#ffd5df` / negro; oscuro `#31131d` / blanco. Los selectores globales y el login dejan de imponer un color de texto fijo independiente del tema. La selección/hover de estudios y pestañas también usa los tokens del tema en vez de imponer un fondo rosa claro y texto oscuro en ambos modos.

Los botones de acción rojos y ATRÁS comparten `--action-bg` (`#d12b40`), `--action-hover` (`#b72136`) y texto blanco. Los colores semánticos de estudios, errores, banderas y estados siguen siendo independientes. Cabeceras de bloques usan `--text-main` mediante `--order-header-text`.

El contador FICHA procede de `total_ordenes` en la API, nunca de `pendientes` ni del número máximo de orden; ver DECISIONES D2-12. Si un backend anterior todavía no devuelve ese campo, la interfaz presenta `FICHA (—)` en vez de inventar cero. No se agregan peticiones por cada paciente ni migraciones.

Verificación de esta corrección: 14 pruebas de API de Pacientes en PostgreSQL aislado `db_test/lis_test`, incluidas cantidad de órdenes publicadas/no publicadas, otros autores, cero, listado/detalle/edición y rechazo de acceso al contenido ajeno. Suite frontend y compilación correctas. Ensayo en Chromium con datos ficticios: cabecera de 56 px/título de 17 px, sin viñeta, mismos colores de ATRÁS y creación, ACCIONES con colspan 3 (1 para ADMIN), FICHA (4)/(0), dimensiones 320/390/768/1366 px sin desbordamiento de página. Pares de color de acciones, sexo, celdas semánticas genéricas/clínicas y campos enfocados con hover mantienen contraste ≥ 4,5:1 en ambos temas. Sin excepciones JavaScript en la ejecución aislada; la revisión de apariencia sigue a cargo del usuario.


### Criterio vigente: tablas grises y marca por tema (30/11/2026)

Esta indicación actualiza el criterio anterior de logo rojo en ambos temas. Inicio y Login muestran rojo en claro y plateado opaco en oscuro. La bienvenida queda sobre blanco en claro; se elimina el relleno hueso. Las cargas mantienen su recurso rojo. La columna Sexo de Pacientes conserva su relleno azul/rosa, ahora con contenido centrado y peso 700.

Las dos familias compartidas de tabla, `.lis-table` y `.lis-captura-tabla`, usan `--grid-heading` para el fondo opaco de sus encabezados, peso 700 o superior y bordes completos. En oscuro el token pasa de casi negro (`#090909`) a gris neutro (`#262626`). Los encabezados conservan ese fondo durante hover y foco; no heredan el tinte de las filas.

`optimizar_marca.py` deriva el recurso claro desde el SVG rojo original y el oscuro desde la geometría del SVG oscuro original. Conserva todos sus paths y viewBox; el cuerpo oscuro se rellena con plata opaca. Se retiran los grupos aura/br, contornos anchos translúcidos y biseles superpuestos; sólo queda un borde fino de 1,2 unidades SVG, veinte trazos finos de circuito y una franja de brillo recortada por la silueta. El degradado del cuerpo plateado representa metal, sin halo ni contorno difuminado. Los originales se conservan.

El desplazamiento del circuito se anima en el grupo `lights` y sus veinte trazos heredan las propiedades SVG. Hay dos animaciones activas por recurso (grupo de circuito y franja de brillo), en vez de veintiuna. Circuito de 1,6 s y brillo de 3,2 s, ambos a 15 pasos/s. Las versiones estáticas y movimiento reducido conservan cero animaciones. El Login reutiliza estos recursos y elimina `backdrop-filter: blur(2px)` del panel sobre el logo grande; mantiene su transparencia y controles.


Verificación de este criterio: compilación correcta; 12 combinaciones de las familias de tablas de los módulos comprobadas en Chromium en ambos temas, con encabezado gris, texto en mayúsculas/peso ≥700, borde de 1 px y contraste ≥4,5:1. Hover y foco conservan el gris. Sexo de Pacientes centrado con peso 700. Login real montado con autenticación ficticia: cambio de tema, mostrar/ocultar clave y validación de campos vacíos correctos; sin desbordamiento horizontal en 320/390/768/1366 px y sin excepciones JavaScript. La preferencia de movimiento reducido elige los recursos estáticos. Los SVG conservan paths/viewBox originales, sin halos ni filtros y con dos animaciones activas por recurso.

Medición de Login a 1366×768, CPU ×4 en Chromium headless, 3,5 s de estabilización y muestra de 4 s por tema: `TaskDuration` previo de 0,3291 s (claro) / 0,4175 s (oscuro); final con circuito agrupado de 0,3023 / 0,2723 s. Se registró también una muestra intermedia sin agrupar de 0,3794 / 0,3394 s: la variación impide presentar estos valores como porcentajes garantizados de ahorro. En las pruebas de escritura del montaje ficticio el protocolo de navegador confirmó inserciones en 4–8 ms; no es una medición de latencia táctil en equipos físicos. La comprobación de apariencia y fluidez en dispositivos reales corresponde al usuario.
