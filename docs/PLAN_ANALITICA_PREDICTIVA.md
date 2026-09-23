# Plan de analítica predictiva y alertas de riesgo futuro

## Ejecución de la lista — 23 de septiembre de 2026

Implementada la primera versión de las fases 1–8: preparación de datos, patrones, baseline con horizontes 6/12/24 h, alertas básicas, API autorizada, panel web, pruebas y documentación. El detalle de decisiones, requisitos de historia, limitaciones y activación se encuentra en [ANALITICA_IMPLEMENTACION.md](ANALITICA_IMPLEMENTACION.md).

- [x] 1–4: estructura, modelos, trazabilidad, features y consumo por intervalos.
- [x] 5–8: patrones, comparación, clasificación y persistencia por instalación/punto/intervalo.
- [x] 9–13: baseline, pronóstico, bandas, MAE/error relativo y endpoint.
- [x] 14–18: motor de alertas, probabilidad heurística, detalle y cambios de estado.
- [x] 19–21: FastAPI, validación, filtros y autorización multiusuario.
- [x] 22–26: panel conectado con cards, gráficos, alertas y estados de riesgo.
- [x] 27–29: pruebas de historia insuficiente, anomalías, API y umbrales conservadores.
- [x] 30–31: README, ejemplos y distinción entre conceptos.

Pendiente de operación: aplicar 005 en la base de destino, conectar historia real y validar la precisión en campo. Modelos robustos y probabilidades calibradas de falla permanecen como evolución posterior. Los apartados siguientes conservan el plan original y su estado previo a esta implementación.

## Objetivo

Definir la siguiente capa de desarrollo del proyecto: analítica predictiva, aprendizaje de patrones de consumo y alertas de riesgo futuro para el sistema hídrico.

Este documento sirve como guía operativa para continuar con cambios en el repositorio y para alimentar futuras implementaciones con Codex.

---

## 1. Estado actual del proyecto

La base actual del repositorio está enfocada en:

- backend con FastAPI
- autenticación y autorización
- gestión administrativa
- infraestructura de almacenamiento y diseño de datos
- dashboard visual base

La analítica predictiva no está implementada todavía como módulo funcional. El sistema tiene un mockup visual de predicción, pero eso no reemplaza un hito real de ciencia de datos.

Los hitos documentados indican que la analítica aparece más adelante en el roadmap:

- Hito 10: ingesta de mediciones
- Hito 15: detección inicial de anomalías
- Hito 16: forecasting y evaluación del modelo

---

## 2. Principio del enfoque

La analítica debe separarse en dos módulos complementarios:

1. Módulo de riesgo futuro
2. Módulo de aprendizaje de patrones de consumo

Esto permite construir un sistema útil, realista y mantenible sin depender de un único modelo muy grande.

---

## 3. Módulo 1: alertas de riesgo futuro

### Objetivo

Predecir eventos que pueden ocurrir en el futuro cercano, con base en tendencias de sensores y consumo.

### Casos de uso

- Riesgo de nivel bajo del reservorio
- Aumento inusual de consumo
- Pérdida de presión
- Posible fuga en la línea
- Fallo próximo de sensor
- Deterioro de calidad del agua proyectado
- Mantenimiento preventivo recomendado

### Variables analizadas

- nivel del reservorio
- caudal
- presión
- consumo acumulado
- turbidez
- pH
- frecuencia de lectura
- estado del sensor
- tiempo de inactividad

### Fuentes de información

- series históricas de mediciones
- promedio histórico por hora/día
- umbrales operativos
- rango esperado por instalación
- alertas previas

### Regla de negocio sugerida

Cada alerta predictiva debe incluir:

- tipo de riesgo
- severidad
- probabilidad estimada
- ventana temporal (por ejemplo 6h / 12h / 24h)
- mensaje legible para el usuario
- indicación de confianza o incertidumbre

### Ejemplos de notificaciones

- “Riesgo alto de nivel bajo en 18 horas.”
- “El consumo proyectado supera la media histórica en 23%.”
- “Se recomienda revisar la línea principal: tendencia sugiere fuga.”
- “Probabilidad de desgaste del sensor superior al umbral recomendado.”

### Requisito de UI

La web debe mostrar:

- tarjeta de riesgo futuro
- estado: bajo / medio / alto
- gráfico de tendencia con pronóstico
- texto accionable
- fecha estimada

---

## 4. Módulo 2: aprendizaje de patrones de consumo

### Objetivo

Aprender cómo se comporta el consumo en distintos tiempos y condiciones para detectar desviaciones.

### Qué debe aprender

- consumo promedio por hora
- consumo promedio por día/semana
- picos de demanda
- consumo nocturno
- días con uso atípico
- comportamiento por instalación
- patrones por tipo de instalación o usuario

### Variables de entrada

- consumo por intervalo de tiempo
- hora del día
- día de la semana
- temporada
- estado de sensores
- volumen en reservorio
- eventos operativos previos

### Salidas esperadas

- consumo esperado para el próximo período
- desviación actual vs promedio histórico
- nivel de anomalía
- clasificación: normal / atípico / crítico
- recomendación operativa

### Ejemplos de resultados

- “El consumo esperado para hoy es 320 L.”
- “Se detectó un pico 18% superior al patrón habitual.”
- “El uso nocturno está por encima del comportamiento histórico.”

---

## 5. Recomendación técnica

### Arquitectura sugerida

- Capa de ingesta: recibe mediciones y las normaliza
- Capa de almacenamiento: guarda series históricas y metadatos
- Capa de analítica: genera features, compara patrones y calcula predicciones
- Capa de reglas de negocio: genera alertas accionables
- Capa de presentación: muestra resultados en la web

### Tecnologías sugeridas

- Python
- pandas
- numpy
- scikit-learn
- statsmodels (opcional)
- plotly o matplotlib para visualización analítica
- FastAPI para servir resultados
- MySQL para persistencia

### Modelos sugeridos

- línea base histórica
- regresión lineal
- árboles de decisión
- modelos de series temporales
- detección de anomalías

### Regla de prioridad

No empezar con un modelo complejo. Primero:

1. construir la línea base
2. detectar patrones simples
3. evaluar desviaciones
4. luego agregar modelos más avanzados

---

## 6. Estructura de datos recomendada

### 6.1 Alertas predictivas

Campos sugeridos:

- id
- instalacion_id
- tipo_alerta
- severidad
- probabilidad
- fecha_estimacion
- mensaje
- origen_modelo
- estado
- created_at

### 6.2 Patrones de consumo

Campos sugeridos:

- id
- instalacion_id
- fecha_hora
- consumo_real
- consumo_esperado
- desviacion
- categoria
- etiqueta
- fuente

### 6.3 Predicciones

Campos sugeridos:

- id
- instalacion_id
- variable
- horizonte
- valor_estimado
- limite_inferior
- limite_superior
- fecha_emision
- modelo_id
- confianza

---

## 7. Requisitos de UI para la web

La interfaz final debería incluir estas tarjetas y secciones:

- Indicadores actuales
- Predicción operativa
- Riesgo futuro
- Patrones de consumo
- Anomalías detectadas
- Recomendaciones
- Historial y evolución

### Diseño recomendado

- cards con color por severidad
- iconos claros para cada alerta
- textos accionables, no técnicos
- gráficos con tendencia y pronóstico
- filtros por tiempo y instalación

---

## 8. Criterio de aceptación del módulo

El módulo de analítica predictiva estará considerado listo cuando:

- identifica tendencias relevantes en consumo y nivel
- genera predicciones con rango temporal definido
- distingue entre normal, atípico y crítico
- produce alertas accionables
- presenta resultados en la web con claridad
- conserva trazabilidad y origen de los datos

---

## 9. Lista de trabajo recomendada para nuevos cambios

### Fase 1: Base analítica

- preparar dataset histórico de mediciones
- normalizar timestamps y unidades
- calcular métricas agregadas por hora/día
- definir baseline de consumo

### Fase 2: Patrones

- generar consumo esperado por hora
- comparar consumo real vs esperado
- detectar picos y caídas inusuales
- etiquetar patrones

### Fase 3: Predicción

- generar pronóstico de 6h, 12h, 24h
- evaluar nivel del reservorio
- evaluar riesgo de fuga
- calcular probabilidad de severidad

### Fase 4: Alertas

- crear motor de alertas predictivas
- asignar severidad
- añadir mensajes accionables
- publicar resultados en API

### Fase 5: Integración web

- card de riesgo futuro
- card de patrones de consumo
- panel de alertas predictivas
- gráficos comparativos
- filtros por instalación/periodo

---

## 10. Recomendación para Codex

Cuando se trabaje con Codex, conviene pedir cambios en estas áreas como tareas separadas:

1. definir el dataset histórico
2. crear la lógica de features y patrones
3. implementar el modelo predictivo
4. generar alertas de riesgo futuro
5. exponer endpoints de analítica
6. integrar la web con estos resultados

Esto reduce errores y mantiene el proyecto ordenado.

---

## 11. Frase guía final

La analítica no debe ser un adorno del dashboard: debe producir información accionable, con patrones aprendidos y alertas que ayuden a prevenir fallos antes de que ocurran.
