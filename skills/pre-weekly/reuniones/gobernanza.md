> **Archivo de reunión de `pre-weekly`:** Governance Squad weekly (viernes 16:00). El flujo común y
> la tabla: `../SKILL.md` y `docs/reuniones-recurrentes.md`.

# Pre del Governance Squad: tus temas, en tu página privada

La agenda de la weekly es del líder de Gobernanza, que lidera la task force. Este pre no escribe nada que vean
El líder de Gobernanza o la coordinadora de Gobernanza: arma una lista corta con lo que querés plantear y la escribe en tu página
privada de Meeting Notes. Compartirla con el líder de Gobernanza es decisión tuya, después. Ids y canal
en `docs/cursos-ops-privado.md` § Task force de Gobernanza.

**Se escribe para que la lea el líder de Gobernanza.** el coordinador le pasa la página después, así que cada ítem se
entiende sin él: en tercera persona, con nombres (el coordinador, el líder de Gobernanza, la coordinadora de Gobernanza), nunca "vos", "tu",
"lo tuyo" ni "dijiste". Decisión del 2026-12-03: "Habría que leerlo como si fuera el líder de Gobernanza [...] esto se lo voy
a pasar a él también después".

## Step 1. Leer

- **Tareas de Gobernanza**, con `Estado` distinto de `Hecha`, **de cualquier antigüedad**: las
  tuyas, y las de el líder de Gobernanza o la coordinadora de Gobernanza de las que dependés (una tarea tuya que las nombra, o una
  que en alguna de las últimas 2 minutas quedó como condición de otra).
- **Las últimas 2 minutas** de Minutas de Gobernanza: los checkboxes de `Acuerdos` sin tildar.
- **Tu página privada de la weekly anterior** del Governance Squad en Meeting Notes (la página
  con `Name` que empieza con `Governance Squad`, o tu página de nota a mano de esa fecha, § Dónde
  queda, la que tiene los bloques que escribió este pre): lo que sigue abierto se arrastra. Lo
  que borraste de esa página es un no y no vuelve, aunque siga como `Acuerdo` sin tildar en una
  minuta (salvo una tarea abierta, que vuelve igual).
  **La de la weekly previa solo se lee si la anterior no tiene los bloques del pre** (no corrió):
  así se lee a lo sumo 2. Las páginas anteriores al 3/12/26 tienen los bloques con sus nombres
  viejos (`Lo que esperás de otros`, `Lo tuyo abierto`): son los mismos bloques.
- **#gobernanza-equipo** desde la última weekly (`slack_read_channel`): preguntas tuyas sin
  respuesta y pedidos que te hicieron.
- **SP · Gobernanza** (pre-flight `sp-preflight`): tus tareas abiertas del área, de cualquier
  antigüedad.

## Step 2. Armar la lista

Tres bloques, cada ítem en una línea. Solo accionables: cada ítem empieza con un verbo (o con
la persona y dos puntos, en el bloque de lo que se espera de otros) y dice qué hay que hacer. Sin
fuentes, sin de dónde sale y sin estado (`Por hacer`, "acuerdo sin tildar", "no hay registro"):
las fuentes se usan para decidir qué entra, no se escriben. Decisión del 2026-12-03: "no quiero
que pongas las fuentes ni de donde sale, solo los accionables".

- **Para plantear:** lo que necesita una decisión o una respuesta en la reunión (una pregunta
  del coordinador sin respuesta en el canal, una tarea bloqueada).
- **Lo que el coordinador espera de otros:** acuerdos y tareas de el líder de Gobernanza o la coordinadora de Gobernanza de las que depende
  algo del coordinador.
- **Lo abierto del coordinador:** sus tareas, con su estado, para contar avances si le preguntan.

Sin relleno: un bloque vacío no se muestra.

Cada ítem lleva `desde D/M`, la fecha de la weekly donde surgió por primera vez, que se conserva
al arrastrarlo de una página a la siguiente. Un ítem sale de la lista solo con evidencia de que se
cerró (tarea `Hecha`, checkbox tildado, lo dice una minuta, o la pregunta o el pedido del canal
ya tiene respuesta), o si borraste su línea de tu página (Step 1); si no, se arrastra.

**Dónde queda:** en una página tuya de 📝 Meeting Notes (data source
`collection://<ID>`, tu sección privada), directo, sin revisión
previa: la editás ahí. No hay documento de Roughdraft ni tarea de SP, porque no hay nada que
revisar.

- **Dejaste una nota tuya para esta weekly en Meeting Notes** (tabla § Tus notas a mano: una
  página con `Área = Gobernanza` o `GA`, de esa fecha o la más reciente sin procesar): la lista
  se suma ahí, debajo de lo tuyo, sin tocar nada de lo que escribiste.
- **Tu nota está solo en la minuta compartida** de Minutas de Gobernanza: tus temas se leen y
  cuentan como parte de la lista, pero ahí no se escribe nada (la ven el líder de Gobernanza y la coordinadora de Gobernanza). La
  lista va a una página tuya de Meeting Notes, como en el caso siguiente.
- **Sin nota tuya:** crear la página en Meeting Notes con `Name` = `Governance Squad D/M/YY`,
  `Type` = `Weekly`, `Área` = `Gobernanza`, `date:Date:start` = la fecha de la reunión y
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

- <verbo y qué hacer> (desde D/M)
</toggle>
```

**Verificar (#22).** Releer la página con `notion-fetch` y confirmar que los bloques quedaron
escritos y que lo tuyo (y `## Notas`) sigue idéntico.

**Cerrar.** Una línea en la terminal con la URL de la página y lo que quedó abierto (fuentes que
no se pudieron leer). La página queda abierta en la app de
Notion (`../SKILL.md` § Reglas comunes, «Abrir la página al terminar»), también si ya estaba escrita.

## No hace

- No toca la minuta compartida ni las bases de la task force, no escribe en Slack, no crea tareas
  de SP y no manda nada. Nada se escribe donde lo vean el líder de Gobernanza o la coordinadora de Gobernanza: solo va a tu página
  privada de Meeting Notes, la que dejaste vos o la que crea.
