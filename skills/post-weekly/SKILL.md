---
name: post-weekly
description: Procesa la última reunión recurrente del coordinador según su fila en docs/reuniones-recurrentes.md: Weekly Cursos (miércoles), la leadership weekly (jueves cada dos semanas), la weekly del Governance Squad (viernes) y el 1:1 con el director (viernes). Lee Granola y las otras fuentes de esa reunión, escribe la minuta donde dice su fila, cruza contra lo ya cargado para no duplicar, y propone las tareas del equipo (📑 Tasks o Tareas de Gobernanza), las tuyas (SP) y el mensaje de seguimiento (DMs o canal), solo los que esa reunión lleva. Las tareas y el mensaje de seguimiento esperan tu OK; los avisos por DM de tareas nuevas salen solos al cargarlas. Corre sola después de cada reunión por automatizaciones de Orca; pedida a mano para procesar la reunión de hoy todavía sin procesar abre la automatización como pestaña de Orca y la corrida programada se saltea. Use when the user wants to procesar la última reunión, pasar a tareas lo que salió de la weekly o de la leadership, cargar sus action items, armar el mensaje de seguimiento, ver qué tareas faltan aplicar, or sync a recurring meeting.
---

# Post-weekly: procesar una reunión recurrente

Una sola skill para todas las reuniones recurrentes. Lo que cambia de una a otra está en la
tabla `docs/reuniones-recurrentes.md` (una fila por reunión) y en su archivo en `reuniones/`.
Esta página es el flujo común; el detalle de cada reunión vive en su archivo. Decisión: D56.

**Idioma:** con el coordinador, en inglés. Lo que se escribe para otros, en español rioplatense.

## Step 0. ¿Qué reunión?

En una corrida automática (rama `auto-post-`, ver Reglas comunes), lo primero, antes que cualquier otra cosa, es
`<PRIVATE_REPO_ROOT>/bin/weekly-run-watch start post <slug>`, con el slug de la tabla de
`docs/reuniones-recurrentes.md` § Automatizaciones de Orca.

1. Si el prompt trae la marca `[automatización de Orca]` o la rama de git (`git rev-parse
   --abbrev-ref HEAD`) contiene `/auto-post-` (Orca nombra así el worktree de cada post
   automático), esta sesión es la corrida de la automatización: seguir, y nunca lanzar una
   automatización. Con cualquiera de las dos señales alcanza, y el script de abajo las vuelve a
   exigir en código. Si no hay ninguna, el coordinador lo pidió a mano desde cualquier sesión: si pide
   procesar la instancia de hoy de una reunión que tiene id de automatización post en
   `docs/reuniones-recurrentes.md` § Automatizaciones de Orca, resolver cuál es la reunión
   (mismos criterios que los puntos de abajo) y lanzarla con
   `<PRIVATE_REPO_ROOT>/bin/post-weekly-precheck launch <slug> <id>`
   (el mismo script del punto 6), y terminar, sea cual sea el resultado. Exit 0: se abrió la
   pestaña de Orca, decírselo en una línea (esa corrida abre un worktree y una pestaña de Claude
   igual que la programada). Exit 3: el script se negó (corrida de automatización, ya procesada
   hoy o ya lanzada hoy): pasarle el motivo en una línea; si es "ya procesada", resolver el
   pedido en la misma sesión como cualquier otro pedido a mano, y si es "ya lanzada hoy" (por
   ejemplo, la primera pestaña terminó porque Granola no tenía la nota), preguntarle con
   `AskUserQuestion` si la procesa en esta sesión. Cualquier otro código (orca falló, 127, 2):
   decirle en una línea qué falló y ofrecerle procesarla en esta sesión. Cualquier otro pedido a mano (una
   instancia anterior sin procesar, porque el prompt de la automatización pide la de hoy; ver
   qué tareas faltan aplicar, una reunión ya procesada, un seguimiento) y una reunión sin id de
   automatización se resuelven en la misma sesión, como siempre.
2. Si el pedido o el prompt de la automatización nombra la reunión, es esa.
3. Si no, la reunión de la tabla que ya pasó y no está procesada (Granola de los últimos 7 días,
   por título y carpeta); si hay varias sin procesar, la más vieja primero. Si hay dudas sobre
   cuál es, preguntar con `AskUserQuestion`.
4. Una reunión que no está en la tabla: decirlo y ofrecer sumarle una fila. Sus próximos pasos
   igual se pueden cargar a mano, pero no se improvisa un flujo.
**En una corrida automática, ¿hubo reunión?** Antes de leer nada más, mirar en el calendario (`list_events`, por la
serie o el título de § Calendario y Granola) si hay una instancia de esa reunión hoy o ayer (una corrida relanzada puede caer al día siguiente). Si no
la hay (semana sin reunión, como la leadership que es cada dos semanas, o cancelada o movida a
otro día), decirlo en una línea y terminar: sin documento, sin tarea de SP y sin que cuente como
falla (en una corrida automática, antes de terminar,
`<PRIVATE_REPO_ROOT>/bin/weekly-run-watch done post <slug>`).
Si el calendario no se puede leer, no es lo mismo: seguir. Este chequeo es de las corridas automáticas.

5. Granola todavía no terminó la nota: decirlo y terminar. En una corrida automática termina sin llamar a `done` y la vigilancia la relanza más tarde (D114); a mano, la próxima corrida la levanta.
6. Con la nota ya disponible, antes de procesar, dejar la marca de esa reunión con
   `<PRIVATE_REPO_ROOT>/bin/post-weekly-precheck stamp <slug> <fecha de la reunión>`
   (fecha `YYYY-MM-DD` de la instancia que se procesa, la de su nota de Granola o del
   calendario; el slug está en la tabla de § Automatizaciones de Orca; el script vive en
   cursos-privado y la skill corre desde worktrees de cursos). Si la fecha es la de hoy, la
   corrida programada se saltea por su precheck y no abre una segunda revisión
   (D90). Confirmar que el comando salió con 0 e imprimió la ruta de la marca; si no, decir en
   una línea que la corrida programada de esa reunión puede volver a procesarla, y seguir sin
   frenar.

7. **Cerrar la pestaña de Notion del pre (D132).** Con la marca ya puesta y antes de leer las
   fuentes, correr
   `<PRIVATE_REPO_ROOT>/bin/notion-tab close --slug <slug>`
   (el mismo slug del pre y del post, de la tabla de § Automatizaciones de Orca): cierra la
   pestaña que el pre dejó abierta con la página de esa reunión, solo si su título coincide
   exacto. No frena nada: si falla o no había pestaña, seguir. Lo que imprime va al resumen
   final de la terminal solo cuando falló. No corre en la sesión que solo lanza la
   automatización (`post-weekly-precheck launch`, punto 1), porque esa termina antes de llegar acá.

## Step 1. Cargar

- Su fila de la tabla: dónde va la minuta, adónde van las tareas del equipo y las tuyas, qué
  mensaje se manda y si el gate va en la vista tipo Notion, en Roughdraft, en la página «Tus tareas» o en la terminal.
- Su archivo, `reuniones/<archivo>` (columna `Archivo`), entero.
- Los references que el archivo pide.

## Step 2. Hacer lo de esa reunión

Seguir el archivo de la reunión de punta a punta. Sus pasos ganan sobre lo general de acá,
salvo las reglas comunes de abajo, que valen para todas las reuniones aunque su archivo no las
nombre.

## Reglas comunes

- **Solo las acciones de la fila.** Una columna que dice "no hay" (minuta, tareas del equipo,
  mensaje) es un paso que no se hace: no se arma, no se propone y no se pregunta.
- **Qué va sin OK:** lo que la fila marca como "sola" (hoy, la minuta del Governance Squad) y
  las acciones directas de la weekly de cursos y de la leadership (`reuniones/cursos.md`
  § Acciones directas), que se cuentan en el gate, y los avisos por DM de tareas nuevas de la
  leadership (8c, con la mecánica del 8d de `reuniones/cursos.md`), que salen solos una vez cargadas las tareas
  aprobadas. Las tareas, las asignaciones y el mensaje de seguimiento esperan tu OK en el gate de
  la fila, también el mensaje a `#curso-coord` de la Weekly Cursos del miércoles (8e, D120).
- **Tus notas a mano:** antes de proponer nada, buscar si dejaste una nota para esa reunión en
  Notion (dónde mirar: columna `Tus notas a mano` de la tabla). Lo que anotaste se lee como una
  fuente más, con la misma prioridad que Granola: un tema que escribiste y la reunión no tocó se
  propone como pendiente, no se descarta.
- **Qué se propone como tarea y qué no:** en las reuniones con gente que manejás (las weeklies de
  cursos), un próximo paso se propone como tarea nueva solo si cumple las tres. En las reuniones
  donde sos vos el manejado (el 1:1 con el director, la leadership weekly y la del Governance Squad) el
  criterio no aplica y tus próximos pasos se proponen como siempre. (1) Quedó acordado en la
  reunión (en Granola o en tus notas a mano) como paso a hacer, con dueño (si nadie lo tomó,
  sigue la regla «Responsable explícito o nada»): una idea que alguien ofreció no es tarea y
  queda en lo escrito de la reunión (la minuta o su página). (2) Tiene un resultado que se puede
  revisar o dar por hecho, como un documento, una lista o un contacto hecho: un gesto de
  minutos, como comentar un borrador, mandar un mensaje o avisar a alguien, no es tarea.
  (3) No es un mensaje o un aviso que se repite todas las semanas: ese tiene su propio paso en el
  archivo de la reunión; un documento que hay que preparar cada semana sí es tarea. Lo que no
  cumple no se carga como tarea: queda en lo escrito de la reunión (la minuta o su página). En la
  Weekly Cursos del miércoles, que no tiene minuta, lo que tiene dueño explícito sale como
  pedido en el mensaje a `#curso-coord` (`reuniones/cursos.md` Step 3 y 8e).
- **Sub-tareas:** un próximo paso con varias acciones concretas se carga como una tarea madre
  con sus sub-tareas, y uno que es parte de una tarea abierta va como sub-tarea de esa tarea, no
  como tarea suelta. En el gate se muestran anidadas. Mecánica por destino: 📑 Tasks y Tareas de
  Gobernanza, sub-items nativos (`Parent item` con la URL de la madre; en 📑 Tasks, también
  `Parent task`, ver reference). SP, en las tareas tuyas que van a la página tipo SP (más
  abajo): una madre nueva es una propuesta más y cada sub-tarea, a cualquier profundidad, lleva
  `parentId` = el `id` de la propuesta de su madre; una sub-tarea de una tarea abierta lleva el
  id de SP de esa tarea; la página las crea nivel por nivel. La mecánica de SP de siempre
  (`parentId` en un segundo `batch_update_tasks` después de crear la madre, porque un `tempId`
  no sirve como `parentId`) queda para todo lo de SP que no pasa por la página: el Plan B, lo que
  se crea en el Step 8b y las tareas del Governance Squad que también van a Tareas de Gobernanza
  (Step 7 de `reuniones/gobernanza.md`).
- **Responsable explícito o nada:** sin dueño en ninguna fuente, la tarea queda sin dueño (o es
  una ambigüedad del gate); nunca se asigna por inferencia.
- **Algo asignado a dos personas son dos tareas:** cuando el coordinador le asigna algo a dos
  personas ("a ambos", "a los dos"), se propone una tarea por persona, cada una con su parte
  (por ejemplo, la de su curso) y la misma fecha; no es una ambigüedad ni una tarea compartida.
  Si la parte de cada una no sale de las fuentes, el título lo dice igual para las dos y el gate
  lo deja editable (D121).
- **Links de Slack, a la app:** en `<mismo nombre>-aplicado.json`, el `url` de un mensaje
  enviado es el link a la app, `slack://channel?team=<SLACK_TEAM_ID>&id=<canal>&message=<ts>` (canal y `ts` de la respuesta de
  `slack_send_message`, el `ts` con su punto), nunca el permalink web
  (`~/.claude/rules/communication.md`).
- **Nombres:** Granola transcribe mal los nombres propios. Uno que no está en el roster ni en
  los references es una ambigüedad del gate; no se corrige por parecido sin decirlo.
- **El gate de las tareas de Notion es la vista tipo Notion.** En las weeklies de cursos, la
  leadership y el Governance Squad, las tareas del equipo (📑 Tasks o Tareas de Gobernanza), los
  cambios a tareas existentes, los mensajes de seguimiento, las ambigüedades y las listas de
  solo lectura son una página de `<PRIVATE_REPO_ROOT>/.claude/skills/sincronizar-template-curso/scripts/vista_template.py`
  por reunión, no un documento de Roughdraft (D115). «Listo» en la página escribe
  `<mismo nombre>-resultado.json` y reemplaza al Done Reviewing; los hilos con Claude se contestan
  en `<mismo nombre>-respuestas.json`; lo que se cargó y mandó queda en `<mismo nombre>-aplicado.json`
  (la página lo muestra como ✓/✗), y una segunda vuelta es una página nueva solo con lo abierto
  (`<fecha>-<slug>-r2-vista.json`). Con tareas tuyas solo de SP, la misma página lleva la pestaña
  «Tus tareas» (`spTab`, D135): una página y una plaquita por post. El detalle y la tarea de SP con plaquita:
  `docs/reuniones-recurrentes.md` § Gate en la vista tipo Notion: tarea con plaquita en SP (post). El 1:1 con el director no la usa
  (sin tareas en Notion). Plan B: si SP, la plaquita o la página fallan, el gate vuelve al
  documento de Roughdraft, con una línea que dice por qué.
- **Tarea en SP Today solo cuando hay algo que aprobar (D134).** La deja
  `<PRIVATE_REPO_ROOT>/bin/weekly-gate open post <slug>`
  (`docs/reuniones-recurrentes.md` § Gate en Roughdraft, paso 1), que también escribe la plaquita;
  la corrida la marca hecha con `weekly-gate resolve` cuando todo quedó aprobado y cargado. No se
  arma a mano con `sp.py` ni con `doc-link-note.sh`.
- **Corrida automática:** la sesión que abre la automatización hace lo que va sin OK. Si el gate
  es la vista tipo Notion (con su pestaña «Tus tareas» o sin ella) o la página «Tus tareas» sola, deja la tarea de SP con
  su plaquita y termina su turno sin esperar por su cuenta (`docs/reuniones-recurrentes.md`
  § Gate en la vista tipo Notion: tarea con plaquita en SP (post), y § Tus tareas: página tipo SP). La revisión puede llegar después de la reunión, sin plazo; hasta que llegue
  no carga ni manda nada. Esa sesión (la de la automatización: su rama de git, o el último segmento
  de su nombre tras la `/`, empieza con `auto-post-`) corre `start` como
  primera acción (Step 0) y `<PRIVATE_REPO_ROOT>/bin/weekly-run-watch done post <slug>` solo al llegar a su
  gate (documento o página listos, esperando tu OK; también el gate que vuelve a la terminal, como el del director o
  el Plan B: lo llama antes de preguntar) o cuando comprueba que no hubo reunión que procesar: el calendario
  no la tiene (Step 0) o muestra que no se realizó; también al terminar sin nada que cargar (por
  ejemplo el 1:1 con el director sin próximos pasos tuyos). No lo llama si corta porque Granola todavía no tiene la nota, falló una fuente o hubo cualquier error.
  Sin `done`, la vigilancia la relanza una vez y después deja una tarea en SP Today (D114). Una sesión cuya rama
  no es de automatización no llama a ninguno de los dos (sin rama `auto-` el script no deja marca).
- **Tus tareas de SP: página tipo SP.** Las tareas cuyo dueño es el coordinador y que van solo a SP no
  se revisan en la vista del equipo ni en la terminal: se proponen en la página
  «Tus tareas» de `compromisos.py` (fase 1; D91), que es una pestaña de la vista (D135). Entran: las
  `Crear en SP · …` de las weeklies de cursos, «Tuyo de Cursos» de la leadership, tus tareas de bajo
  nivel del Governance Squad (`reuniones/gobernanza.md` Step 4) y las del 1:1 con el director (lo del director
  va como `info`). Quedan en la vista: tus tareas del Governance Squad que el squad sigue y «Tuyo de
  Gobernanza» de la leadership (doble escritura con Tareas de Gobernanza), el equipo, los mensajes
  y toda ambigüedad de dueño; si la revisión hace
  tuyo un ítem así, el follow-up lo crea en SP con la mecánica de `reuniones/cursos.md` Step 8b
  (en la leadership, desde su Step 8a, que usa esa misma mecánica).
  - **El archivo.** La sesión escribe `<REPO_ROOT>/revisiones/<YYYY-MM-DD>-<slug>-tareas-sp.json`
    (slug: `weekly-cursos`, `leadership`, `governance-squad`, `director`) con el esquema de propuestas
    del paso 6 de `compromisos-sin-sp` (Planificación, `.claude/skills/compromisos-sin-sp/SKILL.md`),
    cuyos campos son `id` (único en el archivo), `title`, `projectId`, `parentId` (el id de una tarea abierta de SP o el `id` de otra
    propuesta del mismo archivo), `list`, `urgent` / `important` (booleanos, que se
    proponen con las reglas del paso 5b de `compromisos-sin-sp`), `tagWhy`, `unsure`, `detail` y
    `source`, más lo propio de la reunión: `context`, `info` y, por tarea, `deadlineDay`. Opcional por tarea:
    `sectionId`, la sección o sub-sección del proyecto que corresponde (se leen con
    `sp.call("list_sections", {"contextId": "<projectId>"})`, armadas como árbol con `parentSectionId`;
    por ejemplo, Cursos › «Ediciones en curso» › la de la edición); solo para una tarea suelta de la
    lista principal, sin `parentId` ni `list: "backlog"`; sin una que encaje, se omite. La página deja
    además tags, «Hacer el» (`dueDay`) y waiting; el archivo no los propone: el día lo pone el coordinador. `detail`
    es la descripción final, sin la fuente; la fuente va en `source` y se muestra en la tarjeta,
    nunca en las notas de la tarea.
  - **La página.** `python3 <PLANNING_REPO>/scripts/compromisos.py page <archivo>`
    deja `<mismo nombre>.html` al lado. La sesión no corre `serve`. En las weeklies de cursos, la
    leadership y el Governance Squad, la ruta de ese `.html` va en el `spTab` del JSON de la vista,
    que se arma después y la muestra como pestaña (`docs/reuniones-recurrentes.md` § Gate en la
    vista tipo Notion, paso 1b).
  - **Tarea y plaquita, solo cuando va sola** (el 1:1 con el director, o un Plan B de la vista):
    `bin/weekly-gate open post <slug>` sobre el `.html`, que crea o reusa la tarea de SP
    `Revisar tareas <reunión> (<dd/mm>)` y le suma la plaquita (`docs/reuniones-recurrentes.md`
    § Tus tareas: página tipo SP). Como pestaña no lleva plaquita propia.
  - **Sin propuestas, nada:** sin tareas para la página no hay archivo, página ni plaquita. Si
    `<mismo nombre>-resultado.json` ya existe (segunda corrida de la misma reunión), no se rehace
    la página: se lee ese resultado.
  - **El follow-up** (el de la vista cuando es pestaña, que lo hace antes de cargar lo demás; el
    suyo cuando va sola) lee `<mismo nombre>-status.json` y `<mismo nombre>-resultado.json`, verifica
    que cada tarea creada esté en SP como dice el resultado y dice en una línea lo que falló (con
    `ok:false` en el status, la causa). En la leadership además escribe en `Próximos pasos` solo las
    líneas de las tareas que la página creó (Step 8b). Sola, cierra con `TURN: done`.
  - **Plan B.** Si la vista falla, la página va sola con su plaquita. Si SP, el `.html` de SP o la
    plaquita fallan, esos ítems vuelven al gate de antes (la vista tipo Notion, Roughdraft o
    terminal según la reunión) y se dice por qué en una línea.
- **Idempotente:** una segunda corrida sobre la misma reunión encuentra lo ya cargado y lo ya
  mandado (leer el canal o el DM antes de mandar) y no lo repite.
- **Verificar (#22):** releer cada tarea por su id o URL y cada mensaje por su link. Al cerrar,
  solo lo pendiente: lo que falló, lo que quedó sin dueño, lo que espera al coordinador.
