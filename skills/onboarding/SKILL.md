---
name: onboarding
description: Onboardea a una persona que se suma a BAISH (cursos, otra task force, ayudante, facilitación, equipo) y le deja todo en una página de Notion compartida con su mail de BAISH. Primero le da los accesos (cuenta de Google @baish.com.ar, Slack, Notion, Granola, Drive, WhatsApp) y comprueba que puede entrar; guarda su login en la bóveda «Trabajo» de Proton Pass y le manda aparte, con el OK del coordinador, un link seguro que vence a la semana; verifica cada link y le pasa al coordinador la lista para que los revise uno por uno antes de compartir. No comparte nada sin su OK. Usar cuando haya que onboardear a alguien, armar el documento de bienvenida de una persona nueva, o diga "onboarding de <persona>".
---

# Onboarding de una persona en BAISH

Se armó el 2026-11-30 con el onboarding de una persona nueva como ayudante de TAIS 4ta (D122, D123). Lo que se escribe para la persona va en español rioplatense, con la skill `humanizer`; con el coordinador se habla en inglés.

## ⚠️ El link de la contraseña va aparte

El link de Proton Pass abre la contraseña de la cuenta de BAISH, así que no va en la página de onboarding: viaja en un mensaje aparte (Step 6), y la página se comparte con el mail de BAISH, que la persona abre después de entrar con esa contraseña (D128). Vale para personas y para agentes de IA:

- Ni la contraseña ni el link de Proton Pass se escriben en ningún archivo (tampoco en `revisiones/`, en logs, en `session-progress.md` ni en un commit), ni en una página de Notion, ni en un canal, ni en el brief o el prompt de otro agente. El único lugar donde vive el link es el mensaje a la persona.
- Un agente no imprime la contraseña en la terminal y no la pasa como argumento de un comando: la manda por stdin (Step 2). Si la lee de un mensaje para guardarla, no la repite en su respuesta.
- La página de onboarding se comparte solo con la persona. Nunca con "anyone with the link", nunca en un canal ni en una página del equipo.

## Entrada

Preguntar lo que falte, en una sola pregunta:

- Nombre y apellido, y mail personal o un chat donde ya esté (para mandarle el mensaje con la contraseña).
- Su cuenta `@baish.com.ar`: la crea un admin de la organización, que le pasa al coordinador el mail y la contraseña provisoria.
- Dónde entra: área o task force, y si es de cursos, curso, edición, rol (ayudante, facilitador o facilitadora, equipo) y cohorte.

## Step 1. Juntar los datos

Cada dato del documento sale de una fuente que se cita en el gate. Lo que no se encuentra se pregunta, nunca se completa a ojo.

- **Base, para todas las personas:** quién lidera su área y con quién trabaja el día a día (para cursos, la tabla Programs del `CLAUDE.md` de cursos y la fila de la edición en 🪵 Projects; para otras áreas, el `CLAUDE.md` de BAISH-local y el de su repo), y los canales de Slack de su área (`slack_search_channels`).
- **Si es de un curso,** además:
  - La descripción del curso (qué es, el rol, los consejos para las sesiones) vive en la plantilla compartida de Notion «Plantilla: onboarding de una persona nueva» (`<NOTION_ID>`), sección «Descripciones de los cursos», que también usan el owner de TAIS y el equipo de operaciones: es la única fuente (D126). Si el curso no tiene su sección, se arma en esta corrida desde `docs/bluedot-cursos-reference.md`, la guía de facilitación del curso y lo que diga el owner, y al final se agrega a la plantilla con el OK del coordinador.
  - Canal de facilitación de la edición (hoy `#curso-<curso>-facilitacion-<n>`), cohortes, horarios y quién facilita cada una (Drive: el doc de seguimiento de mensajes de aceptación y los docs de sesiones), y la weekly del curso (Granola, dos reuniones seguidas que coincidan, o el calendario).

## Step 2. Guardar el login en Proton Pass

1. Crear el item en la bóveda **Trabajo** con `pass-cli`, con la contraseña por stdin (nunca como argumento):
   ```bash
   python3 -c 'import json,sys; print(json.dumps({"title": sys.argv[1], "username": None, "email": sys.argv[2], "password": sys.stdin.read().strip(), "totp_uri": None, "urls": ["https://mail.google.com"]}))' "BAISH · <Nombre Apellido> (Google)" "<mail>@baish.com.ar" <<< "$PASSWORD" \
     | pass-cli item create login --vault-name Trabajo --from-template -
   ```
   Verificar con `pass-cli item list --vault-name Trabajo` que el título aparece (#22).
2. `pass-cli` no crea links públicos. El coordinador lo hace en la app: abrir el item, **Share → Secure link**, vencimiento a **7 días**, y pegar el link en la terminal. La `[fecha]` de la plantilla es el día en que se crea el link más 7, escrito como fecha ("lunes 7 de diciembre"). La persona no necesita cuenta de Proton para abrirlo. Al vencer el link, el login queda en la bóveda.

Si algo de la contraseña parece un error de tipeo (un `>` o un espacio al final), se guarda tal cual y se le avisa al coordinador en una línea para que lo confirme con un admin de la organización.

## Step 3. Dar los accesos primero

No sirve mandarle un link a algo donde no puede entrar. Antes de redactar, cada plataforma del documento tiene que dejarla entrar con su mail de BAISH:

- **Slack:** invitación al workspace con el mail de BAISH y a los canales de su área. Si ya estaba con un mail personal, su cuenta pasa al mail de BAISH: se le cambia el mail (no se crea una segunda), así conserva canales e historial.
- **Notion:** desde el Share de la página de su edición o área se invita su mail de BAISH con **Can edit**; Notion lo agrega como guest. En «Upgrade guest to member?» se toca **Request upgrade**: como guest ve la página pero no las filas de la base de tareas, así que tiene que ser miembro (el coordinador, 2026-11-30). La solicitud la aprueba un admin del workspace, así que va en el pedido a un admin de la organización. En «Some linked content is not visible» se toca **Got it**, nunca **Grant access**: le daría a todas las personas invitadas a esa página acceso de lectura a la base 📑 Tasks entera, de todas las áreas. El link a la vista de tareas se verifica después de que un admin de la organización lo apruebe.

**Se linkea la vista más específica, nunca la general.** En Notion va la vista de su curso o edición que usa su owner (para TAIS 4ta, «Hojas de las tareas» de `Curso | TAIS 4ta`, que armó el owner de TAIS), no la página de Cursos con todos los cursos ni una vista del coordinador: la gente se pierde en las que tienen más información, y mucha solo le sirve al coordinador (D124). Vale igual para Drive, Slack y Granola: la carpeta, el canal o el doc de su curso antes que el general. La vista se busca en la página de la edición (`notion-fetch` del bloque de tareas, que lista sus vistas) y, si hay varias, se pregunta cuál usa el owner.
- **Granola:** su cuenta de BAISH en el workspace de Granola y en la carpeta de su área.
- **Drive:** los docs que se le linkean, compartidos con su mail de BAISH o abiertos al dominio `baish.com.ar`.
- **WhatsApp:** el grupo de su cohorte o de su área, si existe.

Todo lo que el coordinador puede hacer con su cuenta lo hace la skill por él; a un admin de la organización va solo lo que necesita un acceso que el coordinador no tiene (por ejemplo crear la cuenta de Google o cambiar el mail de alguien en Slack), con el pedido ya armado. Lo que se hace por API se hace por API; lo demás, desde el navegador de Orca con la sesión del coordinador (skill `orca-cli`). Cada invitación le llega a la persona, así que la lista entera pasa por un OK del coordinador antes de mandarse (una sola pregunta). Lo que solo puede hacer otra persona (por ejemplo un admin de la organización como admin de Google, o sumar a un grupo de WhatsApp) va a la checklist del gate con quién lo hace.

El pedido a un admin de la organización (lo que necesita un acceso que el coordinador no tiene) se le muestra al coordinador en la terminal y sale desde Slack con su OK ahí, nunca como borrador (D125).

Los accesos los da el coordinador, no el owner del curso (D129): en la página, quien no puede entrar a Slack, Notion o Granola le avisa al coordinador; al owner solo se le pide lo propio de su curso.

## Step 4. Redactar

El texto sale entero de la plantilla de Notion «Plantilla: onboarding de una persona nueva» (`<NOTION_ID>`), que es la única fuente (D127): leerla con `notion-fetch` en cada corrida, nunca de una copia local. Se toma todo menos el recuadro «Cómo usar esta plantilla» y la sección «Descripciones de los cursos»; cada hueco entre corchetes se completa con lo de los Steps 1 y 3; si es de un curso, las secciones de ese curso van en los lugares «[Si es de un curso: ...]» y los ítems de su «Para arrancar» se suman a la lista; si no, esos lugares se sacan. Todo lo que lleva a otro lugar va linkeado, sobre un texto que dice adónde lleva, como manda la regla global (`~/.claude/rules/communication.md`, «Everything that sends the reader elsewhere is a link»). Pasar el texto por `humanizer` y su scan. Sin masculino genérico para grupos. La página no lleva el link de Proton Pass: solo dice que la contraseña llega aparte y cuándo vence.

## Step 5. Verificar los links

Dos pasadas, y el documento no se comparte hasta que las dos estén limpias.

1. **Automática.** Para cada link del documento:
   - que responda (`curl -sIL -o /dev/null -w '%{http_code}'`, o `~/.local/bin/leer-pagina` si es una página con JavaScript);
   - que la persona pueda entrar con su mail de BAISH: en Drive, `get_file_permissions` lista su mail o el dominio; en Slack, `slack_list_channel_members` del canal la incluye con la cuenta de BAISH; en Notion, `notion-search` con `query_type: "user"` la encuentra. Un link al que todavía no puede entrar vuelve al Step 3: se resuelve el acceso o el link sale del documento. No se comparte un link "pendiente de acceso".
   El link de Proton Pass no se abre desde un agente.
2. **el coordinador, uno por uno.** El gate le muestra cada link como una casilla, con a qué lleva y el resultado de la pasada automática. Él abre cada uno, y también el de Proton Pass del mensaje (que la contraseña esté y que el vencimiento sea a 7 días), y los tilda. Un link sin tildar no se comparte.

El gate es un documento de revisión (`/revisar`, en `revisiones/` del checkout de cursos) sin el link de Proton Pass: ahí figura como `link de Proton Pass (lo abrís desde la app)`.

## Step 6. Crear la página y compartirla

1. Crear la página de Notion en privado (`notion-create-pages` con `creation_mode: "draft"`), con título `Onboarding: <Nombre Apellido>` y el texto del Step 4. Verificar con un fetch que no queda ningún hueco entre corchetes (las casillas `- [ ]` no cuentan).
2. Con el OK del coordinador en el gate, compartirla desde el navegador de Orca: Share → invitar su mail de BAISH con permiso **Can view**, y confirmar que el acceso general queda en "Only people invited". No se publica a la web.
3. **El mensaje con la contraseña.** Se le muestra al coordinador en la terminal y, con su OK ahí, sale por el canal que la persona ya usa (su mail personal, o un DM o chat donde ya esté): su mail de BAISH, el link de Proton Pass con la fecha en que vence, que Gmail le va a pedir cambiar la contraseña, y que con esa cuenta abre su página de onboarding en Notion (con el link). En su voz, con `humanizer`. Nunca como borrador (D125).
3. Comprobar en el mismo menú Share que la lista de acceso es el coordinador y la persona, nadie más, y abrir la página en la app de Notion (`open "notion://www.notion.so/<id sin guiones>"`).

## Al terminar

- Si el curso no tenía su sección en la plantilla de Notion, agregarla con lo que se usó (sin datos de la persona ni de la edición), con el OK del coordinador.
- Lo que el coordinador corrigió del texto general en el gate pasa a la plantilla de Notion (texto general o sección del curso), con su OK, porque la usan el owner de TAIS, un admin de la organización y Clara.
- Commitear en `cursos-privado` (sin pedir OK, CLAUDE.local.md), revisando antes que el diff no tenga contraseñas ni links de Proton Pass.
