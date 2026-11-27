# ERP Logístico v0.2 — GitHub Pages

## Probar enteramente en navegador
1. Crear un repositorio GitHub y subir todos los archivos de esta carpeta (no el ZIP).
2. Settings → Pages → Build and deployment → Deploy from a branch → main → /docs → Save.
3. Abrir la dirección publicada que muestra Pages. No se necesita instalar software ni configurar una base de datos para esta demo.

La interfaz usa datos ficticios y localStorage por navegador. No es una base de datos compartida, no tiene autenticación real y no debe contener datos empresariales. El botón Restaurar demo elimina los cambios locales. El backend Python y el esquema SQL de v0.1 se conservan separados y no son ejecutados por Pages.

Prueba sugerida: en Compras / Ventas / Pagos, aprobar PO-002; crear GR-002 (GR, P001, 1200 USD, base PO-002); crear AP-002 (AP, P001, 1200 USD, base GR-002); crear PAY-002 (PAY, P001, 1200 USD, base AP-002). Consultar Inventario y Balance de comprobación. Usar números únicos y montos completos.

Pruebas de código: `node tests/test_demo.cjs` desde la raíz. La interfaz visual aún requiere validación en navegador. Para producción se requiere hosting backend, PostgreSQL, autenticación, permisos y controles adicionales.

---

## Documentación original del backend v0.1
# ERP Logístico — MVP 0.1

Prototipo independiente inspirado en la integración documental de SAP Business One. No es SAP ni usa sus componentes propietarios. Frontend HTML/CSS/JS, API FastAPI, SQLAlchemy Core y base relacional PostgreSQL 16 o SQLite local. Monolito modular inicial por dominios funcionales, una sola empresa y USD. No publicar en internet: no incluye autenticación ni autorización.

## Arranque recomendado (Windows / Docker Desktop)

Desde la carpeta raíz, abrir PowerShell:

```powershell
docker compose up --build
```

Abrir http://localhost:8000 y http://localhost:8000/docs para Swagger. Los datos quedan en el volumen `erp_data`. `docker compose down` detiene sin borrar; `docker compose down -v` elimina los datos.

## Alternativa sin Docker (Python 3.11+)

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

En Linux/macOS usar `python3 -m venv .venv` y `.venv/bin/python` en los siguientes comandos. SQLite genera `erp.db` automáticamente. No abrir index.html directamente. No requiere cuenta ChatGPT.

## GitHub

Crear repositorio privado vacío, descomprimir, subir el contenido completo de la carpeta (incluyendo .github y .gitignore). Alternativamente:

```bash
git init
git add .
git commit -m "ERP MVP inicial"
git branch -M main
git remote add origin https://github.com/TU-USUARIO/erp-logistico.git
git push -u origin main
```

GitHub Actions ejecuta pruebas de integración SQLite al subir cambios. GitHub Pages no ejecuta Python ni PostgreSQL; para acceso compartido se necesita un servidor de aplicaciones y base de datos, además de seguridad antes de habilitar acceso remoto.

## Prueba de punta a punta

En Compras / Ventas / Pagos, crear los documentos siguientes (fecha actual, importe USD 100 cada uno). Dejar campos no aplicables vacíos.

| Número | Tipo | Socio | Base | Artículo / almacén / cantidad |
|---|---|---|---|---|
| PO1 | PO | P001 | — | REP001 / MAIN / 2 |
| GR1 | GR | P001 | PO1 | Se hereda de PO1 |
| AP1 | AP | P001 | GR1 | — |
| PAY1 | PAY | P001 | AP1 | — |
| AR1 | AR | C001 | — | — |
| COL1 | COLLECT | C001 | AR1 | — |

Aprobar PO1 con el botón antes de registrar GR1. El libro diario debe mostrar cinco asientos balanceados. Inventario: dos unidades por $100. Clientes, proveedores y recepciones pendientes: saldo cero. Los ingresos serán $100; el resultado $100 porque la compra se capitaliza y aún no hay consumo. Banco neto cero. No representa un cierre real.

## Arquitectura y controles

- `app/schema.sql`: tablas, referencias e índices. Montos en centavos enteros, fechas ISO. Datos maestros demo al iniciar.
- `app/main.py`: validaciones, API, transacciones atómicas, contabilización y reportes.
- `app/static/index.html`: interfaz web y dashboard.
- `tests/test_flow.py`: flujo compras, ventas, rechazo duplicado, integridad referencial y balance de comprobación.
- `compose.yaml`: PostgreSQL persistente y aplicación. La conexión se configura mediante DATABASE_URL.

## Límites y próximos pasos

No usar datos reales. No hay usuarios, roles, auditoría de usuario, cierre de períodos, multiempresa, impuestos, multimoneda, asientos complejos, documentos multilínea, recepciones/pagos parciales, devoluciones, conciliación bancaria, consumo de inventario, depreciación, ni mantenimiento preventivo. Aprobación simple sin segregación de funciones. AP/AR se controlan mediante estado de documento; no hay aging ni vencimientos. Las órdenes de trabajo y operaciones son registros básicos sin integración contable. No incluye migraciones de esquema. Las cuentas de contabilización son fijas en el código. La prueba automatizada usa SQLite; PostgreSQL/Docker e interfaz en navegador requieren validación adicional. No es un ERP listo para producción.
