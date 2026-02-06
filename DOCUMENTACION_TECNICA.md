# Documentación Técnica - Sistema de Control de Gastos Mensuales

## 1. Información General del Proyecto

### 1.1 Descripción
Aplicación web desarrollada en Flask para el procesamiento y análisis de movimientos financieros mensuales procedentes de archivos Excel exportados desde entidades bancarias. La aplicación permite visualizar balances acumulados progresivos por día, separados por fuente (cuenta corriente y tarjeta de crédito), y descargar un archivo Excel consolidado con todos los movimientos del período.

### 1.2 Objetivos
- Procesar automáticamente archivos Excel con formatos heterogéneos de bancos y tarjetas
- Calcular balances acumulados diarios por fuente (cuenta, tarjeta, total)
- Generar archivos Excel consolidados para análisis posterior
- Proporcionar interfaz web simple y eficiente

### 1.3 Alcance
- Procesamiento de dos fuentes de datos: cuenta bancaria y tarjeta de crédito
- Cálculo de balances acumulados progresivos (día a día)
- Generación de reportes mensuales
- Descarga de datos procesados en formato Excel

---

## 2. Arquitectura del Sistema

### 2.1 Stack Tecnológico

| Componente | Tecnología | Versión |
|------------|------------|---------|
| Sistema Operativo | AlmaLinux | 9.4 (Seafoam Ocelot) |
| Lenguaje | Python | 3.9.18 |
| Framework Web | Flask | Latest |
| Servidor Web | Apache HTTP Server | 2.4.x |
| Procesamiento de Datos | Pandas | Latest |
| Manejo de Excel | openpyxl, xlrd | Latest |

### 2.2 Arquitectura de Despliegue

```
┌─────────────────────────────────────────────────────────────┐
│                      Internet/Browser                        │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTPS (443)
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   Apache HTTP Server                         │
│              (Reverse Proxy + SSL/TLS)                       │
│                                                               │
│  Location: /finanzas                                         │
│  ProxyPass → http://127.0.0.1:5000                          │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP (localhost:5000)
                         ▼
┌─────────────────────────────────────────────────────────────┐
│               Aplicación Flask (Python)                      │
│           Servicio systemd: finanzas-flask                  │
│                                                               │
│  - Procesamiento de archivos Excel                           │
│  - Cálculo de balances acumulados                           │
│  - Generación de reportes                                    │
│  - Gestión de archivos temporales                           │
└─────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Sistema de Archivos                             │
│                                                               │
│  /var/www/finanzas/         - Aplicación                     │
│  /tmp/finanzas_uploads/     - Archivos temporales           │
└─────────────────────────────────────────────────────────────┘
```

### 2.3 Estructura de Directorios

```
/var/www/finanzas/
├── app.py                      # Aplicación Flask principal
├── templates/
│   ├── index.html             # Formulario de carga de archivos
│   └── resultado.html         # Página de resultados
├── venv/                      # Entorno virtual Python
│   ├── bin/
│   ├── lib/
│   └── ...
└── __pycache__/               # Cache de Python (auto-generado)

/tmp/finanzas_uploads/          # Archivos temporales (auto-limpieza)

/etc/systemd/system/
└── finanzas-flask.service     # Configuración del servicio

/etc/httpd/conf.d/
└── (configuración proxy en VirtualHost SSL existente)
```

---

## 3. Componentes del Sistema

### 3.1 Aplicación Flask (app.py)

#### 3.1.1 Funciones Principales

**`limpiar_archivos_temporales()`**
- Elimina archivos temporales de `/tmp/finanzas_uploads/`
- Se ejecuta al inicio y fin de cada procesamiento
- Manejo de errores para evitar interrupciones

**`es_fecha_valida(val)`**
- Valida formato de fecha DD/MM/YYYY mediante regex
- Utilizada para identificar filas con datos en archivo de tarjeta

**`leer_excel_antiguo(archivo_path)`**
- Lee archivos XLS (formato antiguo Excel 97-2003)
- Intenta primero con xlrd, luego con openpyxl como fallback
- Maneja tanto archivos .xls como .xlsx

**`procesar_tarjeta(archivo_xls, año, mes)`**
- Procesa archivo Excel de tarjeta de crédito
- Busca dinámicamente la columna con fechas válidas
- Extrae: fecha, descripción, importe
- Filtra movimientos del mes solicitado
- Retorna: DataFrame con columnas [Dia, Descripcion, Importe]

**`procesar_cuenta(archivo_xls, año, mes)`**
- Procesa archivo Excel de cuenta bancaria
- Detecta fila de inicio de datos buscando "F. VALOR" o "VALOR"
- Resetea índice para evitar KeyError en renombrado de columnas
- Valida número de columnas (maneja 7, 6 o menos columnas)
- Prueba múltiples formatos de fecha (MM/DD/YYYY, DD/MM/YYYY)
- Retorna: DataFrame con columnas [Dia, Descripcion, Importe]

#### 3.1.2 Rutas (Endpoints)

**`GET /`**
- Renderiza formulario de carga de archivos
- Template: index.html
- Variables: año_actual, mes_actual

**`POST /procesar`**
- Procesa archivos subidos
- Validaciones:
  - Archivos presentes y no vacíos
  - Formato de año y mes válidos
- Flujo de procesamiento:
  1. Limpia archivos temporales previos
  2. Guarda archivos subidos en `/tmp/finanzas_uploads/`
  3. Procesa ambos archivos (tarjeta y cuenta)
  4. Calcula balances acumulados separados por fuente
  5. Genera archivo Excel consolidado con UUID único
  6. Renderiza página de resultados
- Manejo de errores: captura excepciones y muestra traceback

**`GET /volver`**
- Limpia archivos temporales
- Redirige a formulario principal

**`GET /descargar_excel/<archivo_id>`**
- Descarga archivo Excel generado
- Validación de UUID para seguridad
- Envía archivo con nombre: movimientos.xlsx
- MIME type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet

#### 3.1.3 Configuración

```python
app.config['UPLOAD_FOLDER'] = '/tmp/finanzas_uploads'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB máximo
app.run(host='0.0.0.0', port=5000, debug=True)
```

### 3.2 Lógica de Procesamiento de Datos

#### 3.2.1 Algoritmo de Cálculo de Balances Acumulados

```python
# 1. Agrupar movimientos por día (separado por fuente)
balance_tarjeta_dia = df_tarjeta.groupby('Dia')['Importe'].sum()
balance_cuenta_dia = df_cuenta.groupby('Dia')['Importe'].sum()

# 2. Crear series completas del mes (rellenar días sin movimientos con 0)
num_dias = calendar.monthrange(año, mes)[1]
dias_completos_tarjeta = pd.Series(0.0, index=range(1, num_dias + 1))
dias_completos_cuenta = pd.Series(0.0, index=range(1, num_dias + 1))

# 3. Actualizar con valores reales
dias_completos_tarjeta.update(balance_tarjeta_dia)
dias_completos_cuenta.update(balance_cuenta_dia)

# 4. Calcular acumulados progresivos
acum_tarjeta = dias_completos_tarjeta.cumsum()
acum_cuenta = dias_completos_cuenta.cumsum()
acum_total = acum_tarjeta + acum_cuenta
```

#### 3.2.2 Formato de Datos de Entrada

**Archivo de Cuenta Bancaria:**
- Formato: XLS (Excel 97-2003) o XLSX
- Estructura:
  - Filas iniciales: metadatos (nombre cuenta, número, etc.)
  - Fila de cabecera: contiene "F. VALOR", "VALOR" o "Fecha"
  - Datos desde fila siguiente
  - Columnas esperadas: Fecha, Categoría, Subcategoría, Descripción, Comentario, Importe, Saldo
  - Formato de fecha: MM/DD/YYYY o DD/MM/YYYY
  - Importe: numérico (positivos = ingresos, negativos = gastos)

**Archivo de Tarjeta de Crédito:**
- Formato: XLS (Excel 97-2003) o XLSX
- Estructura:
  - Filas iniciales: metadatos (titular, número tarjeta, etc.)
  - Datos dispersos en el archivo
  - Identificación de datos: columna con fechas en formato DD/MM/YYYY
  - Columnas: Fecha, Descripción, Tipo, Importe
  - Importe: numérico (generalmente todos negativos)

#### 3.2.3 Formato de Datos de Salida

**Tabla Web (resultado.html):**
```
┌─────┬───────────┬───────────┬───────────┐
│ Día │ Cuenta(€) │ Tarjeta(€)│ Total(€)  │
├─────┼───────────┼───────────┼───────────┤
│  1  │   123.45  │   -56.78  │   66.67   │
│  2  │   156.78  │  -100.00  │   56.78   │
│ ... │    ...    │    ...    │    ...    │
│ 31  │  1234.56  │  -567.89  │  666.67   │
└─────┴───────────┴───────────┴───────────┘
```
*Valores acumulados progresivos desde día 1*

**Archivo Excel descargable:**
- Nombre: movimientos.xlsx
- Columnas: Fecha, Descripcion, Importe
- Filas: todos los movimientos ordenados cronológicamente
- Incluye origen (Tarjeta/Cuenta) internamente

### 3.3 Templates HTML

#### 3.3.1 index.html
- Formulario con dos campos de tipo file
- Selectores de mes y año
- Validación HTML5 (required)
- Diseño responsive
- CSS incluido (sin dependencias externas)

#### 3.3.2 resultado.html
- Tres cajas de estadísticas: Balance Final, Movimientos Tarjeta, Movimientos Cuenta
- Tabla con cuatro columnas: Día, Cuenta, Tarjeta, Total
- Código de color: rojo (negativo), gris (cero)
- Botones: Descargar Excel, Procesar otro mes
- Diseño responsive
- CSS incluido (sin dependencias externas)

---

## 4. Configuración del Servicio

### 4.1 Servicio Systemd (finanzas-flask.service)

```ini
[Unit]
Description=Flask App - Control de Gastos Mensuales
After=network.target

[Service]
Type=simple
User=apache
Group=apache
WorkingDirectory=/var/www/finanzas
Environment="PATH=/var/www/finanzas/venv/bin:/usr/local/bin:/usr/bin"
Environment="FLASK_APP=app.py"
ExecStart=/var/www/finanzas/venv/bin/python /var/www/finanzas/app.py

# Reinicio automático si falla
Restart=always
RestartSec=3

# Límites de seguridad
NoNewPrivileges=true
PrivateTmp=true

# Logs
StandardOutput=journal
StandardError=journal
SyslogIdentifier=finanzas-flask

[Install]
WantedBy=multi-user.target
```

**Características:**
- Usuario: apache (sin privilegios elevados)
- Reinicio automático en caso de fallo
- Logs integrados con journald
- Directorio temporal privado por seguridad

### 4.2 Configuración Apache Reverse Proxy

Añadir dentro del VirtualHost SSL existente:

```apache
<Location /finanzas>
    ProxyPass http://127.0.0.1:5000
    ProxyPassReverse http://127.0.0.1:5000
    ProxyPreserveHost On
    RequestHeader set X-Forwarded-Proto "https"
    RequestHeader set X-Forwarded-Port "443"
</Location>
```

**Características:**
- Proxy inverso a localhost:5000
- Preservación del host original
- Headers de SSL/TLS para Flask
- Sin exposición directa de Flask al exterior

---

## 5. Dependencias

### 5.1 Dependencias Python

```
Flask>=2.3.0
pandas>=2.0.0
openpyxl>=3.1.0
xlrd>=2.0.1
```

**Instalación:**
```bash
/var/www/finanzas/venv/bin/pip install flask pandas openpyxl xlrd
```

### 5.2 Dependencias del Sistema

- Python 3.9+
- Apache HTTP Server con mod_proxy y mod_proxy_http
- Certificado SSL (Let's Encrypt u otro)

---

## 6. Procedimientos de Operación

### 6.1 Inicio del Servicio

```bash
sudo systemctl start finanzas-flask
```

### 6.2 Detención del Servicio

```bash
sudo systemctl stop finanzas-flask
```

### 6.3 Reinicio del Servicio

```bash
sudo systemctl restart finanzas-flask
```

### 6.4 Ver Estado del Servicio

```bash
systemctl status finanzas-flask
```

### 6.5 Ver Logs en Tiempo Real

```bash
journalctl -u finanzas-flask -f
```

### 6.6 Ver Logs de Apache

```bash
tail -f /var/log/httpd/error_log
tail -f /var/log/httpd/access_log
```

---

## 7. Mantenimiento

### 7.1 Actualización de Código

```bash
# 1. Detener servicio
sudo systemctl stop finanzas-flask

# 2. Actualizar archivos
sudo cp nuevo_app.py /var/www/finanzas/app.py
sudo cp nuevos_templates/* /var/www/finanzas/templates/

# 3. Ajustar permisos
sudo chown -R apache:apache /var/www/finanzas

# 4. Reiniciar servicio
sudo systemctl start finanzas-flask
```

### 7.2 Actualización de Dependencias

```bash
sudo -u apache /var/www/finanzas/venv/bin/pip install --upgrade flask pandas openpyxl xlrd
sudo systemctl restart finanzas-flask
```

### 7.3 Limpieza de Archivos Temporales

Los archivos temporales se limpian automáticamente por la aplicación, pero en caso necesario:

```bash
sudo rm -rf /tmp/finanzas_uploads/*
```

### 7.4 Backup

```bash
# Backup completo de la aplicación
sudo tar -czf finanzas-backup-$(date +%Y%m%d).tar.gz /var/www/finanzas/

# Backup solo del código (sin venv)
sudo tar --exclude='venv' --exclude='__pycache__' \
  -czf finanzas-code-backup-$(date +%Y%m%d).tar.gz /var/www/finanzas/
```

---

## 8. Seguridad

### 8.1 Medidas Implementadas

- **Ejecución como usuario sin privilegios:** Usuario apache
- **Validación de UUID:** En descarga de archivos
- **Límite de tamaño:** 10MB máximo por archivo
- **Directorio temporal privado:** PrivateTmp=true en systemd
- **Sin escalada de privilegios:** NoNewPrivileges=true
- **Proxy inverso:** Flask no expuesto directamente
- **SSL/TLS:** Todo el tráfico cifrado mediante Apache

### 8.2 Consideraciones de Seguridad

- Los archivos subidos contienen datos financieros sensibles
- Archivos temporales se eliminan automáticamente tras procesamiento
- No hay autenticación implementada (considerar añadir si múltiples usuarios)
- El sistema asume un usuario único de confianza

### 8.3 Recomendaciones Adicionales

1. Implementar autenticación si se abre a más usuarios
2. Considerar logging de actividad de usuario
3. Implementar rate limiting en Apache
4. Configurar firewall para permitir solo puerto 443
5. Monitorizar logs regularmente

---

## 9. Solución de Problemas

### 9.1 El servicio no inicia

**Diagnóstico:**
```bash
systemctl status finanzas-flask
journalctl -u finanzas-flask -n 50
```

**Causas comunes:**
- Puerto 5000 ocupado por otro proceso
- Permisos incorrectos en `/var/www/finanzas`
- Entorno virtual corrupto
- Dependencias faltantes

**Solución:**
```bash
# Verificar puerto
ss -tlnp | grep 5000

# Verificar permisos
ls -la /var/www/finanzas/

# Reinstalar dependencias
sudo -u apache /var/www/finanzas/venv/bin/pip install --upgrade flask pandas openpyxl xlrd
```

### 9.2 Error 502 Bad Gateway

**Causas:**
- Servicio Flask no está corriendo
- Puerto incorrecto en configuración Apache
- Firewall bloqueando localhost:5000

**Solución:**
```bash
# Verificar servicio
systemctl status finanzas-flask

# Verificar configuración Apache
sudo apachectl -t

# Reiniciar ambos servicios
sudo systemctl restart finanzas-flask
sudo systemctl restart httpd
```

### 9.3 Error al procesar archivos

**Diagnóstico:**
```bash
journalctl -u finanzas-flask -f
```

**Causas comunes:**
- Formato de Excel no reconocido
- Estructura de datos diferente a la esperada
- Columnas faltantes o mal nombradas

**Solución:**
- Verificar que los archivos sean .xls o .xlsx válidos
- Revisar logs para ver el error específico
- Validar estructura del archivo manualmente

### 9.4 Archivos temporales no se eliminan

**Solución manual:**
```bash
sudo rm -rf /tmp/finanzas_uploads/*
```

**Verificar función de limpieza en código:**
- La función `limpiar_archivos_temporales()` debe ejecutarse correctamente
- Verificar permisos del directorio

---

## 10. Métricas y Monitorización

### 10.1 Métricas Clave

- **Disponibilidad del servicio:** uptime de finanzas-flask
- **Tiempo de respuesta:** tiempo de procesamiento de archivos
- **Uso de disco:** `/tmp/finanzas_uploads/`
- **Logs de errores:** journalctl para finanzas-flask

### 10.2 Comandos de Monitorización

```bash
# Uptime del servicio
systemctl status finanzas-flask | grep Active

# Uso de disco en /tmp
du -sh /tmp/finanzas_uploads/

# Errores recientes
journalctl -u finanzas-flask -p err -n 20

# Peticiones procesadas (Apache)
grep '/finanzas' /var/log/httpd/access_log | wc -l
```

---

## 11. Escalabilidad y Mejoras Futuras

### 11.1 Limitaciones Actuales

- Un solo proceso Flask (sin balanceo de carga)
- Sin base de datos (procesamiento en memoria)
- Sin caché de resultados
- Sin autenticación/autorización

### 11.2 Mejoras Propuestas

1. **Autenticación:** Implementar login de usuario
2. **Histórico:** Base de datos para almacenar resultados procesados
3. **Gráficos:** Añadir visualizaciones con Chart.js o similar
4. **API REST:** Endpoints para integración con otras aplicaciones
5. **Categorización automática:** ML para categorizar gastos
6. **Múltiples cuentas:** Soporte para más de una cuenta/tarjeta
7. **Exportación múltiple:** PDF, CSV además de Excel
8. **Comparativas:** Comparar meses/años anteriores

---

## 12. Referencias

### 12.1 Documentación Externa

- Flask: https://flask.palletsprojects.com/
- Pandas: https://pandas.pydata.org/docs/
- openpyxl: https://openpyxl.readthedocs.io/
- Apache mod_proxy: https://httpd.apache.org/docs/2.4/mod/mod_proxy.html
- systemd: https://www.freedesktop.org/software/systemd/man/systemd.service.html

### 12.2 Logs del Proyecto

- Logs del sistema: `journalctl -u finanzas-flask`
- Logs de Apache: `/var/log/httpd/error_log`, `/var/log/httpd/access_log`

---

**Documento creado:** Febrero 2026  
**Última actualización:** Febrero 2026  
**Versión:** 1.0
