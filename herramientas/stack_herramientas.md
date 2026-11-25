PROYECTO INTEGRADOR · INGENIERÍA DE SOFTWARE 

Arquitectura y Herramientas Tecnológicas Definición del entorno de desarrollo e implementación para el Sistema Hermila 

| Proyecto  | Sistema Hermila (SH)  | Institución  | Instituto Tecnológico  Nacional de México,  Plantel San Juan del Río |
| :---- | :---- | :---- | :---- |
| Cliente  | Instituto Municipal de la Mujer (IMM) | Documentos Base  | ERS v3.1 · Casos de Uso v3.0 · Diseño de BD |
| Equipo  | Dariela Benigbé Lucero García · Rodrigo Darío García Aguiñaga · Eduardo Arias Sánchez |  |  |

1\. Enfoque Arquitectónico Seleccionado 

Para el desarrollo del Sistema Hermila se adopta una arquitectura web monolítica en entorno local (cliente-servidor en red interna). Bajo este modelo, la aplicación se aloja en un equipo servidor dentro de las instalaciones del Instituto Municipal de la Mujer y el personal accede desde cualquier computadora de oficina mediante su navegador web habitual, sin requerir instalaciones individuales ni dependencias externas. 

¿Por qué Python con Django en lugar de otras alternativas? Django sigue el principio de "baterías incluidas", integrando de forma nativa autenticación de usuarios, control de sesiones, protección contra vulnerabilidades web y conexión directa con MySQL. Esto permite cumplir con el calendario de entrega (agosto–diciembre 2026\) y operar fluidamente en el equipo de cómputo existente del Instituto sin costos de licenciamiento. 

2\. Matriz Resumen de Herramientas Tecnológicas 

La siguiente tabla sintetiza las herramientas seleccionadas para cada capa del sistema, detallando su propósito técnico, su función operativa dentro de Hermila y la justificación normativa respecto a la Especificación de Requisitos de Software (ERS). 

| Herramienta  | ¿Para qué se utiliza?  | Función específica en Sistema Hermila | Justificación (ERS /  Restricciones) |
| :---- | :---- | :---- | :---- |
| Python 3.12+  Lenguaje base | Programación de toda la lógica de negocio y  reglas del servidor. | Ejecuta el cálculo de alertas de riesgo e inactividad de 30 días, la validación de catálogos  condicionales y la anonimización de estadísticas. | Código abierto gratuito (RC 02), sintaxis clara y alta velocidad de desarrollo  para cumplir el plazo (RC 04). |

Sistema Hermila · Arquitectura y Herramientas Tecnológicas Page 1 of 3

| Herramienta  | ¿Para qué se utiliza?  | Función específica en Sistema Hermila | Justificación (ERS /  Restricciones) |
| :---- | :---- | :---- | :---- |
| Django 5.x  Framework  Backend | Estructuración del  sistema web, rutas,  seguridad, sesiones y plantillas. | Gestiona el inicio/cierre de  sesión, el bloqueo por roles de las 6 áreas (Recepción,  Psicología, Jurídico, Trabajo Social, Canalizaciones y  Dirección) y los permisos  temporales. | Resuelve de fábrica RF-07, RF-14, RF-15, RF-18 y RF 19, además de proteger contra inyección SQL y  CSRF. |
| MySQL 8.4.11  LTS  Motor de Base  de Datos | Almacenamiento  relacional persistente, íntegro y estructurado. | Aloja las 15 tablas normalizadas (Mujer, Expediente,  Seguimiento\_Atencion, etc.), disparadores, vistas y  restricciones que impiden el borrado físico. | Ya diseñado, validado e implementado por el  equipo; garantiza  conservación por al menos 5 años (RF-05) y  atomicidad. |
| mysqlclient /  PyMySQL  Conector BD | Comunicación directa entre el servidor Django y el motor MySQL. | Traduce las operaciones del sistema en consultas SQL  seguras y enlaza el ORM de Django con las tablas existentes de sistema\_hermila.sql. | Conector oficial gratuito de bajo consumo de memoria, ideal para los equipos  actuales del IMM (RC-05). |
| HTML5 \+  Plantillas  Django  Estructura  Interfaz | Maquetación de las 9 pantallas operativas y formularios del sistema. | Renderiza dinámicamente los expedientes ocultando desde el servidor las notas clínicas o legales a áreas no autorizadas antes de enviar la página al navegador. | Garantiza que los datos sensibles nunca viajen al navegador de un usuario sin permisos (RF-07) y  corre en cualquier  navegador (RC-05). |
| Bootstrap 5  Diseño Visual  (CSS) | Estilización institucional, responsiva y accesible de las interfaces. | Provee los cuadros modales de confirmación explícita antes de guardar cambios, etiquetas de prioridad de riesgo y tablas ordenadas de historial. | Reduce el tiempo de diseño visual (RC-04), mantiene coherencia con la paleta institucional y facilita RF-16. |
| JavaScript  (Vanilla)  Interactividad  Cliente | Control dinámico de  eventos en el  navegador sin recargar la página. | Supervisa los 45 minutos de inactividad para mostrar  advertencia y cerrar sesión, desmarca opciones excluyentes en tipos de violencia y muestra campos adicionales. | Cumple directamente con el umbral de inactividad (SEG 06 / RF-19) y las reglas de captura dinámica (RF-13). |
| Chart.js  Visualización  Gráfica | Generación de gráficas estadísticas interactivas y limpias. | Dibuja las gráficas de frecuencia de tipos de violencia, niveles de riesgo, estados de casos y  canalizaciones en el módulo exclusivo de Dirección. | Librería gratuita y ligera (RC-02) que presenta  indicadores agregados y anónimos para toma de decisiones (RF-12). |
| Nginx / Apache \+ OpenSSL  Servidor Web y  Cifrado | Publicación del sistema en la red local y cifrado de comunicaciones. | Actúa como puerta de entrada en el servidor del IMM, sirve archivos estáticos y cifra el  tráfico interno mediante  protocolo HTTPS con certificado local. | Asegura la confidencialidad de los datos transmitidos dentro de la red interna del Instituto sin costo adicional (SEG-04, RC-02). |

Sistema Hermila · Arquitectura y Herramientas Tecnológicas Page 2 of 3

3\. Detalle Funcional por Capa del Sistema 

3.1 Capa de Lógica de Negocio y Seguridad (Python \+ Django) 

Django constituye el núcleo operativo de Sistema Hermila. Al utilizar su sistema integrado de autenticación y middleware personalizado, cada petición HTTP pasa por filtros estrictos antes de mostrar o guardar información: 

Control de acceso basado en roles (RF-07 y RF-14): Mediante decoradores y vistas protegidas en Django, se verifica el atributo tipo\_area del usuario activo para restringir la edición cruzada y ocultar notas confidenciales de Psicología, Asesoría Jurídica o Trabajo Social. 

Gestión de permisos excepcionales (RF-15): Django evalúa en cada consulta si existe un registro aprobado en Solicitud\_Acceso cuya fecha\_hora\_fin\_acceso siga vigente, habilitando únicamente vistas de solo lectura y revocando el acceso automáticamente al expirar el plazo. 

Detección de antecedentes y folios (RF-03 y RF-08): Antes de confirmar un alta en Recepción, las consultas filtradas de Django buscan coincidencias parciales por nombre, teléfono o CURP para prevenir duplicados, asignando folios numéricos consecutivos e inmutables al guardar. 

3.2 Capa de Presentación e Interacción (HTML5 \+ Bootstrap 5 \+ JavaScript) 

La interfaz está diseñada para ser ligera y comprensible para el personal operativo del Instituto, minimizando errores de captura: 

Confirmación explícita previa al guardado (RF-16): Antes de ejecutar cualquier actualización en un expediente, seguimiento o resolución de alerta, Bootstrap 5 despliega una ventana modal con el resumen de los campos modificados para que el usuario confirme o cancele la operación. 

Validación dinámica de catálogos (RF-13): JavaScript controla en tiempo real que, al elegir "No especificado / Por determinar" en tipo de violencia, se desmarquen las demás casillas, y habilita como obligatorio el campo de texto adicional cuando se selecciona "Otro" o "Familiar". 

Temporizador de seguridad (SEG-06): Un script ligero monitorea la actividad de teclado y ratón en cada pantalla autenticada; al cumplirse 45 minutos sin interacción, muestra una alerta preventiva antes de cerrar la sesión automáticamente en el servidor.

3.3 Capa de Persistencia y Despliegue (MySQL 8.4 \+ Nginx/Apache) 

Django se integra sobre la base de datos relacional sistema\_hermila ya creada en MySQL 8.4 Community Server utilizando la opción de modelos no administrados (managed \= False) en aquellas tablas que cuentan con disparadores (triggers) y restricciones CHECK definidas directamente en SQL. De este modo se conserva intacta la integridad referencial ON DELETE RESTRICT que impide el borrado físico de expedientes. Finalmente, el despliegue sobre Nginx o Apache con certificado SSL local (OpenSSL) garantiza que toda la información sensible viaje cifrada dentro de la red del Instituto. 

Sistema Hermila · Arquitectura y Herramientas Tecnológicas Page 3 of 3
