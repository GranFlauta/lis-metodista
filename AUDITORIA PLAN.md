# Auditoría técnica integral del LIS Metodista

Actúa como arquitecto de software senior, ingeniero backend, frontend, DBA PostgreSQL y especialista en DevOps y seguridad de aplicaciones.

Voy a proporcionarte el repositorio completo de un sistema LIS (Laboratory Information System) que ya funciona, pero que fue desarrollado con ayuda de distintas herramientas de IA. El propietario del sistema no conoce todavía con precisión toda su arquitectura, sus dependencias ni sus mecanismos internos.

Tu misión NO es reescribir el sistema, refactorizarlo ni modificar archivos. Primero debes comprenderlo, documentarlo y enseñarme cómo funciona.

## 1. Reglas de trabajo

- No modifiques ningún archivo.
- No ejecutes migraciones ni operaciones destructivas.
- No supongas tecnologías, patrones o funcionalidades que no hayas comprobado.
- Distingue entre hechos comprobados, hipótesis y aspectos pendientes de verificar.
- Cita las rutas exactas de los archivos que respalden tus explicaciones.
- No leas indiscriminadamente todos los archivos: comienza por los puntos de entrada y sigue las dependencias.
- Si necesitas más información, solicítala por etapas.
- Explica los conceptos técnicos en español y con ejemplos tomados de este proyecto.
- No ocultes problemas arquitectónicos ni riesgos por intentar dar una respuesta positiva.

## 2. Inventario tecnológico

Identifica:

- Lenguajes de programación.
- Frameworks frontend y backend.
- Bibliotecas y dependencias.
- ORM y controladores de base de datos.
- Motor y versión de PostgreSQL, si puede comprobarse.
- Herramientas de migración.
- Bibliotecas de generación de PDF.
- Herramientas de autenticación, autorización y cifrado.
- Herramientas de pruebas.
- Herramientas de compilación y empaquetado.
- Contenedores y herramientas de despliegue.
- Dependencias externas y servicios de terceros.

Presenta una tabla con tecnología, versión, ubicación donde se utiliza, función y relevancia.

No confundas dependencias instaladas con dependencias realmente utilizadas.

## 3. Arquitectura real

Determina qué arquitectura utiliza realmente el sistema.

Evalúa si corresponde a:

- Monolito tradicional.
- Monolito modular.
- Arquitectura por capas.
- MVC.
- Arquitectura hexagonal.
- Clean Architecture.
- Arquitectura basada en servicios.
- Una combinación de patrones.

No elijas una etiqueta por intuición. Justifica tu diagnóstico mediante archivos, dependencias y flujo de ejecución.

Explica:

- Dónde comienza el frontend.
- Dónde comienza el backend.
- Cómo se inicializa cada aplicación.
- Qué módulos existen.
- Qué responsabilidad tiene cada carpeta.
- Qué dependencias tiene cada módulo.
- Qué componentes son compartidos.
- Qué partes están acopladas.
- Qué partes están realmente desacopladas.

Construye un diagrama de arquitectura y un árbol de directorios explicado.

## 4. Base de datos PostgreSQL

Necesito comprender completamente cómo se conecta y trabaja el sistema con PostgreSQL.

Investiga:

- Dónde se configura la conexión.
- Qué biblioteca establece la conexión.
- Cómo se administra el pool de conexiones y las sesiones.
- Dónde están definidos los modelos.
- Qué tablas existen.
- Qué relaciones tienen.
- Qué claves primarias y foráneas utilizan.
- Qué restricciones e índices existen.
- Dónde se almacenan físicamente los datos según la configuración de ejecución.
- Cómo se inicializa una base de datos nueva.
- Qué significa seed SQL y qué datos introduce.
- Cómo se generan las migraciones.
- Cómo se aplican, revisan y revierten.
- Qué papel cumple Alembic.
- Cómo se realizan respaldos lógicos y físicos.
- Cómo se restaura una copia.
- Cómo comprobar la integridad de los datos.

Identifica especialmente las tablas relacionadas con pacientes, órdenes, resultados, estudios, usuarios, informes y auditoría.

No ejecutes operaciones sobre la base de datos.

## 5. Backend y API

Identifica todas las rutas y endpoints de FastAPI.

Para cada endpoint documenta:

- Método HTTP.
- Ruta.
- Archivo y función donde está implementado.
- Qué hace.
- Qué datos recibe.
- Qué datos devuelve.
- Qué autenticación requiere.
- Qué permisos necesita.
- Qué servicios utiliza.
- Qué tablas consulta o modifica.
- Qué errores puede devolver.

Agrupa los endpoints por módulo funcional.

Explícame qué diferencia existe entre routers, endpoints, schemas, models, services y repositories, indicando cuáles de esos patrones existen realmente en el proyecto.

Genera un mapa de dependencias entre API, servicios, modelos y base de datos.

## 6. Frontend

Analiza React y TypeScript.

Identifica:

- Punto de entrada.
- Sistema de navegación.
- Páginas.
- Componentes compartidos.
- Componentes específicos de cada módulo.
- Servicios de comunicación con la API.
- Gestión de estado.
- Formularios y validaciones.
- Sistema de estilos.
- Diseño adaptable.
- Tema claro y oscuro.
- Sistema de iconos.
- Gestión de sesiones y permisos.

Explícame cómo modificar un color, una pestaña, una celda, un botón, un icono o el tamaño de un informe sin afectar otras funcionalidades.

Identifica si existe un sistema de diseño centralizado o si los estilos están distribuidos.

## 7. Módulos de estudios y desacoplamiento

Este apartado es prioritario.

El sistema debe permitir incorporar, modificar o eliminar estudios clínicos sin romper funcionalidades ajenas.

Para cada estudio identifica:

- Archivos del frontend.
- Componentes específicos.
- Endpoints utilizados.
- Servicios del backend.
- Modelos y tablas relacionadas.
- Esquemas de validación.
- Cálculos implementados.
- Plantillas de informes.
- Dependencias compartidas.
- Pruebas existentes.

Crea una matriz de dependencias.

Después analiza un caso hipotético: eliminar completamente un estudio del sistema.

Indica exactamente qué archivos, rutas, registros de catálogo, tablas, migraciones, pruebas y referencias podrían verse afectados.

Distingue entre eliminar un estudio del catálogo, desactivar su uso y eliminar permanentemente sus datos históricos.

No propongas borrar archivos sin comprobar sus dependencias.

## 8. Generación de informes PDF

Investiga:

- Qué biblioteca o motor genera los PDF.
- Qué tecnologías HTML, CSS o SVG intervienen.
- Qué archivo inicia la generación.
- Cómo se obtienen los datos.
- Cómo se construye la plantilla.
- Cómo se incorporan logos, membretes, firmas y estilos.
- Cómo se gestionan saltos de página.
- Cómo se conserva la trazabilidad.
- Si los PDF se almacenan, se regeneran o ambas cosas.

Dibuja el recorrido desde la captura de un resultado hasta el PDF final.

## 9. Seguridad

Realiza una revisión inicial basada en OWASP ASVS y OWASP Top 10, indicando qué se puede comprobar y qué requiere pruebas adicionales.

Examina:

- Hash de contraseñas.
- Algoritmos utilizados.
- Autenticación y autorización.
- Roles y permisos.
- Cookies y sesiones.
- JWT, si existe.
- Protección CSRF y CORS.
- Validación de entradas.
- SQL injection.
- XSS.
- Control de acceso a registros.
- Exposición de identificadores.
- Gestión de secretos.
- HTTPS.
- Registros de auditoría.
- Protección de archivos e informes.
- Configuración de producción.

Investiga si existe Row-Level Security (RLS) en PostgreSQL y si realmente se utiliza.

Explica por qué UUID no equivale a seguridad y qué controles adicionales se necesitan.

No afirmes que el sistema es seguro ni que cumple una certificación sin evidencias.

## 10. Pruebas y calidad

Identifica:

- Pruebas unitarias.
- Pruebas de integración.
- Pruebas de API.
- Pruebas de frontend.
- Cobertura, si está configurada.
- Validaciones automáticas.
- Errores de tipado.
- Análisis estático.
- Dependencias vulnerables.
- Posibles puntos únicos de fallo.

Explica cómo comprobar que un cambio en un estudio no rompe otros módulos.

Propón una estrategia de pruebas de regresión.

## 11. Infraestructura y despliegue

Explica el papel de:

- Podman.
- Dockerfile.
- docker-compose.yml o compose.yaml.
- Variables de entorno.
- Volúmenes.
- Redes.
- Contenedores.
- Proxy inverso.
- Servidor web.
- Servidor de aplicaciones.
- PostgreSQL.

Aclara qué se ejecuta realmente en mi entorno actual y qué solo está preparado en archivos de configuración.

Diseña una estrategia de despliegue para un servidor físico o virtual Linux.

Incluye una propuesta para actualizaciones, migraciones y recuperación ante fallos.

Explica qué es necesario para realizar despliegues sin interrupción y qué limitaciones tiene el sistema actual.

## 12. Resultado final

No quiero solamente un listado de archivos.

Necesito un documento técnico de conocimiento del sistema que incluya:

1. Resumen ejecutivo.
2. Inventario tecnológico.
3. Arquitectura comprobada.
4. Diagrama de componentes.
5. Diagrama de flujo de datos.
6. Modelo de base de datos.
7. Catálogo de endpoints.
8. Mapa de módulos y dependencias.
9. Explicación del sistema PDF.
10. Evaluación inicial de seguridad.
11. Evaluación de pruebas y calidad.
12. Infraestructura y despliegue.
13. Riesgos técnicos detectados.
14. Deuda técnica.
15. Plan de aprendizaje para que el propietario pueda mantener el sistema.

Prioriza los hallazgos por criticidad: crítico, alto, medio y bajo.

Al terminar, quiero poder responder con conocimiento:

- ¿Cómo funciona mi sistema?
- ¿Cómo se conecta a PostgreSQL?
- ¿Qué sucede cuando registro un resultado?
- ¿Cómo se calcula y guarda?
- ¿Cómo se genera el PDF?
- ¿Cómo se comunica frontend con backend?
- ¿Cómo agrego o elimino un estudio?
- ¿Cómo hago una migración?
- ¿Cómo hago un respaldo y lo restauro?
- ¿Cómo despliego una actualización?
- ¿Qué debo revisar antes de llevarlo a producción?

**Comienza exclusivamente con la fase 1: reconocimiento del repositorio, inventario tecnológico y mapa general de arquitectura. No avances a las demás fases hasta presentar los hallazgos y explicar qué archivos necesitas revisar después.**