---
name: pre-weekly
description: Prepara la próxima reunión recurrente del coordinador según su fila en docs/reuniones-recurrentes.md: Weekly Cursos (miércoles), la leadership weekly (jueves cada dos semanas), la weekly del Governance Squad (viernes) y el 1:1 con el director (viernes). Para cada una hace solo lo que dice su fila y su archivo en reuniones/: la minuta compartida con la agenda y los campos de Estado de cursos en las weeklies de cursos, las novedades de Cursos y el seguimiento de lo comprometido en la leadership, y una lista privada de temas para la del Governance Squad y el 1:1 con el director. Lo que se escribe en un lugar compartido espera tu OK; no crea tareas ni manda mensajes. Corre sola antes de cada reunión por automatizaciones de Orca. Use when the user wants to preparar o planificar la weekly, armar la agenda de la reunión de cursos, armar las novedades de cursos para leadership, preparar el update de la task force, ver qué quedó colgado, qué le quiero plantear al director o al squad de gobernanza, or prepare for a recurring meeting.
---

# Pre-weekly: preparar una reunión recurrente

Una sola skill para todas las reuniones recurrentes. Lo que cambia de una a otra está en la
tabla `docs/reuniones-recurrentes.md` (una fila por reunión) y en su archivo en `reuniones/`.
Esta página es el flujo común; el detalle de cada reunión vive en su archivo. Decisión: D56.

**Idioma:** con el coordinador, en inglés. Lo que se escribe para otros, en español rioplatense.

## Step 0. ¿Qué reunión?

En una corrida automática (rama `auto-pre-`, ver Reglas comunes), lo primero, antes que cualquier otra cosa, es
`<PRIVATE_REPO_ROOT>/bin/weekly-run-watch start pre <slug>`, con el slug de la tabla de
`docs/reuniones-recurrentes.md` § Automatizaciones de Orca.

**¿La reunión es hoy?** Antes de leer nada más, mirar en el calendario (`list_events`, por la
serie o el título de § Calendario y Granola) si hay una instancia de esa reunión hoy. Si no
la hay (semana sin reunión, como la leadership que es cada dos semanas, o cancelada o movida a
otro día), decirlo en una línea y terminar: sin documento, sin tarea de SP y sin que cuente como
falla (en una corrida automática, antes de terminar,
`<PRIVATE_REPO_ROOT>/bin/weekly-run-watch done pre <slug>`).
Si el calendario no se puede leer, no es lo mismo: seguir. Este chequeo es de las corridas automáticas; pedido a mano, se prepara la próxima.

1. Si el pedido o el prompt de la automatización nombra la reunión, es esa.
2. Si no, la próxima de la tabla en el calendario (`list_events` de hoy y mañana, por serie o
   por título). Si hay dos posibles, preguntar con `AskUserQuestion`.
3. Una reunión que no está en la tabla: decirlo y ofrecer sumarle una fila. No improvisar.

## Step 1. Cargar

- Su fila de la tabla: qué arma el pre, dónde, y si su gate va en Roughdraft, en la terminal o no tiene (como los pres del Governance Squad y del director).
- Su archivo, `reuniones/<archivo>` (columna `Archivo`), entero.
- Los references que el archivo pide (`docs/cursos-ops-privado.md`,
  `docs/cursos-ops-reference.md`).

## Step 2. Hacer lo de esa reunión

Seguir el archivo de la reunión de punta a punta. Sus pasos ganan sobre lo general de acá,
salvo las reglas comunes de abajo, que valen para todas las reuniones aunque su archivo no las
nombre (excepto `Lo abierto vuelve hasta cerrarse`, que vale solo donde el archivo de la reunión
lo pide).

## Reglas comunes

- **Solo lo que dice la fila.** Si la fila no tiene un pre, decirlo en una línea y terminar.
- **Nada compartido sin OK.** Lo que se escribe en Notion compartido, en el estado de una
  edición o en tu página de la leadership espera tu OK en el gate de la fila (Roughdraft, D131).
  Las listas privadas de temas (Governance Squad y el director) no piden OK: se
  escriben directo en tu página privada de Meeting Notes.
- **Tus notas a mano primero:** antes de escribir, buscar si ya dejaste una nota para esa
  reunión en Notion (dónde mirar: columna `Tus notas a mano` de la tabla), por ejemplo un tema que
  te acordaste y anotaste. Si existe, lo que arma el pre se suma en esa misma página, debajo de lo
  tuyo y sin tocarlo, en lugar de abrir otro lugar; y tus temas cuentan como parte de la lista.
  Si la página es compartida, sumar ahí espera tu OK como cualquier escritura compartida. Lo
  🔒 de leadership nunca se escribe en una página que vea otra persona.
- **Lo abierto vuelve hasta cerrarse.** Lo trackeado y no hecho reaparece en cada reunión hasta
  que haya evidencia de que se cerró (tarea `Done`, checkbox tildado, lo dice un acta o lo
  muestra ASTN), sin importar de qué reunión salió. Donde el archivo de la reunión lo pide (hoy,
  las weeklies de cursos: `reuniones/cursos.md` Step 3), un mensaje de Slack también cuenta como
  evidencia, y se busca antes de arrastrar un ítem, con los hilos incluidos: una tarea abierta en
  un tracker no prueba que siga pendiente (D100). Cadena: cada pre escribe lo que sigue abierto, ítem por ítem, en la página que ya escribe para la reunión nueva, con la fecha
  de la reunión donde surgió por primera vez (`desde D/M`), que se conserva al arrastrarlo. Así
  la próxima corrida lee a lo sumo las últimas 2 instancias de esa reunión más los trackers (📑 Tasks,
  Tareas de Gobernanza, SP) de cualquier antigüedad. Un ítem sale con evidencia de cierre o cuando
  lo descartás (cada archivo dice cómo); si no, se arrastra. Vale para las reuniones cuyo archivo lo pide: hoy las weeklies de
  cursos (las que liderás), la del Governance Squad y el 1:1 con el director; la leadership queda
  como estaba, corta (D74). Una reunión que se sume y que liderás lo suma en su archivo.
- **El pre no crea tareas ni manda mensajes:** eso es de `post-weekly`. Lo único que puede
  tocar en un tracker, con tu OK, es pasar a `Done` una tarea con evidencia de cierre, donde el
  archivo de la reunión lo dice (hoy, las weeklies de cursos).
- **Corrida automática:** la sesión que abre la automatización hace todo lo que no necesita OK.
  Si el gate es un documento de Roughdraft (los pres del Governance Squad y del director no tienen: escriben directo en tu página privada, D72, y no dejan tarea), deja la tarea de SP Today con la plaquita (`bin/weekly-gate open`, D134) y termina su
  turno sin esperar por su cuenta (`docs/reuniones-recurrentes.md` § Gate en Roughdraft: tarea
  con plaquita en SP). La revisión puede llegar después de la reunión, sin plazo; hasta que
  llegue no se escribe nada. Esa sesión (la de la automatización: su rama de git, o el último segmento
  de su nombre tras la `/`, empieza con `auto-pre-`) corre `start` como
  primera acción (Step 0) y `<PRIVATE_REPO_ROOT>/bin/weekly-run-watch done pre <slug>` al llegar a su gate
  (documento y tarea de SP dejados; también un gate que vuelve a la terminal: lo llama antes de preguntar), al
  terminar de escribir en tu página privada (los pres sin gate: Governance Squad y el director) o cuando la fila de la reunión dice que no tiene
  pre o el calendario no tiene esa reunión hoy (Step 0). En cualquier otro corte anticipado no lo llama. Sin `done`, la vigilancia la
  relanza una vez y después deja una tarea en SP Today (D114). Una sesión cuya rama no es de automatización no
  llama a ninguno de los dos (sin rama `auto-` el script no deja marca).
- **Idempotente:** si el pre de esa reunión ya corrió (agenda escrita, lista armada), se
  actualiza lo que cambió, o se pregunta si el archivo de la reunión lo pide, y no se duplica.
- **Abrir la página al terminar (D120).** Cuando la corrida termina de escribir la página de
  Notion de la reunión (la de la weekly en Meeting Notes, tu página de la leadership, las páginas
  privadas de temas del Governance Squad y del director), la abre en una pestaña nueva de la app de
  escritorio de Notion, para que la tengas lista y no la busques antes de la reunión, y deja
  registrada la pestaña para que el post la cierre (D132):
  `<PRIVATE_REPO_ROOT>/bin/notion-tab open --slug <slug> --page <id> --title "<título>"`,
  con el slug de la tabla de `docs/reuniones-recurrentes.md` § Automatizaciones de Orca (el mismo
  del pre y del post) y el título exacto con que se creó la página. Va después de la
  verificación del paso de escritura, con el id de la respuesta del create o del fetch, nunca el
  de un título mostrado (display ≠ argumento). En las weeklies de cursos y en la leadership, esa
  verificación es la de después del OK del gate. También la abre cuando la corrida encuentra la
  página ya escrita (corrida repetida). Si la corrida corta antes de escribir o el gate sigue
  abierto sin página escrita, no abre nada. La línea que imprime el comando va a la terminal solo si dice que algo salió mal; entonces
  se dice en una línea y se sigue.
- **Verificar (#22):** releer lo escrito antes de darlo por hecho. Al cerrar, solo lo pendiente.
