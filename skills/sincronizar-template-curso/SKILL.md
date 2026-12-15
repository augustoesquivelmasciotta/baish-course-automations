---
name: sincronizar-template-curso
description: Sincroniza en las dos direcciones el template de tareas de curso ("Template Curso Tasks V1") y las ediciones vivas en 🪵 Projects + 📑 Tasks: lleva al template las mejoras que se hicieron a mano en las ediciones, lleva a las ediciones lo que cambió en el template, y detecta tareas redundantes, numeración duplicada y cuerpos vacíos en el template. Compara títulos, propiedades y cuerpos, usa el historial de versiones de Notion para saber qué lado cambió, arma un documento de revisión y no escribe nada sin OK. Usar cuando el usuario quiera sincronizar el template con los cursos que están corriendo, pasar al template cambios hechos en una edición, actualizar las ediciones con el template, comparar una edición con el template, o buscar tareas redundantes en el template.
---

# Sincronizar el template de curso con las ediciones vivas

El template (`Template Curso Tasks V1`) y las ediciones (filas de 🪵 Projects con sus tareas en
📑 Tasks) nacen iguales y se separan: alguien mejora una tarea a mano en una edición, o el director
cambia el template, y nadie lo lleva al otro lado. Esta skill lo detecta, decide la dirección de
cada diferencia con el historial de versiones, y aplica lo aprobado.

**Pre-flight:** `docs/cursos-ops-reference.md`, secciones "Notion: tareas de cursos" y
"Template de edición de curso" (IDs, propiedades, vista `Estado de cursos`, regla
`Parent task` + `Parent item`), y `references/reglas-de-copia.md` de esta skill.

## Qué hace y qué no

- Hace tres cosas: lleva mejoras de las ediciones al template, lleva cambios del template a las
  ediciones, y marca redundancias dentro del template.
- No crea ediciones (eso es `nueva-edicion-curso`), no toca tareas de otras áreas, no borra
  tareas de una edición (las archiva) y no escribe nada antes de un OK inequívoco.
- Hacia una edición solo se actualizan las tareas que todavía no pasaron: las que están `Done`
  (o `Archived`) quedan como están, aunque difieran del template, y una tarea nueva del template
  no se crea si su fase ya terminó. Sí pueden aportar mejoras hacia el template (el coordinador,
  2026-11-15).
- Las escrituras a la base compartida del equipo pasan por el gate del Step 5. Mostrar la
  propuesta no es aprobarla.

## Step 0 — Alcance

Las ediciones vivas son las filas de 🪵 Projects (`collection://<ID>`)
con `Team/Area = Cursos`, `Course` cargado y `Status` distinto de `Done` y `Canceled`. Listarlas
con la vista `Estado de cursos` en modo `view`, porque el SQL comparte un cupo con todo el
workspace:

```
mcp__notion__notion-query-data-sources(data={
  "mode": "view",
  "view_url": "view://<ID>"
})
```

Confirmar con el usuario qué ediciones entran (por defecto, todas las vivas). Los proyectos
permanentes (`Cursos | General`, `Cursos | ASTN`) nunca entran.

Por edición, saber si el coordinador gestiona a su responsable. Las ediciones de CABA con responsables
del equipo de cursos: sí. Las de un nodo con coordinadora o coordinador externo (Córdoba, que
coordina la coordinadora de Córdoba, par del coordinador): preguntar si no es obvio. Esto decide el trato de las
tareas extra en el Step 3.

## Step 1 — Leer todo a archivos

Delegar la lectura a un subagente Sonnet, así los cuerpos no pasan por el contexto de la sesión.
Carpeta de trabajo: el scratchpad de la sesión, `sync-<YYYY-MM-DD>/`, con una subcarpeta por
fuente: `template/` y `<slug-de-edición>/` (por ejemplo `tais-4ta`).

Cada subcarpeta lleva:

- `index.json`: lista de objetos con `id` (page id de 32 hex), `title`, `url`, `last_edited`
  (el `page_last_edited_at` del fetch), `status`, `priority`, `description`, `dod`, `parent_id`,
  y `loose: true` cuando corresponda.
- Un `<id>.md` por página, con el texto literal entre `<content>` y `</content>` del
  `notion-fetch`. Vacío si no hay contenido. Última línea `!!TRUNCATED` si el fetch avisa
  truncado, y `!!FETCH_FAILED <error>` si falla dos veces (un reintento).

De dónde sale cada lista:

```
# template
mcp__notion__notion-query-data-sources(data={
  "mode": "rows",
  "data_source_url": "collection://<ID>",
  "limit": 100
})

# tareas de una edición: 📑 Tasks filtrado por Project = URL de la edición
mcp__notion__notion-query-data-sources(data={
  "mode": "rows",
  "data_source_url": "collection://<ID>",
  "limit": 100,
  "filter": {"type": "group", "operator": "and", "filters": [
    {"type": "property", "property": "Project", "propertyType": "relation",
     "operator": "relation_contains", "value": {"type": "exact", "value": "<URL del proyecto>"}}]}
})
```

Solo las tareas cuyo título empieza con un número (`N.`, `N.M`, `N.M.K`) vienen del template.
Las sueltas y las `Sesión N` van al `index.json` con `loose: true` y sin fetch de cuerpo.

**El orquestador verifica al volver el subagente** (que diga "listo" no es la señal): cada
entrada del índice tiene su archivo, los `index.json` no están vacíos y ningún archivo trae
`!!FETCH_FAILED`. Lo que falle se relee antes de seguir.

## Step 2 — Comparar

```
python3 -I .claude/skills/sincronizar-template-curso/scripts/compare_bodies.py <workdir>
```

Escribe `report.json` y `report.md` en la carpeta de trabajo. Leer `report.md`, no los cuerpos.
Sale con código 2 si a alguna subcarpeta le falta `index.json`.

## Step 3 — Decidir la dirección de cada diferencia

Para cada fila que el script marca como distinta, llamar a `notion-get-version-changes` sobre la
página de la edición y sobre la del template (`start_time` = la creación del proyecto de la
edición, o 60 días atrás):

```
mcp__notion__notion-get-version-changes(page_id="<id>", start_time="<ISO>")
```

Cada cambio lista contribuyentes con `source`: `mcp` es una escritura de Claude o de un MCP, y
sin `source` es una persona desde la interfaz. Reglas:

- Una persona editó la edición después de su copia y el template no cambió desde entonces:
  candidato **hacia el template**, salvo que el cambio sea propio de la edición
  (`references/reglas-de-copia.md`), en cuyo caso se ignora.
- El template cambió después de la copia y ninguna persona editó la edición: **hacia la edición**.
- Cambiaron los dos lados: **merge**. Se propone el texto combinado (ejemplo del 2026-11-15, el
  mensaje de bienvenida, en las references).
- La misma mejora en varias ediciones: una sola propuesta al template que las junta, y de ahí
  baja a cada edición.
- Estructura: filas del template que faltan en una edición, se crean; filas de la edición que el
  template ya no tiene, se archivan (si tienen tareas sueltas hijas abiertas, se conservan y se
  les saca el número del título); renombres y renumeraciones; diferencias de `Priority`,
  `Description` y `DoD`.
- **Excepción, edición de alguien a quien el coordinador no gestiona:** las tareas extra que el
  template ya no tiene (en Córdoba, `4.2` a `4.4` y la fase `6` con `6.1` a `6.3`, Rolling) se
  dejan como están, con su número: no se archivan ni se renumeran ("keep as is for this edition
  since I don't manage her", 2026-11-15). Siguen apareciendo como "Solo en la edición" en el
  reporte, y se anotan en el documento de revisión sin proponer nada.
- Una `Description` con texto propio de la edición no se reemplaza por la del template
  (`references/reglas-de-copia.md`): solo se propone la diferencia de lo que viene del template.
- Una tarea con todos los ítems tildados y todavía `Not Started` se propone como `Done`; una vez
  `Done` no se actualiza.
- El emparejamiento del script es por título exacto, después por título parecido y al final por
  número (`method` en `report.json`: `title`, `similar`, `number`). Revisar los `number` y los
  `similar` antes de dar el par por bueno, y las "Solo en la edición" contra las "Solo en el
  template" por si son la misma tarea renombrada.

## Step 4 — Redundancias en el template

Tomar la sección de redundancias de `report.md`: tareas que se pisan (títulos o cuerpos
parecidos), números duplicados, errores de numeración como `1.2.` o `5.5.`, cuerpos vacíos y
notas `[pendiente: ...]`. Por cada solapamiento, proponer cuál tarea sobrevive y qué líneas de la
otra vale la pena pasarle. Ejemplo del 2026-11-15: `4.2 Coordinar reuniones semanales` se pisaba
con `1.0.3 Establecer un día y horario para la weekly...`; sobrevivió `1.0.3`, que tomó "de 1
hora" de `4.2`, y `4.2` fue a la papelera.

La detección de solapamientos es una pista. La sesión lee los dos cuerpos antes de proponer.

## Step 5 — Revisión (gate único)

Un solo documento de revisión con todas las decisiones, agrupadas en (a) el template: merges
desde las ediciones, redundancias y estructura, y (b) cada edición: qué cambia. Cada decisión
dice qué cambia y por qué, con el texto antes y después cuando es un cuerpo. Las ambigüedades van
primero. Presentarlo como documento de revisión según la convención de la sesión para más de 3
decisiones; un conjunto corto puede ir en la terminal.

Las decisiones de estructura (mover, renumerar, tareas nuevas o archivadas, cuerpos y propiedades)
se revisan en la página tipo Notion de `<PRIVATE_REPO_ROOT>/.claude/skills/sincronizar-template-curso/scripts/vista_template.py`
(`page <propuestas.json>` genera el `.html`, `serve <html> --detach` lo sirve; la misma página la usan las
skills post-weekly), abierta como pestaña de Orca: el usuario arrastra, acepta o
rechaza, edita propiedades y cuerpos y comenta en hilos con Claude, que responde escribiendo
`<stem>-respuestas.json`. «Listo» escribe `<stem>-resultado.json`. Después de aplicar, Claude escribe
`<stem>-aplicado.json` y la página lo muestra como ✓/✗ por tarea. Las decisiones de texto que no
necesitan la vista de estructura pueden seguir en el documento de Roughdraft.

No se escribe nada sin un OK inequívoco. Ante un OK parcial, se aplica solo esa parte.

## Step 6 — Aplicar

Primero el template, después cada edición. Antes de cada escritura, volver a traer la página
destino y comparar su `page_last_edited_at` con el de `index.json`: si cambió, se vuelve a
diferenciar esa fila y se pregunta de nuevo en vez de escribir (el template se edita en vivo).
Los cuerpos se escriben según `references/reglas-de-copia.md`.
Al terminar, escribir `<stem>-aplicado.json` (`{"at","items":[{"treeKey","nodeId","ok","why"?,"url"?}]}`).

Las tareas creadas en una edición llevan:

- `Project`, y `Parent task` y `Parent item` apuntando a la tarea madre de la edición.
- `Status` `Not Started`.
- `Priority`, `Description` y `DoD` del template.
- `Carril` de la tabla del Step 1b de `nueva-edicion-curso`. Si la tarea no está en la tabla, el
  carril de su madre.

Sacar una fila del template es `notion-delete-pages` (el template no tiene estado `Archived`: va
a la papelera de Notion, se puede restaurar) y necesita el OK explícito del usuario para esa
fila. Sacar una fila de una edición es `Status: Archived`.

Crear o asignar una tarea no avisa a nadie. Si una tarea queda con asignado, decírselo al usuario
para que avise.

## Step 7 — Verificar

Repetir el Step 1 solo para las páginas tocadas, en una subcarpeta `verify/`, y volver a correr
el script. Cada fila aplicada tiene que volver idéntica (salvo el contenido propio de la
edición). Los errores, en una línea.

Si cambió la estructura del template (filas agregadas, quitadas o renumeradas), actualizar
`.claude/skills/nueva-edicion-curso/SKILL.md` (cantidades, tabla de carriles, orden de creación,
validación del scan) y la cantidad de filas en `docs/cursos-ops-reference.md`, sección "Template
de edición de curso", y commitear siguiendo el flujo del repo.

## Step 8 — Cerrar

Reportar solo lo que sigue pendiente, como ítems `- [ ]`.

## Notes

- La skill es de la base compartida del equipo: solo toca tareas del área Cursos y respeta lo
  que otra persona creó en una base compartida.
- Sin números ni montos en nada de lo que escribe. Texto sin em-dashes y sin masculino genérico
  en textos de difusión.
- Las tareas llevan solo lo que se ejecuta: títulos que empiezan con verbo, ítems como
  checkboxes de Notion, sin notas meta adentro.
