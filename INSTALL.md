# Guía de Instalación Detallada

## Requisitos del Sistema

### Hardware Mínimo
- CPU: 1 core
- RAM: 512 MB libres
- Disco: 500 MB libres

### Software Requerido
- AlmaLinux 9+ / RHEL 9+ / Fedora 37+ (o similar)
- Python 3.9 o superior
- Apache HTTP Server 2.4+
- Certificado SSL configurado
- Acceso root o sudo

## Instalación Paso a Paso

### Paso 1: Preparar el Sistema

```bash
# Actualizar sistema
sudo dnf update -y

# Instalar dependencias del sistema
sudo dnf install -y python3 python3-pip python3-devel httpd mod_ssl
```

### Paso 2: Verificar Módulos de Apache

```bash
# Verificar que mod_proxy esté habilitado
httpd -M | grep proxy

# Deberías ver:
# proxy_module (shared)
# proxy_http_module (shared)
```

Si no están habilitados:

```bash
# Crear archivo de configuración
sudo nano /etc/httpd/conf.modules.d/00-proxy.conf
```

Añadir:
```apache
LoadModule proxy_module modules/mod_proxy.so
LoadModule proxy_http_module modules/mod_proxy_http.so
```

```bash
# Reiniciar Apache
sudo systemctl restart httpd
```

### Paso 3: Clonar el Repositorio

```bash
cd /tmp
git clone <URL_REPOSITORIO> finanzas-app
cd finanzas-app
```

O si descargaste un ZIP:

```bash
unzip finanzas-app.zip
cd finanzas-app
```

### Paso 4: Crear Estructura de Directorios

```bash
# Crear directorios
sudo mkdir -p /var/www/finanzas/templates

# Establecer propietario
sudo chown -R apache:apache /var/www/finanzas
```

### Paso 5: Copiar Archivos de la Aplicación

```bash
# Copiar aplicación principal
sudo cp app.py /var/www/finanzas/

# Copiar templates
sudo cp templates/*.html /var/www/finanzas/templates/

# Ajustar permisos
sudo chown -R apache:apache /var/www/finanzas
sudo chmod 755 /var/www/finanzas
sudo chmod 644 /var/www/finanzas/app.py
sudo chmod 644 /var/www/finanzas/templates/*.html
```

### Paso 6: Crear Entorno Virtual Python

```bash
cd /var/www/finanzas

# Crear entorno virtual
sudo -u apache python3 -m venv venv

# Verificar creación
ls -la venv/
```

### Paso 7: Instalar Dependencias Python

```bash
# Actualizar pip
sudo -u apache /var/www/finanzas/venv/bin/pip install --upgrade pip

# Instalar dependencias desde requirements.txt
sudo -u apache /var/www/finanzas/venv/bin/pip install -r /tmp/finanzas-app/requirements.txt

# O instalar manualmente
sudo -u apache /var/www/finanzas/venv/bin/pip install flask pandas openpyxl xlrd

# Verificar instalación
sudo -u apache /var/www/finanzas/venv/bin/pip list
```

### Paso 8: Configurar Servicio systemd

```bash
# Copiar archivo de servicio
sudo cp /tmp/finanzas-app/finanzas-flask.service /etc/systemd/system/

# Verificar contenido
cat /etc/systemd/system/finanzas-flask.service

# Recargar systemd
sudo systemctl daemon-reload

# Habilitar servicio (inicio automático)
sudo systemctl enable finanzas-flask

# Iniciar servicio
sudo systemctl start finanzas-flask

# Verificar estado
systemctl status finanzas-flask
```

Deberías ver:
```
● finanzas-flask.service - Flask App - Control de Gastos Mensuales
   Loaded: loaded (/etc/systemd/system/finanzas-flask.service; enabled)
   Active: active (running) since...
```

### Paso 9: Verificar que Flask Está Corriendo

```bash
# Verificar que el puerto 5000 está en escucha
ss -tlnp | grep 5000

# Deberías ver algo como:
# LISTEN 0 128 0.0.0.0:5000 0.0.0.0:* users:(("python",pid=XXXX,fd=X))

# Probar acceso local
curl http://localhost:5000
```

### Paso 10: Configurar Apache Reverse Proxy

#### Opción A: Añadir a VirtualHost SSL Existente

```bash
# Editar tu archivo de VirtualHost SSL (normalmente en /etc/httpd/conf.d/)
sudo nano /etc/httpd/conf.d/ssl.conf
```

Buscar tu bloque `<VirtualHost *:443>` y añadir DENTRO:

```apache
<Location /finanzas>
    ProxyPass http://127.0.0.1:5000
    ProxyPassReverse http://127.0.0.1:5000
    ProxyPreserveHost On
    RequestHeader set X-Forwarded-Proto "https"
    RequestHeader set X-Forwarded-Port "443"
</Location>
```

#### Opción B: Crear Archivo de Configuración Separado

```bash
sudo nano /etc/httpd/conf.d/finanzas-proxy.conf
```

Contenido:

```apache
<IfModule mod_proxy.c>
    <Location /finanzas>
        ProxyPass http://127.0.0.1:5000
        ProxyPassReverse http://127.0.0.1:5000
        ProxyPreserveHost On
        RequestHeader set X-Forwarded-Proto "https"
        RequestHeader set X-Forwarded-Port "443"
    </Location>
</IfModule>
```

### Paso 11: Verificar Configuración de Apache

```bash
# Verificar sintaxis
sudo apachectl configtest

# Deberías ver: Syntax OK
```

Si hay errores, revisa la configuración antes de continuar.

### Paso 12: Configurar SELinux (si está activo)

```bash
# Verificar estado de SELinux
getenforce

# Si es "Enforcing", configurar contextos
sudo semanage fcontext -a -t httpd_sys_content_t "/var/www/finanzas(/.*)?"
sudo restorecon -Rv /var/www/finanzas

# Permitir que Apache haga conexiones de red
sudo setsebool -P httpd_can_network_connect 1
```

### Paso 13: Configurar Firewall (si está activo)

```bash
# Verificar firewalld
sudo systemctl status firewalld

# Si está activo, permitir HTTP/HTTPS
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

### Paso 14: Reiniciar Apache

```bash
sudo systemctl restart httpd

# Verificar estado
systemctl status httpd
```

### Paso 15: Verificar Logs

```bash
# Ver logs de Flask
journalctl -u finanzas-flask -f

# En otra terminal, ver logs de Apache
tail -f /var/log/httpd/error_log
```

Mantén estos comandos corriendo mientras pruebas.

### Paso 16: Probar la Aplicación

1. Abre tu navegador
2. Navega a: `https://tudominio.com/finanzas`
3. Deberías ver el formulario de carga

Si hay problemas, revisa los logs (Paso 15).

## Verificaciones Post-Instalación

### Test 1: Servicio Flask

```bash
systemctl status finanzas-flask
# Debe estar: active (running)

ss -tlnp | grep 5000
# Debe mostrar Python escuchando en 5000
```

### Test 2: Apache Proxy

```bash
curl -I https://tudominio.com/finanzas
# Debe devolver: HTTP/1.1 200 OK
```

### Test 3: Procesamiento

1. Prepara dos archivos Excel de prueba
2. Súbelos en la aplicación
3. Verifica que procesa correctamente
4. Descarga el Excel generado

## Solución de Problemas Comunes

### Error: "Connection refused" en Apache

**Problema:** Apache no puede conectar con Flask

**Solución:**
```bash
# Verificar que Flask está corriendo
systemctl status finanzas-flask

# Verificar puerto
ss -tlnp | grep 5000

# Verificar SELinux
sudo setsebool -P httpd_can_network_connect 1
```

### Error: "Permission denied"

**Problema:** Permisos incorrectos

**Solución:**
```bash
sudo chown -R apache:apache /var/www/finanzas
sudo chmod 755 /var/www/finanzas
sudo restorecon -Rv /var/www/finanzas
```

### Error: "Module not found"

**Problema:** Dependencias Python no instaladas

**Solución:**
```bash
sudo -u apache /var/www/finanzas/venv/bin/pip install flask pandas openpyxl xlrd
sudo systemctl restart finanzas-flask
```

### Error 502 Bad Gateway

**Problema:** Flask no está respondiendo

**Solución:**
```bash
# Ver logs
journalctl -u finanzas-flask -n 50

# Reiniciar servicio
sudo systemctl restart finanzas-flask

# Verificar puerto
ss -tlnp | grep 5000
```

## Desinstalación

Si necesitas desinstalar completamente:

```bash
# 1. Detener y deshabilitar servicio
sudo systemctl stop finanzas-flask
sudo systemctl disable finanzas-flask

# 2. Eliminar archivos
sudo rm -rf /var/www/finanzas
sudo rm /etc/systemd/system/finanzas-flask.service

# 3. Eliminar configuración Apache
sudo rm /etc/httpd/conf.d/finanzas-proxy.conf
# O eliminar manualmente el bloque <Location> de tu VirtualHost SSL

# 4. Recargar systemd
sudo systemctl daemon-reload

# 5. Reiniciar Apache
sudo systemctl restart httpd

# 6. Limpiar archivos temporales
sudo rm -rf /tmp/finanzas_uploads
```

## Actualización

Para actualizar a una nueva versión:

```bash
# 1. Detener servicio
sudo systemctl stop finanzas-flask

# 2. Backup de archivos actuales
sudo tar -czf /root/finanzas-backup-$(date +%Y%m%d).tar.gz /var/www/finanzas

# 3. Actualizar archivos
cd /tmp
git pull  # Si usas git
# O descargar nueva versión

# 4. Copiar nuevos archivos
sudo cp app.py /var/www/finanzas/
sudo cp templates/*.html /var/www/finanzas/templates/

# 5. Actualizar dependencias si es necesario
sudo -u apache /var/www/finanzas/venv/bin/pip install --upgrade -r requirements.txt

# 6. Ajustar permisos
sudo chown -R apache:apache /var/www/finanzas

# 7. Reiniciar servicio
sudo systemctl start finanzas-flask

# 8. Verificar
systemctl status finanzas-flask
```

## Soporte

Si encuentras problemas durante la instalación:

1. Revisa los logs: `journalctl -u finanzas-flask -f`
2. Revisa logs de Apache: `tail -f /var/log/httpd/error_log`
3. Consulta la documentación técnica completa
4. Abre un issue en el repositorio

---

**¿Instalación exitosa?** ¡Ahora puedes empezar a procesar tus gastos mensuales!
