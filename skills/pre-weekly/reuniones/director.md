> **Archivo de reunión de `pre-weekly`:** 1:1 con el director (viernes 14:30, 30 min). El flujo común y la
> tabla: `../SKILL.md` y `docs/reuniones-recurrentes.md`.

# Pre del 1:1 con el director: tus temas, privados

Una lista corta, solo para vos, con lo que querés plantearle al director. La escribe directo en tu
página privada de Meeting Notes. No escribe nada compartido ni manda nada.

## Step 1. Leer

- **El DM con el director** en Slack (`<SLACK_DM_ID>`) desde el último 1:1: tus preguntas o pedidos
  sin respuesta, y lo que él te pidió.
- **El último 1:1** en Granola (carpeta en la tabla): los próximos pasos de cada uno.
- **Tu página privada del 1:1 anterior** en Meeting Notes (la página con `Name` que empieza con
  `1on1 el director`, o tu página de nota a mano de esa fecha, § Dónde queda, la que tiene los bloques
  que escribió este pre): lo que sigue abierto se arrastra. Lo que borraste de esa página es un
  no y no vuelve (salvo una tarea abierta de SP, que vuelve igual). **La del 1:1 previo solo se
  lee si la anterior no tiene los bloques del pre** (no corrió): así se lee a lo sumo 2.
- **Tu página de la última leadership:** los `Esperando:` que dependen del director y su toggle
  `Para el 1:1 con el director`. Cada línea que todavía no tiene respuesta entra a `Para plantear` (o a
  `Lo que te pidió` si es un pedido del director), con `desde D/M` = la fecha de esa leadership, salvo
  que ya esté en la lista. Lo que borraste de ese toggle es un no y no entra.
- **SP:** tus tareas abiertas que nombran al director o el director, de cualquier antigüedad, en todos
  tus proyectos de BAISH (ids en `docs/cursos-ops-privado.md` § Super Productivity).

## Step 2. Armar la lista

Tres bloques, cada ítem en una línea y con su fuente al final:

- **Para plantear:** decisiones o pedidos que necesitan su respuesta (ej "¿seguimos con Notion
  Business o Plus?", sin respuesta en el DM).
- **Lo que esperás de él:** compromisos suyos de 1:1 o leadership anteriores que siguen abiertos.
- **Lo que te pidió:** pedidos suyos y en qué estado están.

Sin relleno: un bloque vacío no se muestra.

Cada ítem lleva `desde D/M`, la fecha del 1:1 donde surgió por primera vez, que se conserva al
arrastrarlo de una página a la siguiente. Un ítem sale de la lista con evidencia de que se cerró
(tarea de SP hecha, lo dice un acta, o la respuesta en el DM), o si borraste su línea de tu página
(Step 1); si no, se arrastra.

**Dónde queda:** en una página tuya de 📝 Meeting Notes (data source
`collection://<ID>`, tu sección privada), directo, sin revisión
previa: la editás ahí. No hay documento de Roughdraft ni tarea de SP, porque no hay nada que
revisar.

- **Dejaste una nota tuya para este 1:1** (tabla § Tus notas a mano: una página con
  `Type = 1:1` y el director o el director en el nombre, de esa fecha o la más reciente sin procesar): la
  lista se suma ahí, debajo de lo tuyo, sin tocar nada de lo que escribiste.
- **Sin nota tuya:** crear la página en Meeting Notes con `Name` = `1on1 el director D/M/YY`,
  `Type` = `1:1`, `Contraparte` = `Equipo`, `date:Date:start` = la fecha de la reunión y
  `date:Date:is_datetime` = 0. El cuerpo con `replace_content`: los tres bloques como toggles
  (`<toggle>`, con el título en la primera línea, una línea en blanco y el contenido sin tab) y
  una sección `## Notas` vacía para vos. Un bloque vacío no se escribe.
- ⚠️ **No usar `template_id` ni `apply_template`:** fallan en silencio
  (`docs/cursos-ops-reference.md` § Notion: trampas de la API con templates).
- **Idempotente:** si esa página ya tiene los bloques (una corrida anterior), no se duplica ni se
  pisa nada: se deja como está y se dice en la línea de la terminal.

Forma de cada bloque:

```
<toggle>
Para plantear

- <ítem> (desde D/M) [<fuente>]
</toggle>
```

**Verificar (#22).** Releer la página con `notion-fetch` y confirmar que los bloques quedaron
escritos y que lo tuyo (y `## Notas`) sigue idéntico.

**Cerrar.** Una línea en la terminal con la URL de la página y lo que quedó abierto (fuentes que
no se pudieron leer). La página queda abierta en la app de
Notion (`../SKILL.md` § Reglas comunes, «Abrir la página al terminar»), también si ya estaba escrita.

## No hace

- No escribe en Slack, no crea tareas de SP y no manda nada. En Notion solo escribe en tu página
  privada de ese 1:1: la que dejaste vos o la que crea.
- 🔒 Lo de leadership que entre a la lista va solo en tu página privada, nunca en una que vea
  otra persona.
