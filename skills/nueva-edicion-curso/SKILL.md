---
name: nueva-edicion-curso
description: Instancia una edición nueva de un curso de BAISH en el sistema 🪵 Projects + 📑 Tasks de Notion. Chequea el curso contra BlueDot, acuerda con el usuario los cuatro hitos de la edición (planificación, arranque y fin de cursada, cierre post-curso), crea el proyecto a partir del template "Course | [Course Name]", genera sus 38 tareas (6 fases + 32 sub-tareas) desde la database "Template Curso Tasks V1" con sus fechas y su carril, corrige el filtro roto que el template hereda, y verifica el resultado. Usar cuando el usuario quiera arrancar una edición nueva de un curso, instanciar el template de curso, crear las tareas de una cohorte, o diga "nueva edición de <curso>".
---

# Nueva edición de curso → 🪵 Projects + 📑 Tasks

Instancia una edición de curso en el sistema nuevo: una fila en **🪵 Projects** más sus 38
tareas en **📑 Tasks**, anidadas por fase y apuntando al proyecto. Reemplaza el paso manual
de duplicar el template y pegar el prompt que vive adentro.

**Pre-flight obligatorio:** dos reference files.

- `docs/cursos-ops-reference.md`, sección "Notion: tareas de cursos": los IDs, el roster y la
  lista de ediciones vivas. Si un `fetch` falla, re-descubrir y actualizar el reference, no
  hardcodear acá.
- `docs/bluedot-cursos-reference.md`: slug y cantidad de unidades de cada curso. Las unidades
  son las sesiones.

## Invariantes

Valen para toda la corrida. El gate del Step 2 las verifica antes de escribir nada.

- **No editar el template.** El molde (`Template Curso Tasks V1`) es read-only en este flujo.
  Se lee de él, no se escribe.
- **Nunca duplicar las filas del template.** Duplicar arrastra las relaciones a la database
  original. Cada tarea se crea de cero en 📑 Tasks.
- **Escrituras a la base compartida del equipo pasan por un gate único** (Step 2). Mostrar la
  propuesta no es aprobarla.
- **Las fechas se acuerdan, no se deciden.** El Step 1b es un ida y vuelta hasta que el
  usuario cierre los cuatro hitos, no una pregunta con una respuesta. Proponer una fecha y
  calcular todo por atrás con el silencio como OK es el modo de fallar acá.
- **Todo lo que se crea se verifica** (Step 6). Un create que no devolvió URL es un fallo,
  no un éxito silencioso (#22).

## Step 0 — Chequear el curso contra BlueDot

**Antes de tocar nada.** Leer `docs/bluedot-cursos-reference.md` y sacar de su tabla el slug
del curso y la **cantidad de unidades, que es la cantidad de sesiones**: BAISH corre una
sesión por unidad. No scrapear para esto, el dato ya está relevado.

**Chequear duplicados.** La tabla de "Ediciones vivas" de `docs/cursos-ops-reference.md` dice
qué ediciones ya existen. Si el curso pedido se parece a alguna, frenar y preguntar: los
nombres que usa el equipo no siempre coinciden con el del curso (2026-09-24: se creó una
`Curso | AGI Strategy 1ra` sin ver que `Curso | EIAG 1ra` era el mismo curso, EIAG =
Estrategia sobre IA General).

**Refrescar los títulos, solo acá.** Este es el momento en que importa si BlueDot movió algo,
porque la edición se va a correr con ese contenido. Traer los títulos con el comando del
final del reference y compararlos contra los que el archivo tiene anotados. Si cambiaron:

- Reportarlo antes de seguir, con el diff unidad por unidad.
- Actualizar el reference con los títulos nuevos y la fecha de verificación.
- Avisar si el renombre puede haber movido contenido y no ser solo de etiqueta. Precedente:
  el 2026-09-24 `agi-strategy` pasó su unidad 4 de "Defence in Depth" a "Strategies for the
  AGI Transition", y `estrategia_para_la_iag/agi-strategy-vs-governance.md` mapea el solapamiento con
  Governance apoyándose en las tres capas que nombraba el título viejo.

Si la cantidad de unidades cambió, frenar: cambia la cantidad de sesiones y con eso todo el
cronograma. No seguir sin confirmarlo con el usuario.

## Step 1 — Leer el molde y resolver la edición

Traer las 38 filas tipo con sus propiedades:

```
mcp__notion__notion-query-data-sources(data={
  "mode": "sql",
  "data_source_urls": ["collection://<ID>"],
  "query": "SELECT \"Task name\",\"Description\",\"DoD\",\"Tags\",\"Cadence\",\"Parent item\", url FROM \"collection://<ID>\" ORDER BY \"Task name\""
})
```

Después `fetch` de cada fila que no sea una fase para traer el **cuerpo** (las fases `N.` tienen el cuerpo
vacío, no hace falta fetchearlas). El cuerpo es una línea "Origen:" con link más una
checklist, de un ítem (`5.7`) a una treintena con sub-ítems (`3.2`).

Resolver con el usuario, si no lo dijo: **nombre de la edición** (`Curso | <nombre> <N>ra`) y
**owner**. El owner es opcional. Las fechas salen del Step 1b.

**Validar el scan (#23).** Si la query no devuelve 38 filas (6 fases numeradas `0.` a `5.` y 32
sub-tareas en tres niveles: 21 de segundo nivel `N.M.` y 11 de tercer nivel `N.M.K.`, que cuelgan de `1.0.`
(`1.0.1.` a `1.0.4.`), `2.1.` (`2.1.1.` a `2.1.3.`) y `4.1.` (`4.1.1.` a `4.1.4.`)), frenar y avisar: el
molde cambió y las reglas de abajo pueden haber quedado viejas. No inventar el faltante. Los números de
los títulos terminan en punto y ya no se repiten.

La fase `0. Crear un curso de cero (opcional)` y su `0.1` están en este molde y se instancian
en cada edición (decisión del usuario, 2026-11-02). El resto de lo one-shot de un curso nuevo
(teoría de impacto, diseñar el curso, arco de sesiones) vive en `Template para crear un curso
de cero` y esta skill no lo instancia.

## Step 1b — Acordar los cuatro hitos

**Las fechas se conversan, no se deciden solas.** Proponer los cuatro hitos, escuchar, y
volver a proponer hasta que el usuario cierre. Recién ahí se calculan las fechas de las
tareas. Pedirle "una fecha" y calcular todo por atrás es lo que hay que evitar.

Los cuatro hitos:

| Hito | Cómo sale |
|---|---|
| Arranca la planificación previa | 5 semanas antes de la primera clase |
| Arranca la cursada | la primera clase, **es el ancla** |
| Termina la cursada | primera clase + (sesiones − 1) semanas, una por semana |
| Cierran los pasos post-curso | fin de la cursada + 3 semanas |

La cantidad de sesiones viene del Step 0. Las 5 semanas de preparación y las 3 de cierre
salen del **"Cronograma tipo de una edición"**, la database dentro del
[Protocolo general para cursos de BAISH](<NOTION_PAGE_URL>).
Ese cronograma es la fuente; si cambia, esta tabla y la de abajo quedan viejas.

Las 5 semanas asumen **funding conseguido y materiales que se reusan**. El pedido de funding,
o un aval institucional nuevo, tiene lead time propio, no entra en el cronograma y empuja el
arranque hacia atrás.

**Offsets y carril por tarea**, en semanas antes de la primera clase (S0). El carril es el del
paso del cronograma tipo que cubre la tarea, y es lo que agrupa la vista `Cronograma` del
proyecto:

| Tarea | Ventana | Carril |
|---|---|---|
| `0.1` Definir público objetivo | un solo día: el del kickoff (5) | Transversal |
| `1.0.` Gestionar la facilitación | el span de sus sub-tareas `1.0.1.` a `1.0.4.` (5 → 4) | Transversal |
| `1.0.1.` a `1.0.4.` Seleccionar facilitadorxs, compartir información relevante, fijar la weekly con quienes facilitan, sumar a las plataformas | 5 → 4 | Transversal |
| `1.1` Hacer el kickoff de la edición | un solo día: el que arranca la planificación (5) | Transversal |
| `1.2` Conseguir el funding | antes de la planificación; en el kickoff (5) se verifica que esté aprobado | Logística |
| `1.3` Abrir la inscripción del curso | 2-3 días, justo antes de abrir la inscripción | Captación |
| `1.4` Gestionar coffee-break (solo si el curso es presencial) | 5 → 1 | Logística |
| `1.5` Confirmar las fechas de las sesiones | 1,5 → 1 | Logística |
| `2.1.` Coordinar la comunicación pública | el span de sus sub-tareas (5 → 3) | Captación |
| `2.1.1.` a `2.1.3.` Coordinar las piezas con comunicación, adaptar el mensaje, difundir en canales públicos y comunitarios | 5 → 3 (la misma ventana y carril que `2.1.`) | Captación |
| `2.2` Hacer outreach dirigido | 5 → 3 | Captación |
| `3.1` Revisar aplicaciones y seleccionar | 3 → 2 | Captación |
| `3.2` Reservar la sede | 2 → 1,5 | Logística |
| `3.3` Confirmar y preparar aceptadxs | 1,5 → 1 | Captación |
| `4.1.` Bienvenida a participantes | el span de sus sub-tareas (la semana de la primera clase) | Cursada |
| `4.1.1.` a `4.1.4.` Confirmar la participación, crear el grupo de WhatsApp, mandar los mensajes de bienvenida, presentarse en el grupo | la semana de la primera clase | Cursada |
| `5.1` a `5.7` Comunicar el cierre, feedback y testimonios, feedback de entregables, certificados, reporte final, follow-up y post mortem | las 3 semanas de cierre | Cierre |
| `5.8` Actualizar el protocolo | última semana del cierre | Cierre |

Las **fases** (`0.` a `5.`) y las madres `1.0.`, `2.1.` y `4.1.` toman el span de sus sub-tareas, no una ventana propia, y también
su carril. La `1.` mezcla carriles y va a **Logística**, porque dos de sus sub-tareas (`1.2` y
`1.4`) son de ahí; el kickoff `1.1` es Transversal y la `1.3` queda en Captación porque el
protocolo pone el formulario de ASTN en ese carril. La `0.` va a **Transversal**, como su `0.1`.

La semana entre el fin de `3.3` y la primera clase es el **buffer** del cronograma. No lleva
tarea: es el hueco a propósito. No rellenarlo corriendo otra tarea hacia adelante.

## Step 2 — Proponer y confirmar (gate único)

Mostrar antes de escribir:

- Nombre del proyecto, `Status`, `Team/Area`, `Course`, `Place` y owner.
- Los cuatro hitos acordados en el Step 1b, con sus fechas.
- Las 38 tareas agrupadas por fase, con el `Status`, las fechas y el carril que le van a tocar
  a cada una.

No se escribe nada hasta un OK inequívoco. Ante un OK parcial, crear sólo eso.

## Step 3 — Crear el proyecto

Crear la fila en 🪵 Projects (`collection://<ID>`):

| Propiedad | Valor |
|---|---|
| `Project name` | `Curso \| <nombre> <edición>` |
| `Status` | `Planning` |
| `Team/Area` | `Cursos` |
| `Course` | el curso (`TAIS` · `Projects` · `Governance` · `AGI Strategy` · `Biosecurity`). Sin esto la edición no aparece en `Estado de cursos` |
| `Place` | `CABA`, o el nodo donde corre (`Córdoba`). Las tareas lo heredan |
| `Assignee` | user ID del owner (roster del reference) |
| `Dates` | del primer al último hito del Step 1b: `date:Dates:start` = arranque de la planificación, `date:Dates:end` = cierre post-curso. Es lo que hace aparecer la edición en la timeline de 🪵 Projects |

Se puede crear con `notion-create-pages` usando `template_id`
`<NOTION_ID>` para heredar la estructura de la página, o duplicar el
proyecto template con `notion-duplicate-page`. Las dos vías arrastran el filtro roto; lo
arregla el Step 5.

## Step 4 — Crear las 38 tareas en 📑 Tasks

Parent `data_source_id` `<ID>`. **Primero las 6 fases**, en
una sola llamada con `allow_async: false` para tener sus URLs; **después las 21 de segundo nivel**, y **al final las 11 de tercer nivel**, colgadas de la `1.0.`, la `2.1.` y la `4.1.`
recién creadas. Una sub-tarea no puede colgar de una tarea que todavía no existe.

Reglas de copiado, fila por fila:

- **Título, `Description`, `DoD` y `Tags`** iguales al molde. Mantener la numeración en el
  título, con el punto final (`1.`, `1.1.`, `1.0.1.`).
- **Cuerpo completo**, checkboxes incluidos, **todos sin tildar**. Conservar el anidado de
  los sub-checkboxes. Sacar los `<span discussion-urls="...">` que envuelven algunos ítems,
  dejando el texto: son anclas de comentarios del molde. El link "Origen:" se conserva, es
  trazabilidad.
- **`Cadence` se pierde si no se lo rescata.** 📑 Tasks no tiene ese campo. Para las filas que
  lo traen, anteponer `Cadencia: <valor>. ` al principio de la `Description`.
- **`Project`** = URL del proyecto del Step 3, en las 38.
- **`Parent task` Y `Parent item`**, las dos, con la URL de su madre recién creada (la fase, o `1.0.`, `2.1.` o `4.1.` para las de tercer nivel) en
  📑 Tasks (nunca la fila del molde). Con sólo `Parent task` las tareas aparecen planas en la
  vista de la página del proyecto, que anida por sub-items nativos.
- **`Status`**: `Not Started`.
- **Fechas**: en `Dates`, un solo campo con inicio y fin, calculado con los offsets del
  Step 1b contra la primera clase: `date:Dates:start`, `date:Dates:end` y
  `date:Dates:is_datetime` 0. Es la misma forma que `Dates` en 🪵 Projects. `Start Date` y
  `Due Date` quedan vacíos en las tareas de cursos. El kickoff `1.1` es un solo día, sin
  `date:Dates:end`.
- **`Carril`**: el de la tabla del Step 1b, en las 38. Una tarea sin carril cae en el grupo
  "Sin carril" del `Cronograma`.

## Step 5 — Arreglar el filtro heredado

**Normalmente este step es sólo verificar.** El template se corrigió el 2026-09-14 y su filtro
ahora apunta a su propia página, así que cada duplicado se reapunta solo. El bloque de tareas
tiene tres pestañas: la tabla "Tareas de la edición", `Cronograma` (timeline sobre `Dates`
agrupado por `Carril`, sumado al template el 2026-09-24) y `Hojas de las tareas` (board por
`Status` con solo las tareas sin sub-tareas, sumado el 2026-11-11). Consultar las tres en el
proyecto recién creado: la tabla y el `Cronograma` tienen que devolver las 38 tareas, porque
todas llevan fecha, y `Hojas de las tareas` solo las que no tienen sub-tareas (ni las fases
ni `1.0.`, `2.1.` y `4.1.`, que tienen sub-tareas). Si dan bien, listo, terminó.

⚠️ **Si devuelve vacío, el template todavía tiene el filtro roto.** Su vista "Tareas de la
edición" filtra por `🧭 Curso | [TEMPLATE]` (`<NOTION_ID>`), una versión
vieja ya borrada. Sin este paso, la página del curso muestra el bloque vacío para siempre y
el síntoma parece un problema de la creación de tareas.

**Causa raíz (2026-09-14).** Al duplicar, Notion reescribe una referencia que apunta a la
página duplicada **misma**, pero no una que apunta a una tercera página. Los templates de
onboarding del director filtran por su propia página y por eso funcionan. El de cursos apunta a
un predecesor borrado. El arreglo definitivo es reapuntar el filtro del template a la página
del template (`<NOTION_ID>`); hecho eso, este step queda reducido a la
verificación de arriba para siempre.

**No se arregla con `update_view`.** `CLEAR FILTER` borra el filtro avanzado pero deja
intacto el `simpleFilters` heredado, y los dos se combinan con AND, así que la vista sigue
devolviendo cero. Verificado 2026-09-14.

La vía que funciona: crear una vista nueva y limpia en la página del proyecto.

```
mcp__notion__notion-create-view(
  parent_page_id="<id del proyecto>",
  data_source_id="collection://<ID>",
  name="Tareas de la edición",
  type="table",
  configure="FILTER \"Project\" = \"<URL del proyecto>\"; FILTER \"Status\" != \"Done\"; FILTER \"Status\" != \"Archived\"; SORT BY \"Task name\" ASC; SHOW \"Task name\", \"Status\", \"Assignee\", \"Dates\", \"Tags\", \"DoD\""
)
```

El bloque viejo y vacío queda arriba del nuevo. **No borrarlo por API**: borrar bloques de
database pasa por `allow_deleting_content`, que puede alcanzar databases hijas, y esto corre
sobre la base compartida del equipo. Dejarlo como tarea manual para el usuario en el Step 7.

**Si el que devuelve vacío es el `Cronograma`, se arregla en el lugar.** A diferencia de la
tabla, su filtro se creó por API y vive entero en la capa avanzada, que es la que
`update_view` sí reescribe. Que Notion reapunte esa capa al duplicar el template no está
probado todavía (2026-09-24); si no lo hizo, el filtro sigue apuntando al template y se
corrige así:

```
mcp__notion__notion-update-view(
  view_id="<view del Cronograma en el proyecto nuevo>",
  configure="CLEAR FILTER; FILTER \"Project\" = \"<URL del proyecto>\"; FILTER \"Status\" != \"Archived\"; FILTER \"Dates\" IS NOT EMPTY"
)
```

`Hojas de las tareas` se corrige igual, con su propio filtro:

```
mcp__notion__notion-update-view(
  view_id="<view de Hojas de las tareas en el proyecto nuevo>",
  configure="CLEAR FILTER; FILTER \"Project\" = \"<URL del proyecto>\"; FILTER \"Status\" != \"Done\"; FILTER \"Status\" != \"Archived\"; FILTER \"Sub-item\" IS EMPTY"
)
```

Si hay que crearla de cero (bloque nuevo), `create_view` con `type="board"` y `GROUP BY
"Status" BY OPTION SHOW EMPTY; SORT BY "Task name" ASC; SHOW "Task name"` más ese filtro, y
después, en la UI de Notion (navegador de Orca), View settings → Sub-items → "Flattened
list": la API la crea con las sub-tareas anidadas y así el board no muestra ninguna hoja. Recién
cambiado puede salir vacío un rato: esperar unos segundos y recargar antes de darlo por roto.

Si este step tuvo que crear un bloque nuevo para la tabla, el `Cronograma` va como segunda
pestaña de ese bloque, porque el heredado queda en el bloque viejo que se borra a mano:

```
mcp__notion__notion-create-view(
  database_id="<bloque nuevo de la tabla>",
  data_source_id="collection://<ID>",
  name="Cronograma",
  type="timeline",
  configure="TIMELINE BY \"Dates\"; FILTER \"Project\" = \"<URL del proyecto>\"; FILTER \"Status\" != \"Archived\"; FILTER \"Dates\" IS NOT EMPTY; GROUP BY \"Carril\"; SORT BY \"Task name\" ASC; SHOW \"Task name\", \"Status\", \"Assignee\""
)
```

## Step 6 — Verificar

No dar por hecho nada que no haya devuelto URL. Correr:

```
mcp__notion__notion-query-data-sources(data={
  "mode": "sql",
  "data_source_urls": ["collection://<ID>"],
  "query": "SELECT COUNT(*) AS total, SUM(CASE WHEN \"Parent task\" IS NULL OR \"Parent task\"='[]' THEN 1 ELSE 0 END) AS fases, COUNT(DISTINCT \"Task name\") AS titulos, SUM(CASE WHEN \"date:Dates:start\" IS NOT NULL THEN 1 ELSE 0 END) AS con_fecha, SUM(CASE WHEN \"Carril\" IS NOT NULL THEN 1 ELSE 0 END) AS con_carril, MIN(\"date:Dates:start\") AS primera, MAX(\"date:Dates:end\") AS ultima FROM \"collection://<ID>\" WHERE \"Project\" LIKE '%<id del proyecto>%'"
})
```

Criterios: `total` = 38, `fases` = 6, `titulos` = 38 (cero duplicados), `con_fecha` = 38 y
`con_carril` = 38 (todas), y `primera` / `ultima`
iguales al primer y último hito acordados en el Step 1b.

Si el modo SQL devuelve "usage limit" (el cupo es del workspace, ver `CLAUDE.md`), sacar los
mismos conteos de las filas que devuelve la tabla en modo `view`, que trae todas las
propiedades y no tiene cupo.

Después **consultar las dos vistas** en modo `view`: las dos tienen que devolver las 38. Este
chequeo es el que importa: la query de arriba puede dar bien y la
página seguir vacía si el filtro quedó mal.

## Step 7 — Cerrar y entregar pendientes

Reportar qué quedó creado con el link al proyecto, y entregar lo que falta **como checklist**
(regla global `communication`), separando lo que es del usuario:

- [ ] Borrar el bloque vacío de "Tareas de la edición", el de arriba del nuevo.
- [ ] Completar la sección **Sobre esta edición**.
- [ ] Asignar owner en el proyecto y `Assignee` en las tareas.
- [ ] Borrar el bloque de instrucciones del template.

Y actualizar `docs/cursos-ops-reference.md`: agregar la edición nueva a la lista de
"Ediciones vivas" con su URL y la fecha de creación.

## Notes

- **El equipo tiene que ver esta edición.** Las pestañas del `Tracker de tareas` de la página
  "Cursos" agrupan por `Project`, y la vista `Estado de cursos` de la weekly muestra una fila
  por edición abierta con sus campos de estado. Si una edición nueva no aparece ahí, revisar
  que el proyecto tenga `Team/Area = Cursos`, `Course` cargado y `Status` distinto de
  `Done`/`Canceled`, que es como esas vistas la filtran, y `Place`, que es como se separa por
  nodo.
- **El bug del filtro es del template, no de la instancia.** Mientras no se corrija ahí, el
  Step 5 es obligatorio en cada corrida. Si algún día el template se arregla, este step pasa
  a ser una verificación en vez de una creación.
