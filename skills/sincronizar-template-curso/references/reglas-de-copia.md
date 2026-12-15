> **Alcance:** cómo se copia el contenido entre el template de tareas de curso y las ediciones
> sin pisar lo propio de cada edición. **Usado por:** `.claude/skills/sincronizar-template-curso/SKILL.md`
> (Steps 3 y 6). **No va acá:** los pasos del flujo (→ SKILL.md), los IDs de las bases (→
> `docs/cursos-ops-reference.md`), el carril de cada tarea (→ `nueva-edicion-curso`, Step 1b).

# Reglas de copia

## Lo propio de la edición

Nunca se empuja al template ni se pisa en la edición:

- Checkboxes tildados (`- [x]`, `<todo checked="true">`).
- Texto completado después de un `:` en una lista de roles.
- Nombres reales de personas.
- Fechas.
- Links a documentos de la edición.
- Tareas sueltas hijas de la tarea.
- Una `Description` que agrega texto propio de la edición al del template (Córdoba: "Córdoba:
  planilla OPS, '...'. Responsable: la coordinadora de Córdoba."). Se conserva entera y no se reemplaza por la del
  template; si el template cambió su parte, se propone un merge que mantenga la nota propia.
- Estado: una tarea con todos los ítems tildados que sigue `Not Started` se puede proponer como
  `Done` (Córdoba, `4.1`, a pedido del coordinador, 2026-11-15). Una tarea `Done` ya no se actualiza.

Cuando una escritura del template hacia la edición pisaría algo de esto, se hace un merge línea
por línea en vez de reemplazar el cuerpo.

## Transformaciones al copiar (aprendidas el 2026-11-15)

- `<page url="X">Título</page>` es una subpágina hija de la tarea de origen. Copiar la etiqueta
  puede mover la subpágina, así que se escribe `<mention url="X">Título</mention>`.
- `<span discussion-urls="...">texto</span>` se reduce a `texto`: las anclas de comentarios no
  viajan.
- `<image source="notion-file-block://...">` se copia sin problema (Notion crea bloques nuevos).
- `replace_content` para cuerpos completos, `update_content` para agregados chicos.

## Vocabularios de estado

El template usa `Not started`, `In progress`, `Done`. 📑 Tasks usa `Not Started`, `Archived`,
etc. Al copiar un `Status` se traduce, no se pega el texto.

## Numeración de títulos

La numeración de la edición se mantiene alineada con la del template. Si el template tiene
números duplicados a mitad de una reestructura, se espeja el template y se marca en el reporte.

## Ejemplos del 2026-11-15

**Merge de la bienvenida (`4.1`).** TAIS cambió el saludo y la separación entre presencial y
virtual. Biocustodia agregó "¡Éxitos con el curso!". Cada cambio estaba en una edición distinta y
el template no tenía ninguno. El template recibió los dos juntos y de ahí bajó a todas las
ediciones.

**Redundancia `4.2` contra `1.0.3`.** `4.2 Coordinar reuniones semanales` se pisaba con `1.0.3
Establecer un día y horario para la weekly...`. Sobrevivió `1.0.3`, que tomó "de 1 hora" de
`4.2`, y `4.2` fue a la papelera de Notion.
