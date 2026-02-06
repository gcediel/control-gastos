# Control de Gastos Mensuales

Aplicación web Flask para procesar y analizar movimientos financieros mensuales desde archivos Excel bancarios.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![Flask](https://img.shields.io/badge/Flask-2.3%2B-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

## 📋 Descripción

Sistema web que procesa archivos Excel exportados desde entidades bancarias (cuenta corriente y tarjeta de crédito), calcula balances acumulados diarios y genera reportes consolidados. Diseñado para análisis personal de finanzas con interfaz simple y eficiente.

### Características principales

- ✅ **Procesamiento automático** de archivos XLS/XLSX con formatos heterogéneos
- 📊 **Balances acumulados** progresivos por día y por fuente (cuenta, tarjeta, total)
- 📥 **Descarga de Excel** consolidado con todos los movimientos
- 🎨 **Interfaz web responsive** sin dependencias JavaScript externas
- 🔒 **Seguro** - Limpieza automática de archivos temporales
- ⚡ **Ligero** - Sin base de datos, procesamiento en memoria

## 🚀 Instalación Rápida

### Requisitos Previos

- AlmaLinux 9+ / RHEL 9+ / Fedora 37+
- Python 3.9+
- Apache HTTP Server con mod_proxy
- Certificado SSL configurado

### Instalación Paso a Paso

```bash
# 1. Instalar dependencias del sistema
sudo dnf install -y python3-pip python3-devel

# 2. Crear estructura de directorios
sudo mkdir -p /var/www/finanzas/templates
sudo chown apache:apache /var/www/finanzas

# 3. Clonar repositorio
cd /tmp
git clone <URL_REPOSITORIO> finanzas-app
cd finanzas-app

# 4. Copiar archivos
sudo cp app.py /var/www/finanzas/
sudo cp templates/*.html /var/www/finanzas/templates/
sudo chown -R apache:apache /var/www/finanzas

# 5. Crear entorno virtual e instalar dependencias
cd /var/www/finanzas
sudo -u apache python3 -m venv venv
sudo -u apache venv/bin/pip install --upgrade pip
sudo -u apache venv/bin/pip install flask pandas openpyxl xlrd

# 6. Configurar servicio systemd
sudo cp finanzas-flask.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable finanzas-flask
sudo systemctl start finanzas-flask

# 7. Configurar Apache
# Añadir a tu VirtualHost SSL:
```

```apache
<Location /finanzas>
    ProxyPass http://127.0.0.1:5000
    ProxyPassReverse http://127.0.0.1:5000
    ProxyPreserveHost On
    RequestHeader set X-Forwarded-Proto "https"
    RequestHeader set X-Forwarded-Port "443"
</Location>
```

```bash
# 8. Reiniciar Apache
sudo systemctl restart httpd

# 9. Verificar
systemctl status finanzas-flask
```

### Acceso

Accede a la aplicación en: `https://tudominio.com/finanzas`

## 📚 Uso

### 1. Exportar archivos desde tu banco

- **Cuenta bancaria:** Exporta movimientos del mes en formato XLS/XLSX
- **Tarjeta de crédito:** Exporta movimientos del mes en formato XLS/XLSX

### 2. Subir archivos

1. Accede a la aplicación web
2. Selecciona el archivo de tarjeta
3. Selecciona el archivo de cuenta
4. Elige mes y año
5. Haz clic en "Procesar"

### 3. Visualizar resultados

La aplicación muestra:
- Balance final del mes
- Número de movimientos por fuente
- Tabla con balances acumulados diarios (tres columnas: Cuenta, Tarjeta, Total)

### 4. Descargar Excel

Haz clic en "Descargar Excel" para obtener un archivo consolidado con todos los movimientos ordenados cronológicamente.

## 🏗️ Arquitectura

```
Usuario → Apache (HTTPS) → Flask (HTTP:5000) → Procesamiento → Excel
                  ↓
              Resultados
```

### Componentes

- **Frontend:** HTML5 + CSS (sin JavaScript)
- **Backend:** Flask (Python)
- **Procesamiento:** Pandas + openpyxl/xlrd
- **Servidor:** Apache como reverse proxy
- **Gestión de servicio:** systemd

## 📁 Estructura del Proyecto

```
finanzas/
├── app.py                      # Aplicación Flask principal
├── templates/
│   ├── index.html             # Formulario de carga
│   └── resultado.html         # Página de resultados
├── finanzas-flask.service     # Configuración systemd
├── README.md                  # Este archivo
├── DOCUMENTACION_TECNICA.md   # Documentación técnica completa
└── requirements.txt           # Dependencias Python (opcional)
```

## 🔧 Configuración

### Variables de Entorno (app.py)

```python
app.config['UPLOAD_FOLDER'] = '/tmp/finanzas_uploads'  # Carpeta temporal
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024   # Límite 10MB
```

### Puerto Flask

Por defecto usa el puerto 5000. Para cambiarlo:

1. Edita `app.py`: `app.run(host='0.0.0.0', port=NUEVO_PUERTO)`
2. Actualiza configuración Apache: `ProxyPass http://127.0.0.1:NUEVO_PUERTO`
3. Reinicia servicios

## 🛠️ Comandos Útiles

### Gestión del servicio

```bash
# Iniciar
sudo systemctl start finanzas-flask

# Detener
sudo systemctl stop finanzas-flask

# Reiniciar
sudo systemctl restart finanzas-flask

# Ver estado
systemctl status finanzas-flask

# Ver logs en tiempo real
journalctl -u finanzas-flask -f
```

### Mantenimiento

```bash
# Limpiar archivos temporales manualmente
sudo rm -rf /tmp/finanzas_uploads/*

# Backup de la aplicación
sudo tar -czf finanzas-backup-$(date +%Y%m%d).tar.gz /var/www/finanzas/

# Actualizar dependencias
sudo -u apache /var/www/finanzas/venv/bin/pip install --upgrade flask pandas openpyxl xlrd
sudo systemctl restart finanzas-flask
```

## 🐛 Solución de Problemas

### El servicio no inicia

```bash
# Ver logs
journalctl -u finanzas-flask -n 50

# Verificar puerto
ss -tlnp | grep 5000

# Verificar permisos
ls -la /var/www/finanzas/
```

### Error 502 Bad Gateway

```bash
# Verificar que Flask está corriendo
systemctl status finanzas-flask

# Verificar configuración Apache
sudo apachectl -t

# Reiniciar servicios
sudo systemctl restart finanzas-flask httpd
```

### Error procesando archivos

- Verifica que los archivos sean .xls o .xlsx válidos
- Revisa logs: `journalctl -u finanzas-flask -f`
- Comprueba que la estructura del Excel coincide con lo esperado

## 📊 Formato de Archivos Soportados

### Cuenta Bancaria
- **Formato:** XLS/XLSX
- **Fecha:** MM/DD/YYYY o DD/MM/YYYY
- **Columnas esperadas:** Fecha, Categoría, Subcategoría, Descripción, Comentario, Importe, Saldo
- **Cabecera:** Fila con texto "F. VALOR", "VALOR" o "Fecha"

### Tarjeta de Crédito
- **Formato:** XLS/XLSX
- **Fecha:** DD/MM/YYYY (detectada automáticamente)
- **Columnas esperadas:** Fecha, Descripción, Tipo, Importe
- **Datos:** Identificados por patrón de fecha válida

## 🔐 Seguridad

- ✅ Ejecución como usuario sin privilegios (apache)
- ✅ Validación de UUID en descargas
- ✅ Límite de tamaño de archivo (10MB)
- ✅ Directorio temporal privado
- ✅ Sin escalada de privilegios
- ✅ Flask no expuesto directamente (proxy inverso)
- ✅ SSL/TLS obligatorio

**Nota:** No hay autenticación implementada. El sistema asume un usuario único de confianza.

## 🚧 Limitaciones Conocidas

- Un solo proceso Flask (sin balanceo de carga)
- Sin persistencia de datos (procesamiento en memoria)
- Sin autenticación/autorización
- Formatos de Excel limitados a los documentados
- Sin caché de resultados

## 💡 Mejoras Futuras

- [ ] Autenticación de usuario
- [ ] Base de datos para histórico
- [ ] Gráficos interactivos (Chart.js)
- [ ] Categorización automática con ML
- [ ] Soporte para múltiples cuentas/tarjetas
- [ ] Exportación a PDF/CSV
- [ ] Comparativas mes a mes
- [ ] API REST

## 📖 Documentación

- **README.md** (este archivo): Guía rápida de instalación y uso
- **DOCUMENTACION_TECNICA.md**: Documentación técnica completa y detallada

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:

1. Fork el repositorio
2. Crea una rama para tu feature (`git checkout -b feature/NuevaCaracteristica`)
3. Commit tus cambios (`git commit -m 'Añadir nueva característica'`)
4. Push a la rama (`git push origin feature/NuevaCaracteristica`)
5. Abre un Pull Request

## 📝 Changelog

### v1.0.0 (Febrero 2026)
- Versión inicial
- Procesamiento de archivos Excel bancarios
- Cálculo de balances acumulados
- Interfaz web con Flask
- Descarga de Excel consolidado

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver archivo `LICENSE` para más detalles.

## 👤 Autor

**Guillermo**
- Administrador de sistemas Linux
- Especialidad: AlmaLinux, virtualización, automatización

## 🙏 Agradecimientos

- Flask Framework
- Pandas Library
- openpyxl/xlrd para manejo de Excel
- Comunidad de AlmaLinux

## 📞 Soporte

Para reportar bugs o solicitar features:
- Abre un issue en el repositorio
- Revisa la documentación técnica completa
- Consulta los logs del sistema

---

**Desarrollado con ❤️ para gestión personal de finanzas**
