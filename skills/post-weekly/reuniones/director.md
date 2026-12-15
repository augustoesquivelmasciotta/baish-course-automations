> **Archivo de reunión de `post-weekly`:** 1:1 con el director (viernes 14:30, 30 min). El flujo común y la
> tabla: `../SKILL.md` y `docs/reuniones-recurrentes.md`.

# Post del 1:1 con el director: tus tareas a SP

Del 1:1 solo salen tus tareas. No hay minuta, no hay tareas del equipo y no se manda mensaje.

## Step 1. Leer

- La nota del 1:1 en Granola: puede haberla capturado el director (carpeta "1on1 - el coordinador <-> el director",
  en la tabla) o vos. Si hay dos notas de la misma reunión, se fusionan.
- Si la nota no tiene próximos pasos claros, la transcripción (`get_meeting_transcript`).
- Tu nota a mano de ese 1:1 en 📝 Meeting Notes, si existe (tabla § Tus notas a mano).

## Step 2. Proponer tus tareas

- Solo los próximos pasos cuyo responsable sos vos. Los del director se listan en el gate como
  "Lo que quedó en manos del director" (el `info` de la página, Step 3), sin cargarse: el próximo pre del 1:1 los levanta.
- **Destino en SP por alcance**, como en `docs/cursos-ops-privado.md` § Super Productivity
  (Cursos, GA, EIAG, Gobernanza). Lo que no entra en ninguno va a SP Inbox, sin fecha y sin
  proyecto.
- **No duplicar:** cruzar con tus proyectos de SP (match semántico, como en
  `post-weekly/reuniones/cursos.md` Step 5).
- Algo que es de un equipo (una tarea para alguien de cursos, una de la task force) no se carga
  desde acá: va como línea de `info` de la página, para que lo lleves a su reunión (no hay otro
  gate para el director). Si no hay página (no hay propuestas), va en el reporte final de una línea.

## Step 3. La página «Tus tareas» y la carga

El gate de la terminal se reemplazó por la página «Tus tareas» de `compromisos.py` (D91;
`../SKILL.md` § Reglas comunes, «Tus tareas de SP: página tipo SP»). Va sola, con su plaquita: el
1:1 con el director no tiene tareas en Notion ni mensajes, así que no hay vista tipo Notion que la lleve
como pestaña (D135):

1. Escribir `<REPO_ROOT>/revisiones/<YYYY-MM-DD>-director-tareas-sp.json` con el esquema de
   propuestas del paso 6 de `compromisos-sin-sp` (Planificación,
   `.claude/skills/compromisos-sin-sp/SKILL.md`: `projectId`, `parentId`, `list`, `urgent` /
   `important` según las reglas de su paso 5b, `tagWhy`, `unsure`, `detail`, `source`;
   `parentId` es el id de una tarea abierta de SP o el `id` de otra propuesta del mismo archivo), con
   `context` (`kind: reunion`, `title: "Tus tareas · 1:1 con el director <dd/mm>"`, `meeting`, `date`),
   una tarea por próximo paso tuyo (`projectId` por el alcance del Step 2, `detail` sin la
   fuente, `deadlineDay` solo si la reunión fija una, `source` con la cita y el link a la nota)
   y, en `info`, una línea por cada ítem de «Lo que quedó en manos del director» (se muestran, no se
   cargan). Lo que no entra en ningún proyecto va a SP Inbox, como antes, con `projectId` =
   `INBOX_PROJECT` (el id que usan SP y `compromisos.py`); nunca un `projectId` vacío.
2. Correr `python3 <PLANNING_REPO>/scripts/compromisos.py page <archivo>`; no
   correr `serve`.
3. Crear o reusar la tarea de SP `Revisar tareas 1:1 con el director (<dd/mm>)` (proyecto Cursos,
   `dueDay` de hoy; `docs/reuniones-recurrentes.md` § Gate en Roughdraft, paso 1) y escribirle la
   plaquita del `.html` (§ Tus tareas: página tipo SP de ese documento). Sin próximos pasos tuyos
   no hay archivo, página ni plaquita. Si `<mismo nombre>-resultado.json` ya existe, no se rehace la
   página.
4. El follow-up lee `<mismo nombre>-status.json` y `<mismo nombre>-resultado.json` (el nombre
   es el del archivo de propuestas, sin la extensión), verifica cada tarea
   releyéndola en SP (#22), dice en una línea lo que falló y cierra con `TURN: done`.

Plan B: si la página falla pero SP anda, las tareas propuestas van a un documento de Roughdraft en
`revisiones/` con su tarea de SP Today (`bin/weekly-gate open post director`,
`docs/reuniones-recurrentes.md` § Gate en Roughdraft). Solo si SP o la plaquita fallan, se vuelve
al gate de la terminal (la tabla de tareas propuestas y `AskUserQuestion`). En los dos, con el OK, `batch_update_tasks` sin fecha salvo
que la reunión fije una, sub-tareas con `parentId` en una segunda llamada, releyendo los ids).

🔒 Lo que se dijo en el 1:1 no se copia a ningún lugar compartido.
