# ERP Logístico v0.4 — Web Demo

## GitHub Pages
Subir el contenido del ZIP a la raíz del repositorio existente. Settings → Pages → Deploy from a branch → main → /docs → Save. No se necesita instalar software. La demo conserva la clave LocalStorage de v0.3 y migra documentos antiguos a líneas al leerlos. Hacer una copia del estado anterior antes de actualizar si es importante; solo datos ficticios.

## Prueba funcional
1. Compras y recepción → PO: agregar varias líneas con cantidades y precios; guardar y aprobar.
2. Copy To desde la PO: seleccionar líneas y cantidades parciales; guardar GR. Repetir con saldo pendiente.
3. Copy To desde GR o elegir AP y Copy From: seleccionar líneas de varias recepciones del mismo proveedor, incluso parcialmente.
4. Cuentas por pagar: seleccionar varias facturas del mismo proveedor y aplicar importes parciales.
5. Facturación y cobranza: crear AR multilínea y aplicar cobros a una o varias facturas del mismo cliente.
6. Pulsar número de documento para ver líneas, relaciones y asiento. Consultar Trial Balance.

## Alcance y restricciones
Motor web independiente del backend anterior, cantidades enteras, USD, sin impuestos ni diferencias de precio, sin devoluciones, sin permisos ni autenticación, sin concurrencia entre navegadores. No es un sistema productivo. Los estados se derivan de cantidades/saldos y las secuencias son automáticas por tipo. Los importes se guardan en centavos. El mapa muestra relaciones navegables mediante enlaces y aristas textuales. Los módulos maestros, activos, mantenimiento y operaciones se conservan. El backend Python y esquema SQL anteriores se incluyen sin cambios y no soportan todavía las nuevas operaciones. Purchase Requests, Sales Orders, cotizaciones, notas de crédito y dimensiones quedan pendientes.

## Pruebas
`node tests/test_demo.cjs` y `node tests/test_partial.cjs` desde la raíz. GitHub Actions ejecuta ambas además de las pruebas Python anteriores.
