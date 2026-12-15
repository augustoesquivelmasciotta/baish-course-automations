---
name: asesoria-carrera
description: Prepara y cierra una sesión de asesoría de carrera (career coaching) con una persona de la comunidad BAISH que quiere contribuir a que la IA salga bien. Antes de la sesión arma, a partir de lo que la persona escribió (reflexión final de un curso, postulación en ASTN, CV, mensajes), un documento privado para quien asesora con su perfil, su teoría de cambio en sus propias palabras, tensiones a explorar, preguntas de coaching, 2 a 4 caminos con próximos pasos y oportunidades verificadas en la web. Después de la sesión arma el plan de acción de la persona y el mensaje de seguimiento. Usar cuando el usuario diga "asesoría de carrera", "coaching de carrera", "tengo una sesión con <persona>", "la voy a asesorar", "preparame la 1:1 de carrera" o pase el texto de alguien pidiendo ayuda con su carrera.
---

# Asesoría de carrera

Dos modos. **Pre** prepara la sesión. **Post** convierte lo que salió de la sesión en un
plan que la persona se lleva. La skill asiste a quien asesora (el coordinador u otra persona del
equipo): no le habla a la persona asesorada ni le manda nada.

## Invariantes

- **Privado.** Lo que la persona escribió y el documento de preparación son datos personales.
  Van a `revisiones/` del checkout principal (excluido de git), nunca al repo, a Notion
  compartido ni a Slack. El plan de la persona se comparte solo con el OK de quien asesora.
- **Nada inventado.** Toda oportunidad (programa, fellowship, diplomatura, convocatoria,
  organización) se verifica en la web el día que corre la skill: que existe, a quién
  apunta, fecha de cierre o próxima edición, si pide inglés, si es paga o arancelada. Lo que
  no se pudo verificar se marca como tal. Nunca se inventan contactos ni se afirma que
  alguien "seguro te recibe".
- **La persona decide.** El documento propone caminos y preguntas; no elige por la persona.
  Las recomendaciones parten de lo que ella dice querer, no de lo que BAISH necesita.
- **Situado.** Por defecto la persona vive en Argentina o la región: se priorizan
  oportunidades en español, remotas o locales, y se marca cuando algo exige inglés fluido,
  mudarse o un título que no tiene.
- **Estilo** de `CLAUDE.md` del repo: sin rayas largas, sin "No X. Y.", sin masculino genérico.

## Modo Pre

### 1. Juntar el material

Lo que haya: el texto pegado, su postulación en ASTN (si el MCP `astn` está autorizado),
su paso por cursos de BAISH (`docs/cursos-ops-reference.md`), notas previas. Si falta algo
que cambia la recomendación, preguntarlo en una sola tanda (AskUserQuestion), solo si quien
asesora lo sabe: tiempo disponible, si necesita ingreso, nivel de inglés, si puede mudarse,
qué espera de la sesión. Lo que nadie sabe se convierte en pregunta para la sesión.

### 2. Leer el marco

- Unidad de carrera del curso que hizo: `docs/bluedot-cursos-reference.md` (AGI Strategy U5
  "Start Contributing", Governance U6 "Finding Your Leverage Point", TAIS U6).
- `references/marco.md`: cómo pensar el perfil, los tipos de camino y el mapa de
  oportunidades por perfil.

### 3. Analizar

1. **Teoría de cambio en sus palabras.** Qué problema le importa más, citado de su texto,
   y qué cree que puede hacer al respecto.
2. **Capital de carrera.** Experiencia, redes, credenciales, idiomas, lugar donde tiene
   palanca (un Estado, un partido, una universidad, una comunidad). Qué la hace distinta
   del resto de la gente del campo.
3. **Tensiones.** Contradicciones o huecos entre lo que quiere y su plan (por ejemplo,
   "quiero dedicarme full time" sin fuente de ingreso; un tema muy amplio sin pregunta
   concreta; inseguridad sobre su aporte que contradice su trayectoria). Cada una se vuelve
   una pregunta de coaching, no un juicio.
4. **Caminos (2 a 4).** Cada uno con: qué es, por qué encaja con ella, qué la frena, un
   **experimento barato** de 2 a 6 semanas para probarlo, y oportunidades concretas
   verificadas (link, fecha, requisitos). Ordenarlos por encaje, diciendo por qué.
5. **Próximo paso dentro de BAISH**, si hay uno que encaje de verdad (otro curso, grupo de
   lectura, investigación, facilitar). Si no encaja, no se fuerza.

### 4. Escribir el documento de preparación

`revisiones/YYYY-MM-DD-asesoria-<slug>.md` en el checkout principal, con esta forma:

1. Una línea de contexto (quién, qué curso hizo, qué pide de la sesión).
2. **Perfil en 5 líneas** y su teoría de cambio citada.
3. **Preguntas para la sesión**, ordenadas para una charla de 45 a 60 minutos: abrir
   (qué quiere sacar de la charla), explorar tensiones, elegir un camino, comprometer un
   paso con fecha.
4. **Caminos**, en tabla: camino · por qué encaja · qué la frena · experimento · encaje 🟢🟡🔴.
5. **Oportunidades verificadas**, cada una como link descriptivo con fecha de cierre,
   idioma y costo. Las no verificadas aparte, marcadas.
6. **Gente y organizaciones** a las que conviene conectarla, solo si son públicas y
   pertinentes; las presentaciones las hace quien asesora.
7. Fuentes en `<details>`.

Abrirlo con `~/.claude/bin/roughdraft-focus <path>` si quien asesora está trabajando en
esto ahora; si no, `~/.claude/bin/review-batch queue <path> --kind info`.

## Modo Post

Entrada: notas de la sesión (Granola, carpeta de la reunión, o lo que dicte quien asesora)
y el documento de preparación.

1. Extraer lo que la persona eligió y se comprometió a hacer, con fechas. Lo que no se
   dijo no se agrega.
2. Escribir el **plan de acción** de la persona, en español, en segunda persona, una
   página: su objetivo a 6 meses en sus palabras, 3 a 5 pasos con fecha (cada uno empieza
   con un verbo, como checklist), recursos con link, y cuándo es el próximo contacto.
   Mismo archivo, sección nueva, o `revisiones/YYYY-MM-DD-plan-<slug>.md`.
3. Redactar el **mensaje de seguimiento** en la voz de quien asesora (pasarlo por la skill
   `humanizer` si es el coordinador): agradece, resume en 2 líneas lo que acordaron, adjunta el plan
   y deja abierta la próxima charla. No se envía: lo manda quien asesora.
4. Las tareas de quien asesora (presentaciones prometidas, mandar un recurso) van como
   checklist al final del reporte; si quiere, a SP.

## Cierre

Reportar solo lo que queda pendiente para quien asesora, como `- [ ]`.
