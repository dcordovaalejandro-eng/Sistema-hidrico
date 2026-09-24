# Análisis del prompt maestro para Yaku Insight

## Objetivo del documento

Este archivo recoge la interpretación del documento maestro de referencia para la construcción del portal público de Yaku Insight. Su propósito es servir como base de diseño, producto y desarrollo frontend sin alterar el código aún.

## Resumen ejecutivo

El documento define una landing page premium para Yaku Insight, orientada a presentar la marca, explicar la solución y ofrecer acceso rápido al sistema mediante un login visible y elegante.

No se trata de un dashboard administrativo ni de una interfaz genérica. La propuesta exige una identidad muy específica: moderna, tecnológica, peruana, sostenible y centrada en el agua.

## Objetivo principal

La primera capa de Yaku Insight debe cumplir dos propósitos simultáneamente:

1. permitir que un usuario existente inicie sesión rápidamente;
2. presentar a la empresa, su actividad, sus beneficios y su producto.

El sitio debe funcionar como:

- portal institucional;
- landing comercial;
- punto de acceso al sistema.

## Identidad de marca

Nombre: YAKU INSIGHT
Tagline: Water Intelligence System

La marca está asociada a:

- agua;
- inteligencia;
- tecnología;
- datos;
- naturaleza;
- sostenibilidad;
- Perú;
- innovación;
- monitoreo;
- automatización.

La identidad debe transmitir:

- confianza;
- precisión;
- modernidad;
- sostenibilidad;
- claridad;
- tecnología;
- tranquilidad;
- control.

## Paleta oficial

Se define esta base cromática:

- --yaku-blue: #0B3D91
- --yaku-turquoise: #00B4E6
- --yaku-pink: #F4A7B9
- --yaku-green: #4F8A58
- --yaku-fog: #F7F7F7

Esta paleta es obligatoria de base y no debe ser reemplazada por colores aleatorios.

## Referencia visual principal

El documento indica que la referencia visual principal es el mockup provisto. La implementación debe respetar:

- hero amplio;
- login flotante a la derecha;
- navegación superior limpia;
- delfín rosado amazónico como símbolo clave;
- paisaje/agua como fondo;
- ondas fluidas;
- tarjetas blancas con bordes suaves;
- azul profundo como principal;
- turquesa como secundario;
- rosa amazónico como acento;
- verde selva como acento ambiental;
- tipografía moderna;
- gran cantidad de espacio en blanco;
- visual premium.

## Tipografía sugerida

- Montserrat para títulos y navegación;
- Inter para textos generales, formularios y UI.

Jerarquía sugerida:

- H1: 64–80 px desktop;
- H2: 36–48 px;
- H3: 24–32 px;
- body: 16–18 px;
- small: 13–14 px;

Se recomienda usar clamp() para responsive.

## Estructura de la landing

La estructura requerida es la siguiente:

1. Header / navegación
2. Hero + Login
3. Barra de capacidades
4. Nosotros
5. Qué hacemos
6. Beneficios
7. Tecnología
8. Producto
9. Contacto
10. Footer

## Header

Debe incluir:

- logo a la izquierda;
- navegación central;
- botón Ingresar a la derecha.

Items sugeridos:

- Nosotros
- Qué hacemos
- Beneficios
- Tecnología
- Producto
- Contacto

Debe volverse sticky al hacer scroll, con fondo blanco o glass muy sutil y sombra ligera.

## Hero

El hero es la sección más importante. Tiene dos columnas:

- izquierda: contenido de marca;
- derecha: card de login.

Se propone este H1:

"Inteligencia hídrica para un futuro más sostenible"

Con énfasis en "más sostenible".

También se indica incluir un texto institucional breve y una fila de beneficios rápidos:

- Tecnología con propósito
- Personas en el centro
- Un futuro más sostenible

## Fondo del hero

Debe sugerir agua y profundidad visual:

- paisaje acuático/natural;
- ondas SVG;
- gradientes;
- capas transparentes;
- delfín rosado;
- profundidad visual.

Se pide parallax sutil, ondas moviéndose lentamente y profundidad entre capas.

## Delfín

Debe funcionar como símbolo premium de marca. No debe verse caricaturesco. Debe integrarse con discreción y floater muy leve.

## Login

Debe estar en una card flotante a la derecha del hero y debe tener:

- logo pequeño;
- título Iniciar sesión;
- texto de apoyo;
- correo y contraseña;
- mostrar/ocultar contraseña;
- validación visual;
- focus, error, loading y disabled;
- botón principal;
- link ¿Olvidaste tu contraseña?;
- separador con "o";
- botón secundario Solicitar acceso.

La UX debe ser clara, premium y confiable.

## Comportamiento con scroll

Cuando el usuario hace scroll:

- el login debe perder protagonismo;
- puede reducir opacidad;
- puede moverse ligeramente hacia arriba;
- puede escalar mínimamente;
- debe desaparecer elegantemente al salir del hero.

El header debe mantener visible el botón Ingresar.

## Barra de capacidades

Debajo del hero debe ir una banda horizontal con capacidades clave:

- Monitoreo en tiempo real
- Calidad del agua
- Análisis de datos
- Sensores IoT
- Alertas inteligentes
- Ecosistemas más saludables

Debe sentirse premium y, en móvil, puede convertirse en grid o scroll horizontal.

## Sección Nosotros

Debe presentar una empresa peruana con visión global y un enfoque claro en sostenibilidad, innovación y bienestar.

Debe incluir:

- título pequeño: NOSOTROS;
- texto institucional;
- imagen relacionada con agua o naturaleza peruana;
- badge: Tecnología peruana para un mundo mejor.

## Sección Qué hacemos

Debe explicar que la empresa convierte datos en soluciones reales. Se espera una narrativa clara y orientada a impacto y valoramiento del agua.

## Sección Beneficios

Debe contener tres bloques principales:

- Automatizado
- Inteligente
- De calidad

Con textos orientados a eficiencia, decisión basada en datos y control operativo.

## Sección Tecnología

Se pide mayor contenido en torno a innovación aplicada al agua, con módulos visuales conectados:

- Sensores IoT
- Análisis de datos
- Machine Learning
- Automatización

La idea visual es que la tecnología “fluya” como agua, con líneas o trazos que aparezcan al hacer scroll.

## Sección Producto

Debe resaltar el monitorizador inteligente de agua como producto principal, con mockup, descripción y capacidades principales:

- monitoreo;
- telemetría;
- sensores;
- alertas;
- datos históricos;
- análisis;
- calidad;
- consumo.

## Sección Contacto

Formulario con:

- Nombre
- Empresa
- Correo de empresa
- Número de teléfono
- Mensaje

Debe incluir validación, estados de error, éxito y loading. No depender únicamente de placeholders.

## Footer

Debe ser limpio, con logo, tagline, links principales, contacto y copyright.

## Animaciones

Se pide animación con moderación y calidad:

- CSS transitions;
- Intersection Observer;
- Framer Motion opcional;
- GSAP solo si aporta valor.

Movimiento sugerido:

- opacity 0 → 1;
- translateY 24px → 0;
- scale 0.98 → 1;
- reveal al entrar en viewport;
- parallax sutil.

## Responsive

Se requieren adaptaciones para:

- mobile (< 768px)
- tablet (768–1024px)
- desktop (> 1024px)
- large (> 1440px)

Requisito importante: no simplemente comprimir el desktop; la experiencia debe reinventarse para móvil.

## Accesibilidad

Se exige:

- contraste adecuado;
- foco visible;
- labels en formularios;
- HTML semántico;
- alt text;
- diseño adaptable a reduced-motion.

## Performance

Debe priorizar:

- carga rápida;
- imágenes optimizadas;
- SVG para formas;
- evitar videos pesados;
- lazy loading;
- mínima JS innecesario.

## Stack recomendado

Si aún no hay frontend definido, el documento recomienda:

- Next.js
- TypeScript
- Tailwind CSS
- Framer Motion
- Lucide Icons

Si el proyecto ya tiene stack, se recomienda adaptar la solución a ese entorno en lugar de reemplazarlo arbitrariamente.

## Reglas de no hacer

No debe usarse:

- Bootstrap genérico;
- Material UI sin personalización;
- neón cyberpunk;
- colorimetría aleatoria;
- glassmorphism excesivo;
- 3D innecesario;
- animaciones agresivas;
- desorden visual;
- diseño de plantilla.

## Criterios de aceptación

La implementación será correcta si:

- recuerda claramente al mockup;
- la marca Yaku Insight es reconocible;
- el login está visible a la derecha en desktop;
- la navegaición es sticky;
- las secciones tienen flujo visual coherente;
- existe movimiento sutil y premium;
- el delfín está presente sin dominar la UI;
- la web funciona en desktop, tablet y móvil;
- existe validación de formularios;
- no hay errores de consola;
- el código está dividido en componentes y compila correctamente.

## Conclusión

Este documento no especifica solo una página bonita: define una experiencia de marca premium para Yaku Insight, con una narrativa clara de empresa + tecnología + solución + acceso al sistema. La pieza central es el hero con login flotante sobre un fondo acuático y simbólico, con un diseño moderno y sobrio que refuerza la identidad peruana y tecnológica de la marca.

El objetivo final es lograr una landing útil, elegante, funcional y preparada para integrarse con el sistema.
