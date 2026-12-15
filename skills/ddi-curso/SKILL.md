---
name: ddi-curso
description: Chequea la Declaración de Interés (DDI) de un curso de BAISH en ASTN contra el protocolo "DDI: formato único y ciclo de vida" de Notion, o arma desde cero la DDI de un curso nuevo (descripción, formulario, isEOI, ciclo de vida) a partir del curso de BlueDot. Incluye un gate obligatorio de calidad de traducción inglés → español. Use when the user wants to auditar o chequear una DDI, ver si el formulario de un curso cumple el protocolo, comparar Notion contra ASTN, armar la declaración de interés de un curso nuevo, or set up a course expression-of-interest form in ASTN.
---

# DDI de un curso: chequeo y alta

Dos modos sobre el mismo material. **Modo A** compara la DDI de un curso que ya existe en
ASTN contra el protocolo y reporta lo que discrepa. **Modo B** arma la DDI de un curso que
arranca de cero. Los dos pasan por el mismo gate de traducción y por el mismo gate de
escritura.

**La skill no copia el estándar.** El formato de la DDI vive en Notion y cambia; acá solo
está el procedimiento. Todo chequeo se hace contra lo que diga la página el día que corrés
la skill, no contra lo que esta skill recuerde.

## Step 0 — Cargar las fuentes de verdad

1. **Protocolo** (obligatorio, siempre, en las dos modalidades):
   `mcp__notion__notion-fetch` sobre `<ID>`
   ("📋 DDI: formato único y ciclo de vida"). De ahí salen: §1.1 nombres canónicos de los
   cursos, §3 formulario estándar, §4.1 los cinco bloques de la descripción, §5 ciclo de
   vida, §6 checklist, §10 el JSON de `formFields`.
2. **Protocolo general de cursos** (`<NOTION_ID>`) solo si el chequeo
   toca sede, aval o comunicación pública.
3. **ASTN**: org slug `baish`. Las DDI no están indexadas en `docs/cursos-ops-reference.md`
   todavía (es la propuesta §7.4 del protocolo, sin OK). Descubrilas en vivo, Step A1.

Si la página trae secciones huérfanas o referencias a secciones que no existen (pasó con
§9), reportalo al final en vez de inventar el criterio faltante.

## Regla de escritura (vale para los dos modos)

ASTN es un recurso compartido del equipo. **Nada se crea, publica, renombra ni borra sin
OK explícito.** Proponer siempre primero, mostrando el diff campo por campo. Y, en
particular:

- **Publicar (`status: active`) es una acción hacia afuera.** Aunque el protocolo pida que
  la DDI esté siempre activa, la skill crea en `draft` y pide el OK para publicar.
- **Después de cada escritura, verificar con `astn_get`** y comparar contra lo que
  mandaste. Un `updated: [...]` no alcanza como prueba.

## Modo A — Chequear una DDI existente

### A1. Localizar la DDI

`mcp__astn__astn_list` con `resource: "opportunities"` devuelve **todo el org** y desborda
el límite de tokens. El resultado queda guardado en un archivo: filtralo desde ahí
(`python3` o `grep`), no lo leas entero. Para identificar DDI: `isEOI: true`, tag `EOI`,
sin `deadline`, título con "Declaración de interés".

Ojo con el homónimo: puede haber una DDI y además la oportunidad de **inscripción** del
mismo curso. La que se chequea acá es la DDI.

### A2. Comparar contra el protocolo

Cuatro planos, en este orden:

1. **Formulario**, campo a campo contra §3 y §10: key exacta, `kind`, `required`, opciones,
   orden, placeholders, y el `description` de los encabezados de sección (el aviso de
   privacidad vive ahí). Una key que difiere rompe el cruce DDI contra inscripción, así que
   cuenta como discrepancia aunque la etiqueta se vea igual.
2. **Textos**: los cinco bloques de §4.1. El bloque 1 necesita las dos mitades, el contenido
   del curso en breve y qué va a poder hacer quien participa al terminar. Una descripción
   que solo enumera contenido está incompleta.
3. **Metadatos**: `status`, `isEOI`, `tags`, `deadline`, `externalUrl`, título con el
   formato de §6 y el nombre canónico de §1.1.
4. **Ciclo de vida** (§5): una sola DDI por curso, activa, sin deadline, no archivada, y la
   card de la web apuntando al slug correcto.

Antes de extrapolar cualquier conteo ("falta en todas", "ninguna tiene X"), contrastalo con
una segunda consulta de otro alcance. Un grep sobre el dump y un conteo por registro tienen
que dar lo mismo.

### A3. Reportar

**Solo lo que falta o discrepa.** No enumerar lo que está bien, no agregar diagnóstico de
fondo ni recomendaciones de arquitectura salvo que la persona las pida. Si algo es una falla
real (un campo roto, un link muerto, una DDI borrada), eso sí se dice sin que lo pidan.

Separar en dos bloques: lo que está adentro del formulario y lo que está afuera (estado,
descripción, título, web). Cerrar con lo que **no se pudo verificar** desde la sesión y por
qué.

## Modo B — Crear la DDI de un curso nuevo

### B1. Traer el curso real de BlueDot

No redactes de memoria. `WebFetch` sobre `https://bluedot.org/courses/<slug>` para la
portada y sobre `https://bluedot.org/courses/<slug>/1/1` para el índice de unidades.

**Verificá las frases que vas a traducir contra el HTML crudo** (`curl -sL <url>` y grep del
fragmento) antes de usarlas. WebFetch resume con un modelo intermedio y una cita "textual"
puede ser una paráfrasis. Lo que termina en la descripción es texto público sobre un curso
real, así que la fuente tiene que ser el HTML, no el resumen.

### B2. Redactar la descripción

Los cinco bloques de §4.1, en orden. El bloque 1 lleva el contenido del curso muy breve (los
ejes que recorre, no la lista de unidades) y el llamado a contribuir que el curso de BlueDot
trae en su último tramo. No afirmes duración, sede, aval ni fechas si no están confirmadas
del lado de BAISH, aunque BlueDot las publique: el formato de la cohorte lo define BAISH.

### B3. Armar el formulario

Partí del JSON de §10 tal como esté ese día. Reemplazá el tema en `whyInterested` y agregá
hasta dos preguntas propias del curso al final de "Sobre vos", con keys que sean
identificadores simples. No dupliques la DDI de otro curso sin diffearla contra §10: las DDI
viejas arrastran keys que el estándar ya cambió.

### B4. Crear

`mcp__astn__astn_create` con `resource: "opportunities"`, pasando `isEOI: true`,
`status: "draft"`, `type: "course"`, tags `EOI` + curso, `externalUrl` al curso de BlueDot,
la descripción de B2 y el `formFields` de B3. Verificar con `astn_get` que `isEOI` quedó en
`true`, que es lo único que no se puede arreglar después.

### B5. Lo que queda afuera de ASTN

Decirlo explícitamente al cerrar, porque sin esto la DDI existe y nadie llega:

- Envío de prueba al formulario y borrado del envío.
- Card en la web (`app/data/course-opportunities.ts` del repo `nextbaish`) con el slug
  nuevo. **Ese repo no está en esta máquina**: se reporta como pendiente, no se verifica.
- ID de la DDI anotado en la página del curso en Notion.
- Publicar en `active` (pide OK).

## Gate de traducción (obligatorio, los dos modos)

Todo texto público de una DDI es una traducción del inglés de BlueDot, y la traducción es
donde se cuelan los errores que nadie revisa después. Antes de escribir nada, **mostrale a
la persona una tabla con la fuente en inglés al lado de la propuesta en español**, una fila
por cadena traducida: nombre del curso, cada bloque de la descripción, cada etiqueta del
formulario que hayas tocado, el tema de `whyInterested`.

Marcar en la tabla, en una columna aparte, las decisiones que tomaste y que la persona
podría querer distinto:

- **Términos que se angostan o se ensanchan.** Caso real: "policy" traducido como "políticas
  públicas" deja afuera la policy corporativa e institucional que el original incluye.
- **Calcos.** La traducción tiene que sonar natural en español rioplatense, no calcada
  (§1.1 del protocolo lo pide para el nombre del curso y vale para todo el texto).
- **Siglas en inglés coladas** en un texto en español (AGI donde el curso se llama IAG).
- **Masculino genérico** para grupos de personas: "las personas que participan", "quienes
  contribuyen", nunca "los participantes".
- **Voseo** consistente con el resto de los textos de BAISH.
- **Nombre del curso** contra la lista canónica de §1.1. Si ASTN y el protocolo no coinciden,
  preguntá cuál manda antes de tocar ninguno de los dos.

La persona confirma o corrige la tabla, y recién ahí se escribe. Este gate no se saltea
aunque el cambio parezca mecánico.

## Gotchas de la API de ASTN

- **`isEOI` solo se puede setear al crear.** No está entre los `updatableFields`, así que
  sobre una oportunidad ya creada no hay update que lo arregle. El camino es duplicarla con
  `isEOI: true`, verificar la copia, y recién con OK borrar o archivar la vieja. Importa
  porque el único efecto del flag es apagar el mail automático de "aplicación recibida", que
  es justo lo que una DDI no tiene que mandar.
- **`formFields` se reemplaza entero.** Traé el array actual con `astn_get`, modificá lo que
  cambia y mandá el array completo.
- **Sacar o renombrar un campo con respuestas se rechaza** la primera vez, con el conteo de
  respuestas que dejaría huérfanas, y pasa con `confirmDiscardsAnswers: true`. Chequeá
  `astn_list` de `applications` con `opportunityId` antes de tocar keys: con cero
  aplicaciones el cambio es gratis, con respuestas cargadas es una decisión de la persona.
- **`astn_delete` solo funciona si no hay nada colgado** (aplicaciones, encuestas, polls
  extra, mails enviados). Es permanente. Para todo lo demás, `archived: true`.
- **`astn_list` de opportunities desborda**: filtrá sobre el archivo que deja el tool.

## Qué no hace esta skill

- No toca la web (otro repo), no manda mails, no publica sin OK.
- No cambia el protocolo de Notion. Si el chequeo encuentra que el protocolo es el que está
  mal (una nota vieja, una sección que no existe, una regla que se contradice), eso va al
  reporte como propuesta y lo decide la persona en otra sesión, no se aplica en la corrida.
