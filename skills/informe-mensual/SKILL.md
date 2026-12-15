---
name: informe-mensual
description: Arma el informe de actividades del mes del coordinador para BAISH y lo lleva hasta la factura. Junta lo que le llevó tiempo en el mes (horas de Super Productivity, worktrees y repos, Granola, Slack), lo redacta en su voz en una página, lo renderiza en PDF con la estética de baish.com.ar, crea la entrada en la base «Informes mensuales» de Anytype (<ANYTYPE_SPACE>), lo revisa con él en Anytype, se lo manda al director para la conformidad y después prepara la Factura C para la Fundación y el mail a tesorería. No manda nada sin su OK. Usar cuando pida el informe del mes, el informe para el director, la conformidad, facturar el mes o "lo de fin de mes".
---

# Informe mensual y factura

Flujo que se armó en noviembre de 2026 con el informe de octubre. El mes es el anterior al de hoy, salvo que el coordinador diga otro. Todo lo que se escribe para otros va en español rioplatense; con él se habla en inglés.

Archivos:
- `<PRIVATE_REPO_ROOT>/informes-mensuales/`: un `AAAA-MM-informe-actividades.html` y su `.pdf` por mes, y `assets/` (logo, fuentes de la web).
- Revisión: `<REPO_ROOT>/revisiones/AAAA-MM-DD-informe-<mes>.md` (fuera de git).

## 1. Juntar lo hecho

Alto nivel, solo hechos con fuente. El informe se ordena por **lo que llevó tiempo**: los sistemas que armé y el trabajo de muchas horas van primero, y lo que fue una reunión o un mensaje no entra. Fuentes canónicas, en paralelo:

- **Super Productivity (canon del tiempo):** pre-flight de `sp-preflight` y el CLI `<PLANNING_REPO>/scripts/sp.py`. Pedir todas las tareas con `list_tasks(includeArchived=True, fields=["id","title","timeSpentOnDay","projectId","parentId"])`, sumar las horas de `timeSpentOnDay` de los días del mes por tarea y ordenar de mayor a menor. Entran los proyectos Cursos, GA, EIAG, Gobernanza y BAISH - varios, y de AI Upskilling, MC o Inbox solo lo que es para BAISH (por ejemplo el tracker de Slack). El tiempo de una tarea madre incluye el de sus subtareas: no sumar las dos. Las reuniones recurrentes y "Comms + gestión" no son viñetas. Una tarea de varias horas sin notas que no se puede identificar va a `Ambigüedades`.
- **Worktrees y repos (canon de lo construido):** `orca worktree list --json` (nombre, comentario, última actividad) y los commits y ramas del mes en cada repo de `<AREAS_PATH>*/` y en `~/.claude` (skills que sirven a BAISH, como `waiting-tracker`):
  `git -C <repo> log --all --since=AAAA-MM-01 --until=<primer día del mes siguiente> --author=<GIT_USER> --format='%ad %s' --date=short`, sin merges ni `session-progress`. Los commits de `propose-infra-change` cuentan para ver qué sistema se trabajó, no como ítem. `git for-each-ref --format='%(committerdate:short) %(refname:short)' refs/heads` muestra las ramas (worktrees) del mes aunque Orca ya las haya cerrado.
- **Cuenta:** Granola y Slack viven en la cuenta BAISH (`<EMAIL>`) de Claude, no en la personal. Si la sesión corre en la personal y esas herramientas no cargan (`orca account list` dice cuál está activa), correr la lectura con esa cuenta, solo lectura: `CLAUDE_CONFIG_DIR="$HOME/Library/Application Support/orca/claude-profiles/<ID>/home" claude -p "<pedido>" --allowedTools "<las herramientas de Granola y Slack de lectura>"`. Pedirle un resumen con fuente y fecha por ítem y que marque lo que no pudo confirmar.
- **Granola:** `search_meetings` con el rango del mes y `attended_only: true`; después `get_meetings` (de a 6) para las weeklies de cursos, la leadership, el 1:1 con el director y el Governance Squad. Las notas alcanzan; el transcript solo para un dato puntual.
- **Slack:** `slack_search_public_and_private` con `from:<@<SLACK_USER_ID>> during:<mes>` en canales públicos y privados.
- **Notion:** solo si hace falta confirmar el estado de una edición en 🪵 Projects.

Cuidados:
- Granola transcribe TAIS como "TICE" o "Thais": es TAIS, también la cohorte de Córdoba.
- Fuera del informe: plata y salario (también montos de grants), el monotributo, la carrera personal, lo que se habló en privado en el 1:1, las retros (privadas por convención del repo) y el trabajo en herramientas personales que no sirven a BAISH.
- Sin emojis en el texto: el PDF no los renderiza bien (nombres de bases de Notion como «Projects y Tasks de Notion»).
- Lo que no se puede confirmar no entra.

## 2. Redactar

Primera persona del coordinador con las reglas G3, G10 y G13 de `docs/rapid-grant-style-spec.md`. **El texto pasa por la skill `humanizer`**: se invoca con la herramienta Skill antes de armar el HTML, no alcanza con citarla. Se le da el borrador completo, devuelve el texto reescrito en su voz y una línea por cada cambio de sentido (tiene que haber ninguno), y se corre su scan sobre el resultado. El HTML, el PDF, la entrada de Anytype y la revisión se arman con el texto que salió de ahí:

- Secciones fijas, en este orden, y la que quede vacía se saca: **Cursos**, **Operación del equipo**, **Plataforma (ASTN)**, **Gobernanza**.
- Cada viñeta abre con una oración corta que dice la idea ("Córdoba ya tiene su primera cohorte de TAIS.") y sigue con una o dos oraciones cortas con los hechos: números, fechas, nombres.
- Solo lo que se hizo. Nada de próximos pasos ni planes.
- Sin descripciones de proceso, sin adjetivos de venta, sin em-dashes.
- **Alto nivel, poco detalle.** Cada viñeta dice qué se hizo y su resultado, en una idea y a lo sumo una oración de apoyo. Sin detalles de cómo está armado (cantidad de filas, orden de los pasos, listas de funciones, qué va antes de qué), sin fechas internas ni nombres de herramientas, y sin repetir lo que ya dice el título de la viñeta. Origen: 2026-12-01, el informe de noviembre salió con 345 palabras y el coordinador pidió bajar el nivel de detalle; la versión de unas 200 palabras fue la que aprobó.
- Unas 200 a 250 palabras, que entren en una página. Contar con `wc -w` sobre el texto ya humanizado y volver a correr el scan.

## 3. PDF

1. Copiar el HTML del último mes a `AAAA-MM-informe-actividades.html` y cambiar el título, el `<h1>` (mes y año), el período del pie y las secciones. Las oraciones de apertura van en `<b>`. Diseño, colores y tipografía no se tocan: son los de baish.com.ar (Source Serif 4 para títulos, Geist Mono para las etiquetas violetas, TT Hoves para el cuerpo, fondo lavanda con grilla de puntos).
2. Renderizar desde esa carpeta:
   ```bash
   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --no-pdf-header-footer --virtual-time-budget=10000 --print-to-pdf=AAAA-MM-informe-actividades.pdf "file://$PWD/AAAA-MM-informe-actividades.html"
   ```
3. Verificar: `pdfinfo` dice `Pages: 1` y `pdftotext` muestra el texto con acentos.
4. Abrir el PDF para que el coordinador lo lea, en una pestaña de Orca y no en Roughdraft: `~/.claude/bin/orca-tab-open --key informe-mensual-AAAA-MM --url "file://$PWD/AAAA-MM-informe-actividades.pdf"` (fuera de Orca, `open <ruta>`). Si el PDF cambia después, se abre con la misma clave y reemplaza la pestaña (`~/.claude/rules/one-live-version.md`).

## 4. Anytype: entrada en la base

Espacio **<ANYTYPE_SPACE>** (buscar su id con `API-list-spaces`). Tipo `informe_mensual`, que se ve en la base «Informes mensuales».

1. Subir **solo el PDF** con `API-upload-file`. Nada de imágenes de vista previa ni otros archivos.
2. `API-create-object` con `type: informe_mensual`, `name: "Informe <mes> <año>"` y propiedades `per_odo` (primer día del mes), `estado_del_informe: "En revisión"` y `pdf_del_informe: [<id del PDF>]`.
3. El cuerpo de la entrada muestra el informe: arriba un bloque `pdf` con el PDF subido y abajo el mismo texto (un `heading_3` por sección y una viñeta por ítem), y al final el período. Es lo que el coordinador ve en el celular; la propiedad sola no alcanza.
4. Si después cambia el PDF: reemplazar también el bloque `pdf` y el texto del cuerpo (`API-patch-object`, op `replace_subtree`), además de la propiedad; subir el nuevo, reemplazarlo en la entrada (`API-patch-object`, op `set_properties` con `set`) y borrar el viejo con `permanent: true`.

Estados: Borrador, En revisión, Enviado al director, Conformidad, Facturado.

## 5. Revisión con el coordinador

Por Anytype en <ANYTYPE_SPACE> (skill `revisar`, § Anytype, con `ANYTYPE_REVIEW_SPACE="<ANYTYPE_SPACE>"`). El documento lleva:

- Una línea que dice que el PDF está en la entrada de la base.
- `## El informe` con el mismo texto del PDF, editable.
- `## Decisiones` con una sola: mandarle el mail al director con el PDF adjunto, con Para, Asunto y Texto a la vista y la casilla **sin marcar**.

Los cambios que haga se aplican al `.md` y al HTML, se vuelve a renderizar y se reemplaza el PDF en la entrada (paso 4.4). Republicar la página crea un objeto nuevo y manda el anterior al Bin: evitarlo mientras se pueda, y si hace falta, avisarle que cierre la página abierta (en el celular queda la vieja) y la busque de nuevo por nombre.

## 6. Mail al director

Solo con la casilla marcada. `send_message` de Gmail con el PDF adjunto como referencia de archivo (`sha256:<hash>:<ruta absoluta>`):

- Para: <EMAIL>
- Asunto: `Informe de actividades <mes> <año>`
- Texto: `el director, te paso el informe de <mes>. Me das la conformidad así emito la factura?`

Después, estado `Enviado al director`. Cuando el director responde que está bien (buscar el hilo en Gmail), estado `Conformidad`.

## 7. Factura

Solo después de la conformidad. La emite el coordinador en ARCA (Comprobantes en línea): ninguna herramienta llega ahí, así que va como pendiente suyo. Claude le muestra los datos listos para cargar:

| Campo | Valor |
|---|---|
| Tipo | Factura C (monotributo) |
| Concepto | Servicios |
| Período | 01/MM/AAAA al <último día>/MM/AAAA |
| Fecha de vto. del pago | preguntarle |
| Receptor | <ENTIDAD_RECEPTORA> |
| CUIT | <CUIT> |
| Condición frente al IVA | IVA Sujeto Exento |
| Domicilio | <DOMICILIO> |
| Condición de venta | Transferencia bancaria |
| Moneda | USD; cancela en misma moneda extranjera: Sí |
| Tipo de cambio | lo pone ARCA (BNA vendedor del día hábil anterior) |
| Ítem | Servicios profesionales <mes> <año>, 1 unidad |
| Importe | <IMPORTE> (confirmar que no cambió) |

Con el PDF de la factura que pase el coordinador:
1. Mail a <EMAIL> con la factura adjunta, mostrado antes y con su OK. Asunto `Factura <mes> <año> - el coordinador de cursos`.
2. Subir la factura a la propiedad `factura` de la entrada y pasar el estado a `Facturado`.

## Cierre

Pendientes, como checklist: solo los de Claude y lo que únicamente puede hacer el coordinador (emitir en ARCA).
