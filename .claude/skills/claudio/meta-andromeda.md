# Meta Andromeda: cómo arma el estudio las campañas de ahora en más

Pedido del dueño (02/12/2026): pasarle a todo el equipo lo nuevo de Andromeda para las próximas campañas.
Fuente: Engineering at Meta, 28/10/2026,
https://engineering.fb.com/2026/10/28/ml-applications/meta-andromeda-next-gen-ads-retrieval-gpu-co-design/

## Qué dice el artículo (✓, citado)
- Andromeda es la **primera etapa** del reparto de anuncios ("personalized ads retrieval"). De todos los anuncios
  que pueden salir, elige unos pocos candidatos para cada persona. Después, otra etapa (ranking) decide cuál se muestra.
- La versión nueva evalúa "every eligible ad" a más de "one billion ads per second", con "a 100x lift compared to
  the 2024 Meta Andromeda system". Para el anunciante dice: "Since 2025, Meta Andromeda has delivered a 2.4%
  increase in conversions on Facebook".
- Las reglas de segmentación del anunciante se aplican **antes** de que el modelo puntúe ("targeting rules" en
  el index matching). Advantage+ agranda el grupo de anuncios elegibles.
- El modelo de cada persona usa lo que hizo con anuncios antes ("sequential ad engagement events") y lo que
  hace en Facebook, Instagram y las demás apps ("cross-surface co-engagement signals").
- La IA generativa ya creó "hundreds of millions of new ads": el grupo de candidatos creció muchísimo.
- **No da ninguna recomendación para anunciantes.** No habla del tamaño del público, de cuántos anuncios poner
  por conjunto, ni del píxel o la API de conversiones. El 2,4 % es un promedio de la plataforma, no una promesa
  para una cuenta chica.

## Qué hacemos con eso (≈ inferencia del estudio, a probar con números)
Estas reglas salen de cómo funciona Andromeda **y** de lo que ya vimos en las cuentas. Se prueban y se miden.

1. **La creatividad es la segmentación.** Andromeda busca a la persona para cada anuncio. Por eso cada conjunto
   lleva **3 a 6 piezas DISTINTAS de verdad**: otro gancho, otro formato (video, arte, carrusel), otra cara, otro
   ángulo (precio, miedo, resultado, testimonio). Cambiarle solo el color o una palabra NO cuenta como pieza nueva.
   - Carla y Rodrigo piensan en **conceptos**, no en variantes.
   - Señal típica: un conjunto con una sola pieza vieja que se encarece semana a semana.
2. **Menos conjuntos, más amplios.** No se arman dos conjuntos para el mismo servicio en la misma zona: compiten
   entre ellos en la subasta.
   - Lo vimos en una cuenta: un conjunto nuevo de 15 km encima de otro de 8 km del mismo servicio pagaba bastante
     más cada mil personas que el que ya estaba.
   - Un servicio y una zona = un conjunto, con varias piezas adentro.
   - Se separa por ciudad o servicio solo cuando el presupuesto y el mensaje son distintos.
3. **Segmentación amplia y honesta.** Lo que se pone como límite fijo (edad, zona, exclusiones) recorta ANTES de
   que el modelo elija. Se limita solo lo que es verdad del negocio: la zona a la que la clínica llega, el
   +18/+20, los que ya son pacientes. Lo demás lo encuentra el modelo.
   - ⚠️ Con el público Advantage+ prendido, la edad y el sexo son **sugerencias**, no límites. Si el dueño pide un
     límite real («20-44»), hay que apagar Advantage+ o decirle que es una sugerencia.
4. **Darle señales buenas.** El modelo aprende de lo que la gente hace. Por eso le mandamos lo que pasa DESPUÉS
   del chat:
   - las ventas y atenciones con la API de conversiones (compradores del CRM, atenciones pagadas de la clínica);
   - las listas de clientes para excluirlos o para armar públicos parecidos.
   Optimizar por conversación está bien; si hay ventas medibles, se pasa a optimizar por compra.
5. **Dejarlo aprender.** Cada cambio de público, de presupuesto grande o de piezas lo vuelve a la fase de
   aprendizaje. Los cambios van **juntos y pocos**, y se juzgan después de 3 días
   completos, no en medio día.
6. **Piezas nuevas seguido.** Con tantos anuncios compitiendo, una pieza se gasta más rápido. Cada lunes, en el
   comité, por conjunto: si en 2 semanas subió el costo por chat y no entró nada nuevo, se pide una pieza nueva.
7. **Medir, no creer.** No le decimos al cliente que «Andromeda mejora un 2,4 %». Lo que se promete se mide en SU
   cuenta: costo por chat, chats que terminan en paciente o compra, contra la semana anterior.

## Quién hace qué
- **Paula (pauta)**:
  - arma con un conjunto por servicio y zona, 3 a 6 piezas adentro y segmentación amplia;
  - no duplica conjuntos;
  - junta los cambios en uno solo;
  - propone alimentar a Meta con compradores o pacientes.
- **Carla (creativa)** y **Rodrigo (redactor)**: cada pedido trae 3 conceptos distintos como mínimo (gancho,
  formato, ángulo), no variantes del mismo.
- **Daysi (datos)**:
  - mira el cansancio por conjunto (costo por chat subiendo con las mismas piezas);
  - avisa cuando dos conjuntos compiten en la misma zona;
  - no juzga un cambio antes de 3 días completos.
- **Claudio**: en cada propuesta revisa que cumpla estas reglas; si se aparta, lo dice y por qué.
