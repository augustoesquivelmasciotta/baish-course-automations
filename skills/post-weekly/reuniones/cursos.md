> **Archivo de reunión de `post-weekly`:** Weekly Cursos (miércoles). El flujo común y la tabla de reuniones: `../SKILL.md` y `docs/reuniones-recurrentes.md`. Hasta el 2026-10-13 era la skill `post-weekly` entera; los "Step N" de acá se citan como `post-weekly/reuniones/cursos.md` Step N.

# Post-weekly → tareas de la weekly de cursos

Junta los próximos pasos de la última weekly de cursos (la del miércoles, "Weekly Cursos";
desde el 2026-12-02 es la única, D133) desde **dos fuentes** (el
resumen automático de **Granola** y **tus notas manuales** en la database "Meeting Notes"
de Notion), los compara con lo que ya existe en **📑 Tasks** (las tareas de cada edición en
🪵 Projects), y arma la
lista de lo que **falta aplicar**, agrupado por miembro. No decide sola: propone y, con tu
OK, crea las tareas asignadas. Todo lo que escribe pasa por un único gate de confirmación,
que se decide en una página de la vista tipo Notion (Step 7), salvo las acciones directas (§ Acciones
directas), tus tareas que van solo a SP, que se deciden en la página «Tus tareas» (D91), y el aviso por Slack: no hay DMs
a cada persona, un solo mensaje a `#curso-coord` con lo que se comprometió cada
persona, que pasa por el gate como cualquier mensaje (Step 8e, D120).

**Por qué dos fuentes.** Granola resume el audio (rico, estructurado) pero se equivoca de
dueño/curso y se pierde cosas. Tus notas manuales son más breves pero mandan sobre quién es
responsable, la prioridad y el curso, y suelen tener items que Granola no captó. El valor de
la skill está en cruzarlas.

Los IDs viven en dos references. La carpeta de Granola, 🪵 Projects y 📑 Tasks y el roster
del equipo, en `docs/cursos-ops-reference.md` (compartido); Meeting Notes, Super Productivity
y los apodos de los avisos por Slack, en `docs/cursos-ops-privado.md`. **Leelos primero**: sin
el roster no se puede mapear un "(el owner de Projects)" / "el owner de TAIS" al `Assignee` real.

## Reglas de las tareas creadas

Valen para toda tarea que la skill proponga y cree, en Notion o en SP, sin importar el step.
El gate del Step 7 las verifica antes de escribir.

- **Tarea limpia, sin la fuente.** Ninguna tarea menciona de dónde salió (Granola, la
  weekly, el acta, ni un link a la nota) en el título, el DoD/notas ni el cuerpo. Se redacta
  como acción propia del equipo o del owner. El origen es contexto de la corrida, no queda
  en el contenido de la tarea.
- **Las ambigüedades las cierra el owner, no la tarea.** el coordinador es el owner de cursos:
  dueño, curso, prioridad y si algo se hace lo decide él (o lo charla con el equipo). Si
  falta un dato o hay conflicto entre fuentes, se le plantea en el gate (Step 7) y se
  resuelve ANTES de crear. No se crean tareas sin dueño ni "a confirmar", ni se hornean
  notas de discrepancia adentro. Lo que llega a Notion o SP ya está resuelto: título
  concreto, dueño definido, descripción al grano.
- **Siempre visibles en el tracker de cursos.** Las tareas que salen de la weekly son del
  task force de Cursos, así que el `Project` es siempre uno con `Team/Area = Cursos`: la
  edición, `Cursos | General` o `Cursos | ASTN` (Step 3). Así aparecen en el bloque
  "Tracker de tareas" de la página Cursos, que muestra las tareas de esos proyectos. Nunca
  van a un proyecto de otra área (Comunidad, un nodo, un evento), aunque el tema sea de un
  nodo o de un evento: en ese caso van a la edición del curso o a `Cursos | General`. El
  Step 8c lo verifica.
- **Sub-items nativos por default.** Cuando un item es sub-paso de una tarea madre (existente o
  una paraguas nueva), se crea con **las dos** propiedades, `Parent task` y `Parent item` =
  URL de la madre, no como tarea suelta ni con una sola de las dos (con solo una, la vista
  de la edición la muestra plana). Ante la duda entre madre y suelta, se busca la madre
  primero; suelta es lo que queda cuando ninguna encaja. Detección en el Step 5, mecánica en
  el Step 8a, verificación en el Step 8c.
- **Fechas límite en la propiedad.** Si la reunión fija una fecha límite, va en `Dates`
  (Notion, un solo día; D23) o `deadlineDay` (SP), nunca en el DoD/notas ni el cuerpo.

## Acciones directas (sin revisión)

Hay cosas que se piden en la reunión o en un comentario del gate y que no necesitan el gate: la
skill las hace sola en el Step 6b y las cuenta después en la página del gate (Step 7). Lo pidió el
usuario el 9/10 ("hacela directa vos desde el MCP", "low stakes y bien definidas"). Entra solo si
cumple **todo** esto; ante la duda, va al gate como cualquier ítem:

- **La pidió el usuario o la aceptó sin condiciones, y hay una frase que lo prueba:** la suya,
  literal, en el transcript (se lee para toda candidata: un resumen de Granola no alcanza), en sus
  notas o en un comentario del gate; o la de otra persona pidiéndola y la suya contestando que sí
  ("lo hago", no "lo pienso" ni "lo vemos"). Si no se puede atribuir con certeza quién dijo qué,
  es una ambigüedad del gate. Lo que la skill deduce no entra.
- **Está completa:** una sola acción, con todos sus datos dichos o resolubles sin interpretar
  (qué cosa, qué valor nuevo). Un nombre dudoso, una elección entre opciones o un dato que
  falta es una ambigüedad del gate.
- **Es de bajo riesgo y se deshace en un paso:** cambia algo del usuario (un evento de su
  calendario del que es organizador, un campo de una tarea suya de SP) y se verifica
  releyéndolo. Ejemplo: la duración de la serie de la weekly.
- **No manda nada por su cuenta:** ni Slack ni mail. Lo que el sistema avisa solo por ese
  cambio (Google avisa a los invitados cuando cambia un evento) no cuenta como mensaje de la
  skill.
- **No toca lo de otras personas ni lo compartido:** tareas de otros en 📑 Tasks, accesos y
  permisos, plata, borrados, ni lo que el equipo ve en Notion o ASTN. Eso sigue el gate
  (CLAUDE.md: las escrituras a recursos compartidos se muestran y confirman).

Cada acción directa se **verifica releyendo el resultado** (#22) y queda en la página del gate,
en la lista plegada `Ya hecho sin tu revisión`: qué se hizo, dónde, el valor anterior (para
deshacerla) y cómo se verificó. Si no se puede verificar, no cuenta como hecha: baja al gate
como ítem normal. En la terminal, una línea.

## Step 1 — Cargar los references

Leer `docs/cursos-ops-reference.md`. De ahí salen: la carpeta "Courses", los data sources de
🪵 Projects y 📑 Tasks, las URLs de las ediciones vivas y de `Cursos | General` y
`Cursos | ASTN`, y la tabla nombre → user ID (con el ID de Slack). Leer
`docs/cursos-ops-privado.md`: Meeting Notes (§ Meeting Notes, § Vista Weeklies), los proyectos
de SP (§ Super Productivity), las series (§ Calendario) y los apodos (§ Avisos por Slack). Si algún `fetch` posterior
indica que un ID cambió, actualizar el reference que lo tiene y avisar.

## Step 2 — Encontrar la última weekly (dos fuentes)

### 2a — Granola (resumen del audio)

```
mcp__granola__list_meetings(folder_id="<ID>",
                            time_range="last_30_days")
```

La weekly de cursos es **"Weekly Cursos"**, los miércoles (desde el 2026-12-02 es la única, D133;
hasta el 20/11/2026 hubo también "Weekly cursos II", los viernes, con un título casi igual: no
confundirlas). Quedarse con la más reciente de las del miércoles, salvo que el usuario pida otra.
Va en "Courses", pero puede quedar grabada sin carpeta (pasó con una del viernes, el 2/10): si no
aparece ahí, buscarla sin carpeta en el mismo rango antes de concluir que no hubo (#23).
**Dedup:** si el mismo día aparece dos veces (capturada por el coordinador y por el owner de TAIS), preferir
`captured_by_me=true` y procesar **una sola**. Confirmar en voz alta cuál reunión (día,
fecha + id) se va a procesar antes de seguir.

```
mcp__granola__get_meetings(meeting_ids=["<id>"])
```

El `summary` trae la sección **"Próximos Pasos"** (o "Action Items"). Traer el transcript
(`get_meeting_transcript`) solo si hace falta desambiguar; es largo, usarlo con criterio.

### 2b — Tus notas manuales (Notion "Meeting Notes")

Buscar la página de esa misma weekly en la database Meeting Notes. Matchear por
**`Type` + `Área` + `Date`**: las weeklies de cursos son `Type = 'Weekly'` y
`Área = 'Course-owners'`, y su `Date` es el día de la reunión. Las weeklies se distinguen por la fecha.

```
mcp__notion__notion-query-data-sources(data={
  "mode": "sql",
  "data_source_urls": ["collection://<ID>"],
  "query": "SELECT url,\"Name\",\"date:Date:start\" FROM \"collection://<ID>\" WHERE \"Type\"='Weekly' AND \"Área\"='Course-owners' AND \"date:Date:start\"='<YYYY-MM-DD de la weekly>'"
})
```

**Las dos condiciones hacen falta.** En la misma base hay weeklies de otras áreas
(`Leadership`, `Comms`, `GA`) que no son esta; filtrar solo por `Type='Weekly'` las trae.

Si no hay match exacto por fecha, sacar el `AND "date:Date:start"=...` y quedarse con la
weekly de cursos más reciente no posterior a la reunión, o buscar por título (`D/M/YY`, ej
"9/9/26"). Si hay varias o ninguna, listar candidatas y preguntar; no adivinar cuál.

**No todas las weeklies tienen nota manual.** Verificado 2026-09-16: 8 reuniones en Granola
contra 5 notas de cursos en la base. Que no aparezca no es un error de la query.

Con la URL, `mcp__notion__notion-fetch(id=<url>)` y leer las secciones **`## Notas de la
reunión`** y **`## Próximos pasos`** (y la `### Agenda de la reunión` como contexto; si la
armó `pre-weekly`, sus toggles dicen qué se pensaba tratar). Es tu checklist en
taquigrafía; hay que interpretarla, pero es autoritativa.

Si no existe nota manual para esa weekly, seguir solo con Granola y avisarlo.

## Step 3 — Extraer y fusionar los action items

Armar UNA lista de action items cruzando las dos fuentes. Por cada item:

- **Acción** (título conciso, imperativo).
- **Responsable** — SOLO si viene explícito en alguna fuente: `(el owner de Projects)` en Granola, o
  "el owner de TAIS. Escribirle a X" en tus notas. Si ninguna lo dice, queda como **ambigüedad a
  resolver con el coordinador en el gate** (Step 7), no se le pone dueño acá. Nunca inventar ni
  deducir un responsable del contenido.
- **Proyecto** — la edición del curso (una de las ediciones vivas del Step 4) si el contexto
  lo deja claro; `Cursos | General` si es de cursos pero de ninguna edición; `Cursos | ASTN`
  si es trabajo sobre la plataforma misma (features pedidas al equipo que la desarrolla,
  accesos, MCP). Una tarea de un curso que se hace en ASTN, como su formulario o sus
  postulaciones, va a la edición. Si no está claro, o el curso no tiene edición viva, queda
  como ambigüedad a resolver con el coordinador en el gate, no adivinar.
- **Prioridad** — setear SOLO si hay señal real (el usuario lo pide, o la fuente dice
  "low priority" / "urgente" / deadline). Sin señal, **dejar la prioridad vacía**, no
  inventar un default. Una tarea `low priority` → al backlog (Step 8).
- **DoD / contexto** — el sub-bullet de Granola o la sub-línea de tu checklist.

**Fusión y conflictos (regla clave):**

- Mismo action item en las dos fuentes → **un solo item**, combinando el detalle.
- **Si difieren en dueño, proyecto o prioridad, mandan tus notas manuales** (son tu registro).
  La discrepancia se le plantea al coordinador en el gate (Step 7) para que la cierre antes de
  crear; no va como nota dentro de la tarea. Ej real: Granola puso "un colega → el owner de Projects" pero tu
  nota decía "el owner de TAIS"; se resuelve a favor del owner de TAIS en el gate y la tarea sale limpia.
- Item que aparece solo en tus notas y no en Granola (ej "CRM: blacklisting") → se incluye
  igual.

**Responsable ≠ sujeto.** "Hablar con un colega", "Pingear a un colega": el sujeto (un colega, un colega) es
un participante/externo, no el responsable. El responsable es el miembro que ejecuta.
Participantes y externos no van jamás en `Assignee` (ver regla en el reference; salvo la coordinadora de Córdoba, Step 6).

**Pedidos (solo la Weekly Cursos del miércoles, D120).** Lo que alguien asumió en la reunión y no
cumple las tres condiciones de tarea de `../SKILL.md` (un gesto de minutos, un pedido de un
documento o de un dato, un aviso) no se descarta en esta reunión: se guarda como **pedido** con su
dueño, porque la weekly no tiene minuta que lo conserve y el mensaje del 8e es lo que se lo
recuerda. Ejemplo: «pasame los documentos del TAR Latinoamérica» dicho por el coordinador a el owner de TAIS es un
pedido del owner de TAIS («pasarme los documentos del TAR Latinoamérica»). Se extrae de Granola y de tus
notas en este mismo paso, junto con los action items, y vale la misma regla de atribución: el
dueño sale de quien lo asumió ("lo hago", "te lo paso") o de a quien se lo pidieron y aceptó,
nunca por inferencia; sin dueño explícito, o si el dueño es el coordinador, no es pedido y queda en
`Sin tarea concreta` del gate (Step 7). Una idea que alguien ofreció sin asumirla tampoco lo es.
Un pedido no genera tarea en Notion ni en SP. Si el mismo asunto ya tiene tarea, va esa tarea y
no el pedido.

## Step 4 — Leer el tracker actual (🪵 Projects + 📑 Tasks)

Todas las tareas de cursos viven en 📑 Tasks, colgadas de su fila de 🪵 Projects (reference).
Dos queries, porque el plan del workspace no permite cruzar dos data sources en una sola.
Primero los proyectos vivos de cursos, que son las ediciones más `Cursos | General` y
`Cursos | ASTN`:

```
mcp__notion__notion-query-data-sources(data={
  "mode": "sql",
  "data_source_urls": ["collection://<ID>"],
  "query": "SELECT \"Project name\",\"Course\",\"Place\", url FROM \"collection://<ID>\" WHERE \"Team/Area\"='Cursos' AND \"Status\" NOT IN ('Done','Canceled')"
})
```

Después sus tareas abiertas, armando el `LIKE` con los ids que devolvió la query anterior
(uno por proyecto, unidos con `OR`):

```
mcp__notion__notion-query-data-sources(data={
  "mode": "sql",
  "data_source_urls": ["collection://<ID>"],
  "query": "SELECT \"Task name\",\"Status\",\"Assignee\",\"Project\",\"Parent item\" FROM \"collection://<ID>\" WHERE \"Status\" NOT IN ('Done','Archived') AND (\"Project\" LIKE '%<id proyecto 1>%' OR \"Project\" LIKE '%<id proyecto 2>%')"
})
```

Si el cupo de SQL se agotó, leer las pestañas del `Tracker de tareas` en modo `view`
(reference § Leer sin SQL).

**Ignorar las tareas del esqueleto.** Una edición recién instanciada trae las 27 tareas tipo
del template (títulos numerados `N.` y `N.M`; eran 26 hasta el 2026-09-24). Esas son el andamiaje del curso, no
tareas que salgan de una weekly. Cuentan para el diff (si un action item coincide con una,
no se crea de nuevo: se actualiza o se comenta), pero nunca se las trata como faltantes.

**Validar el scan antes de extrapolar (#23).** Si **cualquiera de las dos** queries devuelve
0 filas, sospechar del scan antes que del mundo: casi nunca un tracker está vacío, y una
edición viva siempre tiene sus tareas tipo. Avisar y confirmar antes de tratar
los action items como "faltantes" (si no, se crea todo duplicado).

## Step 5 — Diff: qué falta aplicar

Por cada action item, buscar si ya existe una tarea que lo cubra (match **semántico** por
significado de la acción, no string exacto: "Completar nombres y apellidos en el tracker"
≈ una tarea ya abierta sobre limpiar nombres del tracker). Clasificar:

- **Ya existe** → se omite (se lista aparte, como "ya trackeado").
- **Ya hecha** (marcada `Done` en el tracker, o que el usuario indique como hecha) →
  afuera, NO se crea.
- **Falta** → candidata a crear.
- **Posible duplicado** (parecido pero no seguro) → NO crear automático; listar para que
  vos decidas. Ante la duda, tratar como posible duplicado, no como faltante.
- **Sub-paso de una tarea existente** → no es duplicado ni tarea suelta: es un **sub-item a
  crear bajo esa madre**. Guardar la URL de la tarea madre para el `Parent task` y el
  `Parent item` del Step 8a. Si varios action items cuelgan de una madre que aún no existe,
  esa madre es una paraguas nueva que se crea primero.
  **Buscar la madre en toda candidata, no solo cuando salta a la vista.** Revisar las tareas
  abiertas del mismo `Project` (leídas en el Step 4), empezando por las fases y tareas del
  molde (`N.` y `N.M`): si el item es un paso de esa tarea, o es parte de lo que su DoD
  pide, cuelga de ella. Ejemplo: cargar las fechas del curso cuelga de «4. Correr el curso».
  Si en el Step 4 la edición no tiene una madre que encaje, el item queda suelto; el gate
  muestra bajo qué madre se propone cada sub-item para que se pueda corregir.
- **Paso del protocolo** → no se crea (D35). Si el action item es algo que el protocolo ya
  prevé como paso de la edición (es una tarea del molde, `N.` o `N.M`, en 📑 Tasks), la
  tarea es la de la edición: si existe, se propone asignarla o actualizarla; si la edición no
  la tiene, se dice en el gate y no se crea.

## Step 6 — Mapear responsable y destino

El **destino de cada tarea depende de quién es el responsable**:

- **Quiénes pueden ser responsables:** solo quienes lista `docs/cursos-ops-privado.md` § A quiénes
  se les asignan tareas de cursos. Leerla antes de rutear. Lo de cualquier otra persona va a
  alguien de esa lista que se comunique con ella, o al coordinador; si no hay quién, es una ambigüedad
  del gate. Nunca se propone una tarea a nombre de alguien fuera de la lista.
- **Otro miembro del equipo** (de esa lista) → **📑 Tasks** (Step 8a), con el `Project` del Step 3. Resolver
  el nombre/alias a **user ID** con el roster del reference. Si el alias no está,
  **preguntar**, no mapear por parecido. **un coordinador no es asignable** (jerarquía): si el único
  dueño natural es un coordinador, el item no se crea (ver reference). **la coordinadora de Córdoba sí es asignable:** es externa a BAISH pero
  guest de Notion, con su user ID en el roster del reference. Sus tareas de curso van a la
  edición de Córdoba, como las de cualquier miembro. Lo que salga de la weekly sobre el nodo
  o el evento de lanzamiento también va a la edición de Córdoba (o a `Cursos | General`) para
  que se vea en el tracker de cursos; los proyectos de Comunidad (`Evento | …`, `BAISH - Nodo
  …`) no los usa esta skill. "la coordinadora de Córdoba" y "el coordinador" suenan igual en el audio: sin contexto,
  es una ambigüedad del gate.
  - **Si el curso no tiene edición viva en 🪵 Projects**, se propone `Cursos | General` en el
    gate. Crear la edición es trabajo de `nueva-edicion-curso`, no de esta skill.
- **Vos (el coordinador)** → Super Productivity, NO Notion. Rutear por alcance (sale del/los
  curso(s) del item, Step 3):
  - Exclusiva del curso de Governance → proyecto **GA** (`03ir4-zmwh5rv1WI_aJz3`; se llamaba
    Frontier).
  - Exclusiva de EIAG → proyecto **EIAG** (`Owftbiscme5FIZ08ME76F`, D42).
  - Todos los cursos / sistema de cursos en general, incluida la plataforma ASTN → proyecto
    **Cursos** (`jm4uDP68X940eaX8s1pt1`).
  - No importa si esa tarea ya existe en Notion; lo tuyo va a SP igual (no bloquear por
    duplicado de Notion para las tuyas).
- **Acción directa** (cumple las condiciones de § Acciones directas) → no se crea tarea en Notion
  ni en SP y va antes que el ruteo de arriba: se hace en el Step 6b.
- **Dueño sin definir** → no se rutea todavía. Va a la lista de ambigüedades a resolver con
  El coordinador en el gate (Step 7). Una vez que él define el dueño, se rutea como arriba: si es un
  miembro, a Notion; si es él, a SP con el ruteo por alcance.

Las de SP solo con dueño el coordinador no se piden en el gate: se arman en el archivo de la página
«Tus tareas» (Step 7). Su `projectId` sale de este ruteo, y su `sectionId` (opcional) de las secciones de ese
proyecto en SP, como dice `../SKILL.md` § Reglas comunes.

### 6b. Acciones directas

Antes de armar el gate, hacer las que cumplen todas las condiciones de § Acciones directas, con
la herramienta que corresponda. Calendario: el id de la serie sale de `docs/cursos-ops-privado.md`
§ Calendario (la del miércoles está partida: la vigente cuelga de su `_R...`); se confirma con
`get_event`, que también da el valor anterior, y se escribe con `update_event` sobre la serie, no
sobre una instancia. Campo de SP: `sp-preflight` y releer con `list_tasks` (8b). Releer siempre
el resultado desde la fuente (un evento: `get_event` y una instancia futura con `list_events`).
Si el valor actual ya es el pedido, no se toca y se anota como ya hecho. Si la acción falla o no
se puede verificar, no se reintenta a ciegas (una escritura que no se pudo releer puede haberse
aplicado): baja al gate como ítem normal, con el error en una línea.

## Step 7 — Armar el gate en la vista tipo Notion y confirmar (gate único)

**El gate es una página de la vista tipo Notion** (`<PRIVATE_REPO_ROOT>/.claude/skills/sincronizar-template-curso/scripts/vista_template.py`,
la misma que usa `sincronizar-template-curso`; D115), no la terminal ni un archivo suelto: cada
tarea se ve como va a quedar en Notion y se acepta, rechaza o edita ahí (el documento de
Roughdraft de antes queda como Plan B). La sesión escribe el JSON de la página en
`<REPO_ROOT>/revisiones/<fecha de hoy>-weekly-cursos-vista.json`
y corre `python3 <PRIVATE_REPO_ROOT>/.claude/skills/sincronizar-template-curso/scripts/vista_template.py page <ese JSON>`,
que deja el `.html` al lado. Antes de seguir, comprobar que el JSON parsea (`python3 -c 'import json,sys; json.load(open(sys.argv[1]))' <JSON>`)
y que el `.html` existe y no está vacío (`[ -s <html> ]`); si algo falla, Plan B (el documento de
Roughdraft de antes), con una línea que dice por qué. No corre `serve`: lo lanza la plaquita. Después deja la tarea de SP
con su plaquita (`docs/reuniones-recurrentes.md` § Gate en la vista tipo Notion: tarea con plaquita en SP (post), cuyo follow-up sigue desde el Step 8 de este archivo) y termina el turno con
una sola línea en la terminal que dice qué quedó abierto. Una página de Notion no sirve: el MCP
no puede borrarla ni mandarla a la papelera, y cada gate dejaría una página vacía.

**Forma de la página** (el esquema del JSON está en el encabezado de `vista_template.py`; lo que no
tiene su lugar ahí no se agrega):

- **Arriba, `ambiguities`:** lo que la skill no pudo interpretar y el usuario tiene que explicar.
  Una lectura con respaldo en dos fuentes es una sugerencia y va en su tarea; lo que depende de un
  nombre ilegible o que no está en el roster, de una sola fuente dudosa o de una atribución que el
  audio no da (quién dijo qué) va acá, con `letter`, `text`, `assumed` (qué se asumió) y `affects`
  (los `id` de los nodos que dependen). Se responde en la página, en su caja o en su hilo con
  Claude. Lo que dependa de una ambigüedad sin respuesta no se carga. No se resuelve adivinando:
  una lectura dudosa escrita como hecho es el modo de falla (pasó con "el coordinador", el 7/10). Un ítem
  con varias opciones (otro dueño, otro proyecto) también es una ambigüedad, no una tarea con
  opciones. Algo asignado a dos personas no lo es: va como una tarea por persona (`../SKILL.md`
  § Reglas comunes, D121).
- **Tus tareas de SP van en la pestaña «Tus tareas»** (D91, D135): las `Crear en SP · Cursos / SP · GA / SP ·
  EIAG` cuyo dueño es el coordinador (por el texto de las fuentes o porque ya lo resolviste) se
  proponen en el archivo de «Tus tareas» (`../SKILL.md` § Reglas comunes, «Tus tareas de SP: página
  tipo SP»). Se corre `compromisos.py page` sobre ese archivo antes que `vista_template.py page`, y el
  JSON de la vista lleva `spTab` con el `.html` que dejó (`docs/reuniones-recurrentes.md` § Gate en
  la vista tipo Notion, paso 1b): una sola página, con esos ítems en su propia pestaña. Los crea
  «Crear» de esa pestaña, no «Listo», que lo pide antes de aceptarse. Un ítem cuyo
  dueño es una ambigüedad queda en la vista como **Crear en SP · …**, y si la respuesta lo hace
  tuyo se crea con la mecánica del Step 8b.
- **Un nodo por tarea**, con `numbering: false` (las tareas de la reunión no llevan número),
  agrupado en un árbol por destino: **Crear en 📑 Tasks**, **Cambiar una tarea existente** y, si
  aparece, **Cambio de proceso**; más **Crear en SP · Cursos / SP · GA / SP · EIAG** solo para los
  ítems cuyo dueño es una ambigüedad. El título es el de la tarea. Las propiedades, en `props`
  y en el `schema` del árbol: `Assignee` (`person`, con el roster como `options`, `{name, id}`),
  `Project` (la edición, `Cursos | General` o `Cursos | ASTN`), `Dates` (la fecha límite, si la
  hay) y `Priority` solo si hubo señal. El `body` es la descripción final (el DoD o la nota que
  le va a quedar), para revisarla y corregirla ahí. Los sub-items van como `children` del nodo
  madre. Un cambio a una tarea existente es un nodo con `change.type: "edit"` y el `id` real de la
  página de Notion: con `proposedBody` si cambia el DoD, o, si cambia una propiedad, con el valor
  nuevo en `props` y `change: {type: "edit", label: "Cambia <propiedad>", from: "<valor anterior>"}`
  (la etiqueta del nodo dice qué cambia y `from` aparece como «antes: …»). Sin `proposedBody` ni
  `label`, la etiqueta es «Cambia».
- **Aceptado o rechazado:** un nodo que salió claro de la reunión, con el dueño dicho en voz alta
  y sin duplicado, arranca aceptado; el usuario lo rechaza con Rechazar (lo que antes era
  destildar). Lo que el usuario ya respondió en un comentario arranca como lo respondió. Rechazar
  una tarea madre deja afuera sus sub-items. Un nodo sin `Assignee` no se carga (Step 6): se
  muestra con `Assignee` vacío y la respuesta a su ambigüedad lo completa. El contexto de un nodo,
  solo cuando hay algo que resolver, va en `change.why`.
- **Los mensajes, en `messages` (Step 8e).** Un solo mensaje, `to` `#curso-coord`, `channel` `Slack
  #curso-coord`, con el texto del 8e tal cual se mandaría, sin la línea de Granola y con `{link}`
  donde va el link de cada tarea. Sin `noAccept` y con `accepted: false`: llega a otras personas
  y sin un sí no se manda (un mensaje sin aceptar y sin comentario es un no, y un comentario
  gana sobre su estado). Rechazarlo equivale a «lo mando yo, no se publica nada». Aparte, solo si
  la nota todavía no está en la carpeta «Cursos» de Granola (8e), otro mensaje con `channel:
  "Granola (acción)"` y el texto de la línea `Granola: <URL de la nota>`, también con `accepted:
  false`: aceptarlo suma la nota a la carpeta y la línea al mensaje, rechazarlo no hace ninguna
  de las dos.
  - El DM de aviso (8d) de cada persona con tareas nuevas que no está en `#curso-coord`, con el
    texto ya redactado como lo manda el 8d.
  - Todo otro mensaje que la reunión pida, que se edita y se acepta o rechaza en la página.
- **Solo lectura, en `readonly`** (plegadas), para que se vea que el diff los consideró: **Ya
  trackeado** (con la tarea que lo cubre), **No se crea** (los pasos del protocolo, con el paso
  que los cubre), **Sin tarea concreta** (en la Weekly Cursos, sin los pedidos que van en el mensaje del 8e),
  **Agenda sin tratar** (los temas de la `Agenda de la
  reunión` que no aparecen en el resumen ni en el transcript; pueden haberse tratado sin grabar,
  se listan igual, D35) y **Ya hecho sin tu revisión** (una línea por acción directa: qué se hizo,
  dónde, valor anterior, cómo se verificó). Las **fuentes que no se pudieron leer** van en
  `unreadSources`, una línea por fuente, que la página muestra a la vista: sin eso el gate parece
  completo cuando no lo está (#22). Si el usuario pide en un hilo que un ítem se haga directo
  ("hacela directa vos"), se hace al leer el resultado solo si cumple las otras condiciones (si
  no, se responde en su hilo qué falta); se verifica, suma su línea y no se carga como tarea.

**Resolver antes de crear.** Las ambigüedades (dueño, proyecto o prioridad sin definir,
conflictos entre fuentes, posibles duplicados) se cierran en la página antes de escribir.
Ninguna tarea se crea sin dueño, "a confirmar", ni con una nota de discrepancia adentro: el
conflicto se resuelve en el gate y la tarea sale limpia.

**La descripción final de cada tarea va en la página** (el DoD/nota que le va a quedar, en el
`body` de su nodo), para revisarla y corregirla ahí. Va al grano pero deja claro el scope, para
que quien la reciba tenga contexto suficiente.

**Regla de contenido (no agregar de más).** Poner SOLO lo que el usuario pidió o que está
fundamentado en la fuente. No inventar prioridad ni otros campos; no editorializar en la
descripción (nada de "se solapa con…", "queda en backlog hasta…" salvo que el usuario lo
pida). Al grano. La descripción tampoco menciona la fuente (Granola, la weekly, el acta ni un link a la nota), y las fechas límite van en la propiedad `Dates` / `deadlineDay`, nunca en la descripción.

**Gate estricto.** Abrir la página NO es aprobarla. No se escribe nada (Notion ni SP), salvo las
acciones directas, hasta que el usuario toque **«Listo»**, que escribe `<mismo nombre>-resultado.json`.
Excepción: tus tareas de SP que van solo a SP no están en la página; las crea la página «Tus
tareas» cuando apretás «Crear», sin depender de «Listo». Todo lo demás espera el resultado.
Recién ahí se lee `<mismo nombre>-resultado.json` entero (cada nodo con su `change.accepted`, sus
`propEdits` y `bodyEdit`, su título y su lugar en el árbol como quedaron; las respuestas de
`ambiguities`; los `messages` con su texto final y sus hilos; el hilo `general`) y
`<mismo nombre>-comentarios.json`, y se carga solo lo aceptado, con los títulos, propiedades y
cuerpos como terminaron (el valor de una propiedad es el de `propEdits.<nombre>.to` si lo hay, y
si no el del JSON de la página; para `Assignee` ese `to` trae también `toId`). Un nodo aceptado
con un dato vacío (ej un dueño sin nombre) no se crea: se reporta. Si el usuario decide algo en
la terminal en vez de la página (ej: **"CARGAR"** o **"listo"**), vale lo que dijo ahí.

Leer también todo hilo de comentarios, los de las ambigüedades y los mensajes y el general
incluidos: ahí se pueden sumar tareas, prioridades, fechas o reglas. Cada hilo se contesta en
`<mismo nombre>-respuestas.json` (`threadId` del hilo: el `id` que trae en el resultado). Se carga
lo que quedó resuelto, y lo que no quede claro vuelve en una segunda vuelta, que es una página
nueva por vuelta (cada página recibe una sola respuesta y queda de solo lectura): se carga lo
claro y se anota en `-aplicado.json`; después se escribe `<fecha>-weekly-cursos-r2-vista.json`
(la tercera, `-r3-vista`) solo con lo abierto, con la pregunta de Claude en `ambiguities`, se
corre `page` sobre ese JSON, se suma una plaquita en la misma tarea de SP y el último mensaje
cierra con `TURN: yours` (`docs/reuniones-recurrentes.md` § Gate en la vista tipo Notion: tarea con plaquita en SP (post), paso 5b; el nombre termina en `-vista.html`
para que el opener lo empareje). Esta sesión carga solo lo aceptado que los `-aplicado.json` de las
páginas anteriores no marcan como cargado. Lo que ya se cargó no va (D37).

## Step 8 — Crear y verificar (solo tras el OK)

Crear únicamente lo aceptado en el gate. Dos destinos:

### 8a — Tareas de otros miembros → Notion 📑 Tasks

```
mcp__notion__notion-create-pages(
  parent={"type": "data_source_id",
          "data_source_id": "<ID>"},
  pages=[{
    "properties": {
      "Task name": "<acción>",
      "Status": "Not Started",
      "Assignee": ["<user id del roster>"],
      "Project": ["<URL de la edición, o de Cursos | General o Cursos | ASTN>"],
      "DoD": "<contexto/DoD>"
    }
  }]
)
```

- **Usar user IDs y URLs de proyecto reales** (roster del reference, Step 4), nunca el
  nombre escrito en el gate (display ≠ argumento). El nombre se resuelve con el roster; si no
  está o es ambiguo, se pregunta.
- **`Priority` solo con señal** (Step 3): `HIGH` · `MED-HIGH` · `MEDIUM` · `MED-LOW` · `LOW`.
  Sin señal, no va. Una tarea `low priority` sale con `"Status": "Backlog"`.
- **Fecha límite en la propiedad, nunca en la descripción.** Solo si la reunión fija una: un
  solo día en `Dates` (D23), `"date:Dates:start": "<ISO>"`, `"date:Dates:is_datetime": 0`, sin
  `end`. No en el `DoD` ni en el cuerpo, y `Due Date` queda vacío.
- **Sub-item nativo.** Si el item es sub-paso de una tarea madre (existente, o una paraguas
  nueva que creás primero), agregar `"Parent task"` y `"Parent item"`, las dos con
  `["<URL de la tarea madre>"]`: la vista de la edición anida por `Parent item`, y con solo
  `Parent task` la tarea aparece plana. Si la madre es nueva, crearla antes para tener su URL.
- **Toda tarea de Notion sale con `Assignee` definido.** El dueño se resolvió en el
  gate; no se crean tareas sin asignar. Si en el gate quedó como tuya, no va acá sino a SP
  (8b).

### 8b — Tus tareas → Super Productivity

**Las de SP solo (dueño el coordinador) las crea la página «Tus tareas»,** no este paso: la sesión
escribe el archivo de propuestas y corre `compromisos.py page` en el Step 7 (`../SKILL.md` §
Reglas comunes). La página las crea sin fecha, con `deadlineDay` si hay, y verifica; el
follow-up de la vista relee, antes de cargar lo demás, `<mismo nombre>-resultado.json` (el nombre del archivo de propuestas, sin `.json`) y confirma cada tarea en SP. Lo de
abajo vale para lo que sí se crea desde acá: los ítems que eran una ambigüedad de dueño y que la
revisión de la vista tipo Notion hizo tuyos, y el Plan B si la página de SP falla (D91).

Pre-flight (regla `sp-preflight`): tener leído `setup-tecnico-sp.md` y **verificar la app
abierta** antes de escribir.

```bash
# 1) el bridge tiene que estar conectado; si connected=false, FRENAR este paso y avisar
python3 <PLANNING_REPO>/scripts/sp.py check-connection

# 2) crear (projectId: Cursos jm4uDP68X940eaX8s1pt1  |  GA 03ir4-zmwh5rv1WI_aJz3  |  EIAG Owftbiscme5FIZ08ME76F)
python3 <PLANNING_REPO>/scripts/sp.py call create_task \
  '{"title":"<acción>","projectId":"<Cursos|GA|EIAG>","notes":"<DoD/contexto, sin mención a la fuente>"}'
```

- **Sin fecha por default.** No setear `dueDay` ni `dueWithTime` salvo que el usuario lo
  pida. Después de crear, verificar que la tarea quedó sin fecha (`dueDay` / `dueWithTime` /
  `plannedAt` en null). Si una versión de SP le auto-agenda "hoy", limpiarla o recrear con
  `batch_update_tasks` (que no auto-agenda).
- **Fecha límite → `deadlineDay`, nunca en las notas.** Si la reunión fija una fecha
  límite, pasarla en `deadlineDay` (formato `YYYY-MM-DD`; confirmar nombre/formato en
  `setup-tecnico-sp.md`), no en `notes`. Es distinto de `dueDay`/`dueWithTime` (fecha
  agendada), que siguen sin setearse por default. **Verificar que quedó:** releer la tarea con
  `list_tasks` (devuelve `deadlineDay` cuando existe) y confirmar el valor. El 7/10 dos tareas
  quedaron sin fecha límite aunque las llamadas contestaron `success` (D48). Además,
  `batch_update_tasks` descarta `deadlineDay` al crear (verificado el 7/10): si la tarea se
  creó así, la fecha se setea después con `update_task`.
- Para dejarla en el backlog: `sp.move_to_backlog(taskId)` (el wrapper avisa si el proyecto
  no tiene backlog habilitado; no forzar).
- Si `check-connection` da `connected: false`, la app está cerrada: NO se crean las de SP,
  se reportan como pendientes.

### 8c. Verificar

**Verificar (no fallar en silencio, #22).** Notion: cada create devuelve una URL. SP:
`create_task` devuelve `taskId`. Confirmar cada una; si algo no devolvió id/URL, es un
fallo y no se da por hecho. Además, releer cada tarea creada en Notion
(`notion-fetch` sobre su URL) y confirmar tres cosas: que su `Project` es uno de los
permitidos en el Step 3 (con `Team/Area = Cursos`, así sale en el tracker), que cada
sub-item tiene `Parent task` y `Parent item` apuntando a la misma madre, y que el
`Assignee` quedó puesto. Un create puede contestar OK y dejar un campo vacío (#22): lo que no
coincide se corrige con `notion-update-page` y se vuelve a leer. **Lo que se cargó bien no
se reporta** (D37): al cerrar se dice solo lo que falló, lo que quedó bloqueado y lo que
falta definir.

Con todo verificado, escribir `<mismo nombre>-aplicado.json` (`{"at","items":[{"treeKey","nodeId","ok","why"?,"url"?}]}`,
un ítem por tarea creada o cambiada, con su URL de Notion; si ya existía de una vuelta anterior, se
le suman los ítems nuevos): la página lo muestra como ✓/✗ en cada tarea. Después, seguir con los
aviso: el 8e. Si algo falló, decir qué quedó sin cargar.

### 8d: Mecánica de los avisos por DM (la usa la leadership, Step 8c)

La Weekly Cursos no manda DMs a cada persona: manda el mensaje al canal del 8e, con las tareas y
los pedidos de todas juntas (D120). La excepción es una persona de esa corrida que no está en
`#curso-coord` y tiene tareas nuevas (comprobar con `slack_list_channel_members`; por ejemplo
La coordinadora de Córdoba): recibe su DM de este paso, con su tarjeta `DM Slack` en la página, y no figura en el
mensaje del 8e. Este paso es también la mecánica y el formato de los avisos por DM que reusa
`post-weekly/reuniones/leadership.md` Step 8c (D44).

Asignar en 📑 Tasks solo deja el aviso en el inbox de Notion, así que cada persona
del equipo que terminó la corrida con tareas a su nombre recibe un DM por Slack (D44).
Cuentan las tareas nuevas y las que ya existían y quedaron a su nombre. No se avisa un cambio
de DoD o de estado, y no reciben aviso el coordinador (lo suyo va a SP) ni un coordinador.

**Se mandan directo.** Con lo del 8a verificado, cada aviso se manda sin espera de «Listo»
ni de MANDAR: las tareas ya las aprobaste en el gate del Step 7 y esa aprobación cubre el aviso.
El texto de cada aviso es el de su tarjeta en `messages` de la página, con su edición
final; de ese texto se saca la línea de cualquier tarea que se rechazó o no se pudo cargar, y no
sale el aviso de quien se quedó sin tareas. Después se suma al
`<mismo nombre>-aplicado.json` el arreglo `messages` (`[{"id","ok","why"?,"url"?}]`, el `id` de
cada mensaje de la página y el link del mensaje enviado, a la app de Slack: `../SKILL.md` § Reglas comunes): la página lo muestra como ✓/✗ con su
link en la tarjeta de cada mensaje, y es el registro de lo que se mandó.

**El mensaje, en la voz del coordinador** (sale de sus DMs al equipo):

- Una tarea: `Te asigné una tarea nueva en el tracker de cursos: <tarea>. Te dejo el link: <link>`
- Varias: `Te asigné en el tracker de cursos las tareas que hablamos en la weekly:`
  y abajo una línea `• <tarea>: <link>` por tarea. Si en la corrida entró otra reunión, se
  nombra: `en la weekly y en la llamada con una colega`.
- Cada tarea, con su título en minúscula, como parte de la frase. Entre paréntesis va solo la
  fecha límite, `(para el 5/10)`, y las que tienen fecha van primero. Nada más: ni si la tarea
  ya existía, ni el estado, ni la prioridad.
- Rioplatense y con voseo, sin saludo (ya hablaron en la reunión, D46), sin despedida ni emojis.
  El mensaje arranca en el aviso, sin apodo; el apodo de `docs/cursos-ops-privado.md` § Avisos por Slack
  es el `to` de su tarjeta en la página. En el borrador de la página, donde va el link de
  cada tarea (todavía no existe) se escribe `{link}`, y al cargar se reemplaza por el link real.
- **A la coordinadora de Córdoba,** que es par del coordinador y no está a su cargo, no se le habla como a alguien del
  equipo: el arranque no es `Te asigné…` sino, por ejemplo, `Dejé a tu nombre en el tracker de
  cursos lo que quedamos en la weekly. Si algo no te cierra, lo ajustamos:`, y las líneas de
  tareas siguen igual. Es usuaria externa de Slack (Slack Connect, reference): el conector no le
  puede mandar nada, así que su borrador sale con `slack_send_message_draft` (se verifica con su
  `draft_id`) y al cerrar queda como pendiente del coordinador: mandarlo.

**Mecánica.** `mcp__claude_ai_Slack__slack_send_message` con el ID de Slack del roster como
`channel_id`, nunca con el nombre mostrado (display ≠ argumento). Si alguien no tiene ID en el
roster, buscarlo con `slack_search_users` por nombre (por mail en `keywords` no devuelve nada)
y confirmar que el mail del perfil es el del roster; si no coincide, no se manda y se reporta.
El MCP agrega "Sent using Claude" al pie.

**Verificar (#22).** Cada envío devuelve el link del mensaje; si no lo devuelve, es un fallo.
Al cerrar se dice solo a quién no le llegó (D37). La página y sus archivos quedan en
`revisiones/`, fuera de git.

### 8e: Un mensaje a #curso-coord con los compromisos (Weekly Cursos, miércoles)

Misma idea que el mensaje del Governance Squad (`reuniones/gobernanza.md` Step 5): el miércoles,
en vez de un DM por persona, un solo mensaje al canal de los owners, `#curso-coord`
(`<SLACK_CHANNEL_ID>`), con lo que se comprometió cada una. Lo pidió el coordinador el 2026-11-25 (D120): los
mismos recordatorios que reciben en Gobernanza, para que cada coordinadorx vea sus compromisos,
incluidos los que asumió y no son una tarea del tracker.

**Qué lleva.** Por persona (el owner de TAIS, el owner de Projects, el owner de Biocustodia, según quién haya asumido algo): sus tareas de
📑 Tasks de esta corrida, con su link, y sus pedidos (Step 3), uno por línea. Cuentan las tareas
nuevas y las que ya existían y quedaron a su nombre, como en el 8d; no un cambio de DoD ni de
estado. Las del coordinador no van (van a SP). La línea de «tarea sin dueño en Backlog» del mensaje de
Gobernanza no aplica: en cursos no se crean tareas sin dueño (§ Reglas de las tareas creadas).

```
Les dejo lo que salió de la weekly de hoy.
Granola: <URL de la nota>

El owner de TAIS, te quedaron a tu nombre:
• <tarea del tracker>: <link>
• <pedido que no es tarea>

El owner de Projects, te quedaron a tu nombre:
• ...
```

- **Tono, como en el mensaje del Governance Squad:** el mensaje no habla de «compromisos» ni de «pendientes»: abre con «lo que salió de la weekly» y cada bloque dice `te quedaron a tu nombre:` (`te quedó a tu nombre:` si es uno). Lo pidió el coordinador el 2026-11-25: en Gobernanza se dice de forma más sutil.
- **Voz:** la del coordinador, con la skill `humanizer` § Slack messages: rioplatense con voseo, sin
  saludo ni cierre, sin emojis y **sin arrobar** a nadie. El apodo de cada persona sale de
  `docs/cursos-ops-privado.md` § Avisos por Slack. Cada tarea con su título en minúscula como
  parte de la frase, y entre paréntesis solo la fecha límite, `(para el 5/10)`; las que tienen
  fecha van primero. Un pedido, como acción en infinitivo y en la voz del coordinador (`pasarme los
  documentos del TAR Latinoamérica`), sin link. Escanear el texto con el scan de `humanizer` y
  corregir cada hit.
- **La línea de Granola** (`Granola: <URL de la nota>`, la URL sale de `get_meetings` del
  Step 2a). Si la nota ya está en la carpeta «Cursos» (`<ID>`,
  porque el Step 2a la trajo de ahí), la línea va con el mensaje y no hace falta ninguna acción. Si
  no está (la grabó fuera de carpeta), se suma con el OK del gate: `mcp__granola__add_note_to_folder`
  con `note_id` y `folder_id`, que es idempotente, y solo entonces el mensaje lleva la línea. Si
  la acción no se aceptó o falló, la línea se saca y, si falló, se le avisa al coordinador en una
  línea.
- **Se manda con OK,** a diferencia de los DMs de la leadership (8d y 8c): el mensaje está en `messages` del gate y
  solo sale si quedó aceptado. Con las tareas del 8a y 8b ya verificadas, el texto es el de su
  tarjeta, con su edición final: `{link}` se reemplaza por el link real de cada tarea creada, y se
  saca la línea de cualquier tarea que se rechazó o no se pudo cargar. Quien se quedó sin tareas ni
  pedidos sale del mensaje, y si no queda nadie, no se manda nada.
- **Antes de mandar,** leer las últimas entradas de `<SLACK_CHANNEL_ID>` (`slack_read_channel`) para no
  duplicar un mensaje de esta misma weekly (idempotencia), y mandarlo con
  `mcp__claude_ai_Slack__slack_send_message` con ese ID como `channel_id`, nunca con el nombre
  mostrado.
- **Verificar (#22).** El envío devuelve el link del mensaje; si no lo devuelve, es un fallo y no
  se da por mandado. Sumar al `<mismo nombre>-aplicado.json` el arreglo `messages` con una entrada
  por el mensaje del canal y otra por la acción de Granola si hubo (`{"id","ok","why"?,"url"?}`, el
  `id` de cada tarjeta de la página y el link del mensaje enviado). Al cerrar se dice solo lo que
  no se mandó o falló.

## Notes

- **Idempotente por diseño.** Correrla de nuevo sobre la misma weekly no duplica: en la 2da
  corrida el Step 5 ya encuentra las tareas creadas y no las re-propone. Igual, ante la
  duda, el gate del Step 7 es la red final.
- **Ampliar scope.** Procesa la última weekly de cursos, la del miércoles. Para otra reunión, se suma su fila en `docs/reuniones-recurrentes.md` (y su
  archivo en `reuniones/` si tiene reglas propias).
- **Los únicos mensajes que manda** son el de `#curso-coord` de la Weekly Cursos (8e), que sale
  solo si lo aceptás en el gate, y el DM del 8d a quien tiene tareas nuevas y no está en
  `#curso-coord`, que sale solo una vez creadas las tareas que aprobaste. No manda mails.
- **El tracker no reemplaza al protocolo.** Esta skill ejecuta (crea tareas); los criterios
  de por qué/cuándo/quién decide viven en "Protocolo general para cursos de BAISH" en Notion.
- Si un action item describe un cambio de proceso reutilizable (no una tarea puntual),
  puede corresponder un cambio al molde de ediciones, no una tarea activa. En la duda, proponerla como tarea
  y anotarlo.
