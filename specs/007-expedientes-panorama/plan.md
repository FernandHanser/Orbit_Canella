# Plan

RF-05 y RF-06 mantienen paginación en la bandeja y usan barras diarias en Panorama. Colores, iconos y controles Tabler dentro de las plantillas del módulo.

La actualización obligatoria de Graphify regenera GRAPH_REPORT.md, graph.html, graph.json y manifest.json en graphify-out/. Mantenerla en un commit separado para facilitar la revisión.
Una tarea vertical. Pruebas en tests/test_expedientes_seguros.py, cálculo en panorama.py, ruta en views.py y plantillas del módulo expedientes_seguros. Reutilizar bandeja y consultas locales de lectura, Tabler, permisos y enlaces actuales. Documentar en docs/PLAN_EXPEDIENTES_SEGUROS.md. Sin dependencias, migraciones ni escrituras externas. Validar pytest y Chromium local aislado.
