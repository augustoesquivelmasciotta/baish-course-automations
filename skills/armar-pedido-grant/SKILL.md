---
name: armar-pedido-grant
description: Arma un pedido de Rapid Grant de BlueDot de punta a punta. Lee las métricas por edición y el catálogo de costos unitarios de Notion, deriva el monto pedido de la suma del desglose, redacta las 19 respuestas del form (el form de 2026-10) contra el spec de estilo, con los topes de largo del 2026-10-22, y crea la fila en "Grants de cursos" con el borrador marcado y listo para pegar en el form. No envía nada. Usar cuando el usuario quiera pedir un Rapid Grant, armar el pedido de funding de un curso, preparar una aplicación a BlueDot, o diga "pedido de <curso>".
---

# Armar un pedido de Rapid Grant

Ensambla un pedido a partir de las capas que ya existen, en vez de escribirlo de cero cada
vez. La skill redacta contra un spec destilado de los pedidos que BlueDot ya aprobó, deja el
borrador en Notion, y frena ahí: pegar en el form y enviar lo hace una persona.

**Pre-flight obligatorio:** leer `docs/rapid-grants-reference.md` (IDs de Notion, las cuatro
capas, condiciones del programa) y `docs/rapid-grant-style-spec.md` (reglas de redacción por
pregunta). Los IDs viven en el reference, no acá. Si un `fetch` falla, re-descubrir y
actualizar el reference.

**Regla que aplica:** `.claude/rules/grants-ciclo.md` (avisos cuando cambia el monto y cuando
BlueDot contesta).

## Invariantes

Valen para toda la corrida. El gate del Step 5 las verifica antes de escribir nada.

- **No se manda nada.** La skill deja el borrador en Notion. Pegar en Airtable y pasar
  `Estado` a `Aplicado` son pasos humanos.
- **Los números de cohortes salen de 📊 Métricas por edición.** Si un número no está en esa
  capa, se deja el hueco marcado. No se copia de un pedido viejo ni se estima: los pedidos
  viejos son justamente la fuente de las inconsistencias que esta capa vino a arreglar.
- **El monto pedido es la suma del desglose** (D8), redondeada al múltiplo de USD 50 más
  cercano. Nunca un número tipeado aparte.
- **No se fabrican hechos sobre personas ni sobre el contexto local.** Si una respuesta de
  nivel Curso necesita evidencia que no está en ninguna fuente, va marcada como hueco para
  que la complete una persona.
- **El Supporting Material es una sola página por pedido, de unas 500 palabras** (SM1 del spec).
  La compartida, las de cada curso y la de Córdoba quedan como archivo sin linkear; sus IDs
  siguen en el reference.
- **Largo y voz.** Cada respuesta respeta los topes de G5 del spec y la voz llana de G3. El
  conteo de palabras se hace con una herramienta (`wc -w`), no a ojo (#4).
- **Nunca nombres de postulantes privados.** Los perfiles de `Why you? Why now?` y de la página
  de apoyo van anonimizados. Un participante va con nombre solo con permiso explícito, nunca por
  haber respondido `canMentionName` (SM3, D83). El permiso se chequea en el gate del Step 5: la
  propuesta lista a cada persona que aparecería con nombre y el usuario confirma una por una.
- **Escrituras a Notion pasan por un gate único** (Step 5). Mostrar la propuesta no es
  aprobarla.
- **Todo lo que se crea se verifica** (Step 7). Un create que no devolvió URL es un fallo, no
  un éxito silencioso (#22).

## Step 1 — Resolver el alcance

Preguntar lo que no haya venido en el pedido del usuario:

- **Qué curso o cursos** cubre el grant, y **cuántas cohortes** de cada uno. Cada cohorte es
  de hasta 10 participantes (G7): más gente es otra cohorte, no una cohorte más grande.
- **Por cada cohorte: modalidad y facilitadorxs.** Se le piden a quien sea owner de cada curso
  con el mensaje de la tarea 1.2 Conseguir el funding de Template Curso Tasks V1. Si quien sea
  owner pasa horarios u opciones sueltas sin ese formato, no se interpretan: se le pide que lo
  complete, porque una lista de horarios puede ser varias cohortes o alternativas para una sola.
  De ahí salen la cantidad de pagos de facilitación (uno por facilitadorx por cohorte) y qué
  cohortes suman venue y café (solo las presenciales).
- **Si hay dudas, se pide por lo que cuesta más, nunca de más "por las dudas"** (D94). Una
  cohorte que se sabe virtual se presupuesta virtual; una de modalidad "no sé", presencial. Si la
  cantidad de cohortes depende de cuántas personas se anoten, se pide la mayor.
- **Cada cohorte lleva su código del protocolo:** P1, P2… las presenciales y V1, V2… las
  virtuales; las de modalidad "no sé" van como P. El desglose del Step 3 y el borrador nombran
  las cohortes con ese código (`TAIS P1`, `TAIS V1`), el mismo que después lleva el grupo de
  WhatsApp, así el pedido y la cursada hablan de las mismas cohortes.
- **Calendario**: cuándo arrancan y cuánto duran.
- **Quién firma** (las preguntas de nivel Persona salen de ahí).
- Qué roles se pagan además de facilitación, si hay alguno.

**Regla de agrupamiento (D7):** se agrupa por propósito y calendario compartidos, no por
monto. El tope de USD 20.000 no aprieta. Lo que ata es que un grant es un propósito, un
reporte de cierre y una ventana de hasta 12 meses, y cambiar el propósito después requiere
consentimiento escrito. Si el usuario quiere meter dos cursos que arrancan con tres meses de
diferencia, decirlo.

## Step 2 — Leer las capas

Cinco lecturas, las de Notion con los IDs del reference:

1. **Métricas por edición**, por SQL, todas las ediciones congeladas. Son el insumo de
   `What have you already done?`.
2. **Catálogo de costos unitarios**, por SQL, filas con `Estado = Vigente`. Las filas
   `Histórico` y `Referencia BlueDot` sirven para justificar, no para presupuestar.
3. **La plantilla** (`fetch`): las preguntas, sus textos de ayuda literales y el mapa de
   niveles. La plantilla todavía lleva las 18 preguntas del form anterior a 2026-10; el form
   vigente tiene 19 y el orden del spec ("El form nuevo"). Si difieren, manda el spec y se
   avisa en el Step 5.
4. **El último pedido del mismo curso**, si existe: fila de `Grants de cursos` con
   `Estado = Aprobado`. De ahí salen las respuestas de nivel Organización y Persona, y el
   punto de partida de las de nivel Curso (G12).
5. **Las postulaciones en ASTN** (ASTN MCP): las de esta edición, para la demanda (postulaciones
   contra asientos) y los perfiles anonimizados de `Why you? Why now?`. Si la edición todavía
   no tiene postulantes, las de la cohorte anterior del mismo curso. Se leen para describirlas,
   nunca para nombrarlas.

**Validar el scan (#23).** Si métricas devuelve cero filas del curso que se está pidiendo, no
es que el curso no tenga track record: puede ser que la edición no se haya cargado. Chequear
contra la página archivada de Supporting Material de ese curso antes de escribir "primera edición" en el
pedido.

## Step 3 — Armar el desglose y derivar el total

Una línea por ítem, con la cuenta a la vista cuando sale de una tarifa:

| Ítem | Unidad | Cantidad | Subtotal |
|---|---|---|---|
| Facilitación | <TARIFA>/h × <HORAS> h | 2 facilitadores × 2 cohortes (TAIS P1, TAIS P2) | <SUBTOTAL> |
| Café y medialunas | <COSTO> por persona por sesión × <PERSONAS> | 6 sesiones × 2 cohortes (TAIS P1, TAIS P2) | <SUBTOTAL> |
| Venue | <COSTO> por cohorte | 2 cohortes (TAIS P1, TAIS P2) | <SUBTOTAL> |

**Todo costo por cohorte se multiplica por la cantidad de cohortes del pedido:** facilitación,
venue y café. Dos cohortes de TAIS son dos venues, no uno. Una cohorte virtual no suma venue ni
café.

Después:

- **Sumar y redondear a USD 50.** Los ítems no se redondean, solo el total (D84). El total es el
  valor de `How much funding are you requesting?`.
- **Si el total pasa USD 5.000**, avisarlo: desde ahí BlueDot puede pedir gastos itemizados y
  hay que guardar comprobantes 3 años (§5.2). Cambia el trabajo administrativo posterior, no
  las chances de aprobación.
- **Si el total pasa USD 20.000**, frenar: excede el tope del programa.
- Si algún ítem no está en el catálogo, proponerlo como fila nueva del catálogo en el Step 5,
  con su unidad y su fuente. No meterlo suelto en el pedido.

## Step 4 — Redactar por nivel

El mapa de niveles de la plantilla dice de qué capa sale cada respuesta:

- **Organización**: se copian del último pedido aprobado, sin tocar. La única que se recalcula
  es `What have you already done?`, que se arma desde métricas.
- **Persona**: se copian, salvo que firme otra persona. La pregunta nueva `Where are you
  based?` va con `Buenos Aires, Argentina`, y `How are you connected to the BlueDot
  community?` es multi-select: se marcan las opciones que describen a quien firma.
- **Curso**: parten de la última respuesta aprobada del mismo curso y se recortan a los topes
  (G12, G5), se actualizan los hechos. Se escriben de cero solo si el curso nunca tuvo un
  pedido aprobado, y la fila lo deja marcado. Es donde el pedido se diferencia.
- **Pedido**: salen del Step 3 y del alcance. `Grant type` es `Community building`.

(El mapa de niveles de la plantilla es el del form anterior. Hasta que se actualice, las
preguntas nuevas del form de 2026-10 se ubican según este mapa.)

Reglas de redacción: las del spec de estilo, que cita de qué pedido aprobado sale cada una.
Tres que se saltean seguido:

- `Link to your work` lleva un solo link: la página de Supporting Material de este pedido
  (SM1). Nunca el link heredado de otro pedido.
- `Why you? Why now?` son hasta 5 viñetas (unas 100 palabras) que dicen por qué ESTA cohorte va a funcionar:
  la demanda en una línea, con un puntero al Supporting Material, que lleva las cifras (de ASTN)
  y los perfiles anonimizados de quienes ya postularon a esta edición o, si todavía no hay, de la
  cohorte anterior del mismo curso (SM1).
  Parte de la última aprobada del curso (G12), recortada. Si no hay evidencia verificable a
  mano, va el hueco marcado.
- `Tell us more about your project.` son unas 100 palabras: proyecta hasta 10 participantes por
  cohorte y el total de las cohortes del pedido; las cifras que la anclan van en el Supporting
  Material (G7, G14, SM1). Lo que se cuenta
  por persona en el Step 3 (café) va para 10 por cohorte.
- `What have you already done?` son 3 a 4 viñetas (unas 100 palabras): una con el total
  de BAISH (cohortes y participantes, de la capa de métricas, aceptados D3) y lo propio de este
  pedido. Sin lista por cohorte, sin frase de aviso de G11 ni puntero de cierre.
- `How does this reduce catastrophic risk` son 3 a 4 viñetas (unas 90 palabras), sin el
  bloque fijo de ventajas del presencial. `What would you do without this grant?` es una viñeta
  (unas 30 palabras). El presupuesto conserva la aritmética por ítem.
- Quedan los números, los resultados con nombre (solo con permiso, SM3) y los hechos
  concretos; salen los procesos, el origen de cada cifra y el tono argumental (G13).
- De `Tell us more` en adelante todo va en viñetas de oraciones cortas: cada viñeta abre con
  una oración que dice la idea, sin etiqueta en negrita, y sigue con el hecho y su link (G10).
- Ningún dato se repite entre respuestas: cada cifra, perfil o resultado va en la respuesta que
  le toca según la tabla de G14.
- **La página de Supporting Material** se redacta en este mismo paso, como sección de la fila:
  unas 500 palabras como máximo, en viñetas cortas y con nada que ya diga el form: BAISH en dos viñetas (colocaciones), cómo
  salieron las últimas cohortes según los reportes de feedback, qué aprendimos (también lo que no
  funcionó, sin compromisos no decididos) y el equipo, una línea por persona (SM1 a SM4). Si no
  queda nada más que BAISH y el equipo, el pedido no lleva página. Lo que no salga de ninguna
  fuente va como hueco.
- `How could we make this process better` lleva el aviso del reporte de impacto y los pedidos
  concretos a BlueDot que salen de los reportes de feedback.
- **Voz:** oraciones cortas, "we", sin flores. Si firma el coordinador, el borrador pasa por la skill
  `humanizer`; si firma otra persona, queda marcado para que lo reescriba con sus palabras.

Marcar cada respuesta con su procedencia: copiada, recalculada o escrita nueva.

## Step 5 — Proponer y confirmar (gate único)

Mostrar antes de escribir:

- El alcance en una línea, y el desglose con el total.
- Las 19 respuestas, cada una con su nivel, su procedencia y su conteo de palabras contra el
  tope, y el texto de la página de Supporting Material.
- Qué se copió textual y qué se escribió nuevo.
- Que ningún dato aparezca en dos respuestas (G14).
- Los huecos: lo que no pudo salir de ninguna fuente.
- Las personas que aparecerían con nombre en el pedido o en el Supporting Material, para que
  el usuario las confirme una por una (SM3, D83).
- Las filas nuevas propuestas para el catálogo de costos, si las hay.

Nada se escribe sin OK explícito. Si el usuario corrige una respuesta, la corrección puede
ser material para el spec de estilo: ofrecerlo al cerrar, no aplicarlo al vuelo.

## Step 6 — Crear la fila en Notion

Una fila nueva en `Grants de cursos`, no un duplicado de la plantilla:

- `Grant`: `<AAAA-MM> · <curso>, <alcance>` (mismo formato que las filas existentes).
- `Curso`: multi-select con todos los cursos que cubre.
- `Estado`: `En preparación`.
- `Solicitado`: el total derivado.
- `Supporting material`: la URL de la página de apoyo de este pedido (un solo valor, que es lo
  que acepta la propiedad). La misma URL va en la respuesta de `Link to your work`. Hasta que
  la persona cree y publique la página, queda vacía y la fila lo marca.
- `Request doc`: vacío (D1).
- Cuerpo: la estructura de la plantilla con las respuestas puestas.

**Un `update_content` por llamada.** Varios `content_updates` en una sola llamada pueden
fallar a medias y romper la página; ya pasó una vez y dejó una fila fantasma.

## Step 7 — Verificar y cerrar

Releer la fila creada con `fetch` y confirmar que las 19 respuestas están y que `Solicitado`
coincide con la suma del desglose redondeada al múltiplo de USD 50 más cercano (los ítems
conservan sus decimales, D84). Después, dejarle a la persona la lista de lo que falta:

- [ ] Crear la página de Supporting Material del pedido bajo `Pedidos de funding para Cursos`,
  publicarla con link público (SM6) y pegar su URL en la fila.
- [ ] Pegar las respuestas en el form limpio de Airtable y enviar.
- [ ] Pasar `Estado` a `Aplicado`.
- [ ] Mandar al owner del curso o al responsable local el total pedido y el link a la versión
  enviada (`.claude/rules/grants-ciclo.md`). Claude redacta el mensaje.
- [ ] Al enviarlo, Claude crea en SP la tarea "Revisar respuesta de BlueDot <RG-xxxx o nombre
  del pedido>" en el proyecto `Cursos` (id `jm4uDP68X940eaX8s1pt1`), con `dueDay` 14 días
  después de la fecha de envío. Se crea con `batch_update_tasks` y se relee con `list_tasks`
  para confirmar (mecánica en `<PLANNING_REPO>/setup-tecnico-sp.md` y
  `scripts/sp.py`).
- [ ] Cuando contesten: cargar `Efectivamente financiado`, pasar a `Aprobado` o `Rechazado` y
  compararlo con `Solicitado`. Claude crea en SP Today (`dueDay` de hoy) la tarea "Avisar a
  <owner o responsable local> el monto aprobado de <pedido>" y redacta ese mensaje. Revisar que
  el presupuesto local use el monto aprobado, no el pedido.
- [ ] Al reclamar por el portal: pasar a `Reclamado`.

## Qué no hace esta skill

- No envía el form.
- No crea ni publica la página de Supporting Material del pedido: la redacta en la fila y la
  crea y publica una persona. Tampoco edita las páginas de archivo (la compartida, las de cada
  curso, la de Córdoba).
- No carga métricas. Eso pasa al cerrar la edición (D6).
- No reclama el grant en el portal ni marca el reporte final.
