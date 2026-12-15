# Diseño de certificados (Certifier)

Los certificados se emiten desde la cuenta compartida de BAISH en Certifier (<EMAIL>, plan gratis de 250 certificados por año; el acceso se le pide a quien lidera el equipo de cursos), con el diseño "Certificado BAISH opción 1". La cuenta y el diseño se crearon el 2026-12-09; antes cada persona emitía desde su propia cuenta. Un solo diseño sirve para todos los cursos: el nombre del curso sale del nombre del template (`[group.name]`). El paso a paso de emisión está en la tarea 5.4 del template de cursos en Notion.

Este folder es el respaldo por si el diseño se pierde o hay que rehacerlo:

- `diseno.json`: posición, ancho, fuente, tamaño, color y alineación exactos de cada campo, tal como los guarda el editor de Certifier.
- `fondo-opcion-1.png`: el fondo que se sube con Add Background Image.
- `referencia.png`: cómo tiene que verse el certificado emitido (vista previa del 2026-11-05).

El diseño de la cuenta compartida se armó arrastrando cada campo y quedó a menos de 0,1 % de los valores de `diseno.json` (menos de un píxel en pantalla).

Para rehacerlo: subir el fondo, agregar los cuatro atributos y ajustar cada uno a los valores de `diseno.json`. Comparar la vista previa contra `referencia.png` antes de emitir.

El editor de Certifier no muestra campos numéricos de posición: los valores sirven para verificar (por ejemplo leyendo el estilo de cada campo en el navegador), no para tipearlos.
