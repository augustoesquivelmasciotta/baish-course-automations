> **Archivo de reunión de `post-weekly`:** Governance Squad weekly. El flujo común y la tabla de reuniones: `../SKILL.md` y `docs/reuniones-recurrentes.md`. Hasta el 2026-10-13 era la skill `post-weekly-gobernanza`.

# Post-weekly del Governance Squad

Repite el flujo del 2026-10-13: Granola → minuta → tareas → mensaje al canal. Lo privado de la
task force (ids, permisos, propiedades de las bases) vive en `docs/cursos-ops-privado.md`
§ Task force de Gobernanza: leerlo antes de empezar. La decisión de que la task force tenga
tracker propio es D54 de `decisiones.md`; la de este flujo, D55, y la unificación en `post-weekly`, D56.

**Idioma:** con el coordinador, en inglés. Todo lo que se escribe (minuta, tareas, mensaje), en español
rioplatense.

**Qué hace sola y qué espera tu OK:**

| Paso | Sin OK | Con OK |
|---|---|---|
| Minuta | se escribe | |
| Tareas nuevas, cierres y asignaciones | | se crean o cierran |
| Tus tareas de bajo nivel (solo SP) | | se crean en SP al apretar «Crear» en la pestaña «Tus tareas» |
| Mensaje a #gobernanza-equipo | | se manda |
| Nota de Granola en la carpeta «Gobernanza» | | se suma |
| Update para el advisor de la task force (WhatsApp) | se arma y se muestra; lo mandás vos a mano | |

## Step 1. Encontrar la weekly

- `mcp__granola__list_meetings` de los últimos 7 días; la weekly es la que tiene "Governance
  Squad" o "Gobernanza" en el título y a el líder de Gobernanza o la coordinadora de Gobernanza entre los participantes. Si hay
  varias sin procesar, la más vieja primero.
- **Ya procesada:** en Minutas de Gobernanza hay una página cuya `Notas (Granola)` es la URL de
  esa nota y cuyo cuerpo ya no es el template vacío. Entonces solo se retoman los pasos que
  falten (tareas sin crear, mensaje sin mandar: buscarlo en el canal antes de nada).
- **Sin weekly, no hubo reunión** (ningún evento ese día ni nota de Granola para ella): decirlo en una
  línea y terminar; en una corrida automática, antes de terminar corre
  `<PRIVATE_REPO_ROOT>/bin/weekly-run-watch done post governance-squad`.
  No inventar una minuta.
- **Sin weekly, Granola todavía no terminó la nota:** decirlo en una línea y terminar sin llamar a
  `done`: la vigilancia la relanza más tarde (D114). No inventar una minuta.

## Step 2. Leer

`mcp__granola__get_meetings` con su id: el resumen y las notas privadas del coordinador. También tu
nota a mano de esa weekly, si existe (tabla § Tus notas a mano). La
transcripción (`get_meeting_transcript`) solo si un próximo paso no tiene dueño claro o el
resumen se contradice. Granola transcribe mal los nombres (un apellido transcripto como otro parecido): un nombre que no está en el reference ni en las tareas
abiertas es una ambigüedad del Step 6, nunca se corrige por parecido sin decirlo.

## Step 3. La minuta (sin OK)

- Página en Minutas de Gobernanza: la de esa fecha si existe; si no, crearla con el template
  "Minuta — Governance Squad" (`template_id` en el reference) y propiedades `Reunión` = `Weekly
  <d/m>`, `Tipo` = `Weekly`, `Formato` = `Meet`, `Fecha`, `Participantes` (user IDs del
  reference, solo quienes estuvieron) y `Notas (Granola)` = URL de la nota.
- Cuerpo, con `replace_content`:
  - `## Agenda de reunión`: un bullet por tema.
  - `## Desarrollo de la reunión`: un subtítulo en negrita por tema y bullets cortos con lo que
    se dijo y decidió.
  - `## Acuerdos`: un checkbox por próximo paso, con el dueño entre paréntesis al final.
- 🔒 **Sin montos ni presupuestos** (regla de cursos). Lo político, en términos neutros: qué
  riesgo se vio y qué se decidió, sin adjetivos sobre personas o espacios.
- Releer la página con `notion-fetch` y confirmar que tiene las tres secciones (#22).

## Step 4. Proponer las tareas (sin escribir)

El update semanal para el advisor no es una tarea: tiene su propio paso (Step 5b).

El líder de Gobernanza es tu manager y no se le asignan tareas chicas: un paso suyo que es un gesto de minutos
(comentar un borrador, mandar un mensaje, avisar a alguien, pedir algo) no se propone como tarea
y va como pedido en el mensaje (Step 5). Uno que es un entregable (un documento, una lista, algo
que se puede revisar) sigue siendo tarea.

Leer Tareas de Gobernanza (`notion-query-data-sources`, modo `rows`, `Estado` distinto de
`Hecha`) y cruzar cada próximo paso con match semántico:

- **Sub-tarea:** es parte de una tarea abierta, o un paso con varias acciones: va como
  sub-item nativo (`Parent item` con la URL de la madre).
- **Nueva:** no hay una tarea abierta que la cubra. Propiedades como en `post-weekly` (leadership)
  Step 6: `Tarea` empieza con un verbo, `Responsable` con el user ID, `Proyecto` uno de los
  existentes, `Estado` `Por hacer` (o `Backlog` si no tiene dueño), `Fecha` solo si hay fecha
  límite, `Prioridad`, `Descripción` con el contexto (tarea limpia: sin la fuente adentro, como en
  `reuniones/cursos.md` § Reglas de las tareas creadas).
- **Ya trackeada:** la cubre una abierta. No se crea; si la reunión le agregó contexto, se
  propone sumarlo a su `Descripción`.
- **Cerrada:** la reunión dice que ya se hizo. Se propone pasarla a `Hecha`.
- **Responsable explícito o nada:** sin dueño en la nota, va a `Backlog` sin `Responsable` y
  el mensaje lo dice. Nunca se asigna por inferencia.
- **Las del coordinador se separan en dos (D135).** Las que el squad necesita ver o seguir (un
  entregable del que depende alguien, algo que el líder de Gobernanza o la coordinadora de Gobernanza van a preguntar, un compromiso con
  alguien de afuera en nombre de la task force) van a Tareas de Gobernanza y además a SP ·
  Gobernanza (`docs/cursos-ops-privado.md` § Super Productivity; pre-flight `sp-preflight`), sin
  fecha, con el link a la tarea de Notion en las notas, como siempre. Las de bajo nivel (un paso
  tuyo que nadie del squad espera: ordenar un documento, preparar algo para vos, un trámite
  interno) van solo a SP · Gobernanza, en la pestaña «Tus tareas» de la página del Step 6: "si es
  de bajo nivel, no hace falta que lo vean". Cada una dice por qué va donde va: en la vista, en el
  `change.why` del nodo; en la pestaña, en el `why` de la propuesta (la tarjeta lo muestra como
  «Motivo» y no llega a las notas de la tarea). En la duda, a Tareas de Gobernanza. El coordinador la
  rechaza en la pestaña donde está; para pasarla al otro lado lo dice en las notas para Claude de
  la vista, y el follow-up la carga ahí con la mecánica del Step 7.

## Step 5. El mensaje

Para #gobernanza-equipo (`<SLACK_CHANNEL_ID>`), con la skill `humanizer` § Slack messages. La forma
que aprobó el coordinador el 2026-10-13:

```
Les dejo la minuta de la weekly de hoy, armada a partir de la nota de Granola con la transcripción: <URL de la minuta>
Granola: <URL de la nota>

El líder de Gobernanza, te quedaron a tu nombre:
• <tarea>
• <tarea>

La coordinadora de Gobernanza, te quedaron a tu nombre:
• <tarea>

<tarea sin dueño> quedó en Backlog, sin dueño.

<Nombre>, cuando puedas, <pedido>.
```

- Solo las tareas nuevas de esta corrida y las cerradas que valga la pena contar ("Ya quedó
  <tarea>"). Un bloque por persona con tareas; las del coordinador, como "Me quedaron:", y solo las que
  van a Tareas de Gobernanza (las de bajo nivel, que van solo a SP, no se cuentan).
- Los gestos del líder de Gobernanza (Step 4) van al final, como pedido con nombre: «el líder de Gobernanza, cuando puedas,
  dejale comentarios a los borradores de la coordinadora de Gobernanza».
- **Sin arrobar** a nadie, sin saludo ni cierre, y **sin logística de eventos** (horarios de
  llegada, quién va a qué panel): eso se habla en la reunión.
- La nota de Granola se suma a la carpeta compartida «Gobernanza» con el OK del gate (Step 7), y
  solo entonces el mensaje lleva la línea `Granola: <URL de la nota>`. Si no se suma (el coordinador
  no aceptó la acción de Granola, o falló), esa línea se saca; si falló, se le avisa al coordinador en una línea.
- Escanear el texto con el scan de `humanizer` y corregir cada hit.

## Step 5b. El update para el advisor de la task force

El advisor de la task force recibe un update de cada weekly: el coordinador se lo manda por WhatsApp, a mano. La skill arma el texto y lo deja en su propio bloque de código, para copiar
y pegar. Lo muestra en la página del Step 6 y queda esperando a que el coordinador lo mande: nunca lo
manda ni lo carga en ningún lado, así que no hay nada que aprobar. Es un texto aparte del mensaje
de Slack (otro texto, otro canal) y no genera ninguna tarea.

Ejemplo, el update de la weekly del 5/11:

```
Resumen de la reunión semanal

- <primer punto: lo que se ordenó o decidió en la weekly, en una o dos oraciones>
- <segundo punto: lo que se hace esta semana>
```

La forma, con sus marcadores:

```
Resumen de la reunión semanal

- <viñeta>
- <viñeta>
```

- Empieza con «Resumen de la reunión semanal», una línea en blanco y dos o tres viñetas con guion.
- Lo que está muy relacionado va en una sola viñeta.
- Se deja afuera lo de bajo nivel para un advisor: protocolos internos, logística, tareas chicas.
- El bloque lleva solo el texto a mandar: sin links, sin negritas ni otro formato de Markdown,
  para que se pegue en WhatsApp tal cual.
- Va en su propio bloque de código, para que al copiarlo no se deforme.
- En primera persona del plural, como habla la task force.
- 🔒 Sin montos ni presupuestos (regla de cursos).
- Escanear el texto con el scan de `humanizer` y corregir cada hit.

## Step 6. El OK (vista tipo Notion)

**El gate es una página de la vista tipo Notion** (`<PRIVATE_REPO_ROOT>/.claude/skills/sincronizar-template-curso/scripts/vista_template.py`;
D115 reemplaza al documento de Roughdraft de antes, que queda como Plan B), no la terminal. La
sesión escribe el JSON de la página en
`<REPO_ROOT>/revisiones/<fecha de hoy>-governance-squad-vista.json`
y corre `python3 <PRIVATE_REPO_ROOT>/.claude/skills/sincronizar-template-curso/scripts/vista_template.py page <ese JSON>`,
que deja el `.html` al lado. Si hay tareas tuyas de bajo nivel (Step 4), antes se escribe
`<REPO_ROOT>/revisiones/<fecha de hoy>-governance-squad-tareas-sp.json`
(esquema de `../SKILL.md` § Reglas comunes, «Tus tareas de SP»; `projectId` el de SP · Gobernanza,
del reference; el motivo en `why`), se corre `compromisos.py page` sobre él y el JSON de la vista
lleva `spTab` con el `.html` que dejó (`docs/reuniones-recurrentes.md` § Gate en la vista tipo
Notion, paso 1b). Antes de seguir, comprobar que el JSON parsea (`python3 -c 'import json,sys; json.load(open(sys.argv[1]))' <JSON>`)
y que el `.html` existe y no está vacío (`[ -s <html> ]`); si algo falla, Plan B (el documento de
Roughdraft de antes), con una línea que dice por qué. No corre `serve`: lo lanza la plaquita. Después deja la tarea de SP
con su plaquita, una sola aunque haya pestaña «Tus tareas» (`docs/reuniones-recurrentes.md` § Gate en la vista tipo Notion: tarea con plaquita en SP (post), cuyo follow-up sigue desde el Step 7 de este archivo) y termina el turno con
una sola línea en la terminal que dice que la revisión está en la tarea de SP. Sin plazo: no se
carga ni se manda nada hasta que llegue el resultado. `revisiones/` queda fuera de git. Si la
página de hoy ya existe (una segunda corrida), no se arma otra: se lee su resultado, o se reabre
con su plaquita.

**Forma de la página** (el esquema del JSON está en el encabezado de `vista_template.py`):

- **Arriba,** en `info` una línea con el link a la minuta ya escrita y, en `ambiguities`, solo si
  hay (nombres dudosos, dueño o proyecto sin definir), cada una con letra, qué se asumió y qué
  nodos afecta; lo que dependa de una sin respuesta no se carga.
- **Las tareas,** un árbol `Tareas de Gobernanza` con `numbering: false` y un nodo por próximo
  paso que va a la base (tus tareas de bajo nivel van en la pestaña «Tus tareas», Step 4), salvo
  el update para el advisor, que va en `messages`: título, `Responsable` (`person`,
  con el roster de la task force en `options`), `Proyecto`, `Estado` y `Fecha` si hay, y el
  `body` con la `Descripción`. Qué pasa con cada uno: nueva (`change.type: "new"`), sub-tarea
  (nodo `children` de su madre), cierre o contexto sumado a una tarea abierta (`change.type:
  "edit"`, con el `id` real de la página; un cierre lleva `change: {type: "edit", label: "Se
  cierra", from: "<estado anterior>"}` y `Estado` = `Hecha` en `props`, un cambio de propiedad
  `label: "Cambia <propiedad>"` con `from` el valor anterior, y un contexto sumado, `proposedBody`
  con la `Descripción` nueva) y, para un gesto del líder de Gobernanza, nada:
  va como pedido en el mensaje.
- **El mensaje,** en `messages`: el texto de `#gobernanza-equipo` tal cual se mandaría, sin la
  línea de Granola. Aparte, otro mensaje con `channel: "Granola (acción)"` y el texto de la línea
  `Granola: <URL de la nota>`: aceptarlo suma la nota a la carpeta «Gobernanza» y la línea al
  mensaje, rechazarlo no hace ninguna de las dos. Rechazar el mensaje de Slack equivale a «Lo mando
  yo, no se publica nada».
- **Siempre arrancan rechazados** (`change.accepted: false` en los nodos, `accepted: false` en los
  mensajes): cargar las tareas, cerrarlas y asignarlas, mandar el mensaje y sumar la nota a la
  carpeta llegan a otras personas, y sin un sí no se hacen. Un nodo o mensaje sin aceptar y sin
  comentario es un no, y un comentario gana sobre su estado.
- **Update para el advisor de la task force (WhatsApp):** un mensaje con `noAccept: true` y
  `channel: "WhatsApp (lo mandás vos)"`, con el texto del Step 5b; la página lo muestra con su
  botón Copiar y sin Aceptar ni Rechazar.
- **Lo técnico** (ids, propiedades de la base y lo de SP) va en el `change.why` y el `body` de
  cada nodo; las listas de solo lectura (`readonly`) y las fuentes sin leer (`unreadSources`) como
  en `post-weekly/reuniones/cursos.md` Step 7.

Una decisión que el coordinador escriba en la terminal sigue valiendo (`docs/reuniones-recurrentes.md`
§ Gate en la vista tipo Notion: tarea con plaquita en SP (post), paso 5).

## Step 7. Cargar y mandar (solo con OK)

Esto corre en el follow-up de la plaquita, después de «Listo». Si la vista tenía `spTab`, primero
se lee el resultado de la pestaña y se verifica cada tarea que creó en SP
(`docs/reuniones-recurrentes.md` § Tus tareas: página tipo SP, paso 3). Después se lee
`<mismo nombre>-resultado.json` entero (con sus hilos) y `<mismo nombre>-comentarios.json`: un
nodo o mensaje aceptado es un sí, uno rechazado o sin aceptar y sin comentario es un no, un
comentario gana sobre su estado, y lo que el coordinador corrigió (título, propiedades, cuerpo, texto del
mensaje) se aplica antes de cargar. Cada hilo se contesta en `<mismo nombre>-respuestas.json`.
Lo que no quede claro vuelve en una segunda vuelta, una página nueva por vuelta, como dice
`post-weekly/reuniones/cursos.md` Step 7: se carga lo claro, se escribe
`<fecha>-governance-squad-r2-vista.json` solo con lo abierto (pregunta de Claude en
`ambiguities`), con su plaquita en la misma tarea de SP, y el último mensaje cierra con
`TURN: yours`; esta sesión carga solo lo aceptado que los `-aplicado.json` de las páginas
anteriores no marcan como cargado.

1. Tareas: `notion-create-pages` sobre el data source de Tareas de Gobernanza; cierres con
   `update_properties` (`Estado` = `Hecha`) y su checkbox de `Acuerdos` tildado en la minuta. Las
   del coordinador que van a la base, además, en SP con `batch_update_tasks` (no `create_task`: la pone
   en Today); las de bajo nivel ya las creó la pestaña «Tus tareas».
2. Nota de Granola, solo si quedó aceptado el mensaje de `channel: "Granola (acción)"`: `mcp__granola__add_note_to_folder` con `note_id` y
   `folder_id` (el id de la carpeta, en el reference: `docs/cursos-ops-privado.md` § Task force de
   Gobernanza); es idempotente. Si falla, no se suma, se saca la línea de Granola del mensaje y se
   le avisa al coordinador en una línea.
3. Mensaje: leer las últimas entradas de `<SLACK_CHANNEL_ID>` para no duplicar y mandarlo con
   `slack_send_message`, con el texto como quedó aceptado en la página y la línea de Granola solo
   si la nota se sumó. Si el mensaje quedó rechazado o el coordinador dijo que lo manda él, no se manda.
4. El update para el advisor no se manda ni se carga en ningún lado: queda en la página.
5. Verificar (#22): releer las tareas creadas (conteo por `Estado` antes y después), las de SP
   por id, el link del mensaje y, si se sumó la nota, que esté en la carpeta
   (`mcp__granola__search_meetings` con `folder_id`).
6. Cerrar con lo que falta y nada más: lo que falló, lo que quedó sin dueño, lo que espera a
   El coordinador, incluido mandar el update a el advisor a mano. Terminar el último mensaje con
   `TURN: done`, o con `TURN: yours` si algo queda abierto en un hilo de la página. Antes de
   cerrar, escribir `<mismo nombre>-aplicado.json`
   (`{"at","items":[{"treeKey","nodeId","ok","why"?,"url"?}],"messages":[{"id","ok","why"?,"url"?}]}`)
   con un ítem por tarea creada o cambiada y un `messages` por el mensaje de Slack enviado y por
   la acción de Granola (con el link del mensaje, a la app de Slack: `../SKILL.md` § Reglas
   comunes); la página lo muestra como ✓/✗.

## Notes

- **Corre sola** los viernes a las 16:45 por la automatización de Orca "Post Governance Squad",
  que abre una sesión con `post-weekly` para esta reunión y la deja esperando tu OK en la tarea
  de SP con su plaquita (el gate es una página de la vista tipo Notion, con la pestaña «Tus
  tareas» si hay tareas tuyas de bajo nivel). Si la pedís a mano
  para procesar la weekly de hoy todavía sin procesar, abre la misma automatización y la
  programada se saltea (`docs/reuniones-recurrentes.md` § Automatizaciones de Orca).
- **Idempotente:** una segunda corrida sobre la misma weekly encuentra la minuta escrita y, si la
  revisión sigue pendiente, la página y la tarea de SP ya armadas (las reabre, no arma otras);
  tras el OK, encuentra las tareas creadas y el mensaje en el canal, y no repite nada.
- **No toca** 📑 Tasks, 🪵 Projects ni la página de la leadership: lo de la task force vive solo
  en sus bases privadas (D54).
