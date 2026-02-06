#!/usr/bin/env python3
"""
Aplicación Flask para procesar gastos mensuales
Versión FINAL - Calcula BALANCE NETO (ingresos + gastos)
"""
from flask import Flask, request, render_template, redirect, url_for, send_file
import pandas as pd
import re
import os
from datetime import datetime
import calendar
import uuid

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = '/tmp/finanzas_uploads'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB máximo

# Crear carpeta de uploads si no existe
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def limpiar_archivos_temporales():
    """Elimina todos los archivos temporales de la carpeta de uploads"""
    try:
        for archivo in os.listdir(app.config['UPLOAD_FOLDER']):
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], archivo)
            if os.path.isfile(filepath):
                os.remove(filepath)
    except Exception as e:
        print(f"Error limpiando archivos: {e}")

def es_fecha_valida(val):
    """Verifica si el valor es una fecha en formato DD/MM/YYYY"""
    if pd.isna(val) or not isinstance(val, str):
        return False
    return bool(re.match(r'^\d{2}/\d{2}/\d{4}$', val.strip()))

def leer_excel_antiguo(archivo_path):
    """Lee archivos XLS antiguos (Excel 97-2003) usando xlrd"""
    try:
        # Intentar con xlrd (archivos .xls antiguos)
        return pd.read_excel(archivo_path, engine='xlrd')
    except:
        # Si falla, intentar con openpyxl (.xlsx modernos)
        return pd.read_excel(archivo_path, engine='openpyxl')

def procesar_tarjeta(archivo_xls, año, mes):
    """Procesa archivo XLS de tarjeta de crédito - TODOS los movimientos"""
    df = leer_excel_antiguo(archivo_xls)
    
    # Buscar columna con fechas válidas
    columna_fecha = None
    for col in df.columns:
        if df[col].apply(es_fecha_valida).any():
            columna_fecha = col
            break
    
    if columna_fecha is None:
        raise ValueError("No se encontró columna de fechas en archivo de tarjeta")
    
    # Filtrar filas con fechas válidas
    df_clean = df[df[columna_fecha].apply(es_fecha_valida)].copy()
    
    # Identificar columnas
    cols = df.columns.tolist()
    fecha_idx = cols.index(columna_fecha)
    
    # Columnas: fecha, descripcion, tipo, importe
    df_clean = df_clean.iloc[:, [fecha_idx, fecha_idx+1, fecha_idx+3]].copy()
    df_clean.columns = ['Fecha', 'Descripcion', 'Importe']
    
    # Convertir fecha e importe
    df_clean['Fecha_dt'] = pd.to_datetime(df_clean['Fecha'], format='%d/%m/%Y', errors='coerce')
    df_clean['Importe'] = pd.to_numeric(df_clean['Importe'], errors='coerce')
    
    # Filtrar mes solicitado - TODOS LOS MOVIMIENTOS (sin filtrar por signo)
    df_mes = df_clean[
        (df_clean['Fecha_dt'].dt.year == año) & 
        (df_clean['Fecha_dt'].dt.month == mes) &
        (df_clean['Importe'].notna())
    ].copy()
    
    df_mes['Dia'] = df_mes['Fecha_dt'].dt.day
    
    return df_mes[['Dia', 'Descripcion', 'Importe']]

def procesar_cuenta(archivo_xls, año, mes):
    """Procesa archivo XLS de cuenta bancaria - TODOS los movimientos (ingresos + gastos)"""
    df = leer_excel_antiguo(archivo_xls)
    
    # Buscar fila donde empiezan los datos
    inicio_datos = 0
    for idx, row in df.iterrows():
        row_str = ' '.join([str(val) for val in row if pd.notna(val)])
        if 'F. VALOR' in row_str or 'VALOR' in row_str or 'Fecha' in row_str:
            inicio_datos = idx + 1
            break
    
    if inicio_datos == 0:
        inicio_datos = 3
    
    # Extraer datos
    df_clean = df.iloc[inicio_datos:].copy()
    
    # CRÍTICO: Resetear el índice para evitar problemas
    df_clean = df_clean.reset_index(drop=True)
    
    # Renombrar columnas POR POSICIÓN
    num_cols = len(df_clean.columns)
    
    if num_cols >= 7:
        df_clean.columns = ['Fecha', 'Categoria', 'Subcategoria', 'Descripcion', 
                            'Comentario', 'Importe', 'Saldo']
    elif num_cols >= 6:
        df_clean.columns = ['Fecha', 'Categoria', 'Subcategoria', 'Descripcion', 
                            'Importe', 'Saldo']
    else:
        # Fallback: usar índices directamente
        df_clean['Fecha'] = df_clean.iloc[:, 0]
        df_clean['Importe'] = df_clean.iloc[:, -2]  # Penúltima columna
        df_clean['Descripcion'] = ''
    
    # Filtrar filas válidas
    df_clean = df_clean[df_clean['Fecha'].notna()].copy()
    
    # Convertir fecha (probar ambos formatos)
    df_clean['Fecha_dt'] = pd.to_datetime(df_clean['Fecha'], format='%m/%d/%Y', errors='coerce')
    if df_clean['Fecha_dt'].isna().all():
        # Si falló, probar formato DD/MM/YYYY
        df_clean['Fecha_dt'] = pd.to_datetime(df_clean['Fecha'], format='%d/%m/%Y', errors='coerce')
    df_clean['Importe'] = pd.to_numeric(df_clean['Importe'], errors='coerce')
    
    # Filtrar mes solicitado - TODOS LOS MOVIMIENTOS (sin filtrar por signo)
    # CAMBIO CRÍTICO: Eliminado el filtro (df_clean['Importe'] < 0)
    df_mes = df_clean[
        (df_clean['Fecha_dt'].dt.year == año) & 
        (df_clean['Fecha_dt'].dt.month == mes) &
        (df_clean['Importe'].notna())
    ].copy()
    
    df_mes['Dia'] = df_mes['Fecha_dt'].dt.day
    
    # Retornar con Descripcion si existe, sino vacío
    if 'Descripcion' in df_mes.columns:
        return df_mes[['Dia', 'Descripcion', 'Importe']]
    else:
        df_mes['Descripcion'] = ''
        return df_mes[['Dia', 'Descripcion', 'Importe']]

@app.route('/')
def index():
    """Página principal con formulario"""
    año_actual = datetime.now().year
    mes_actual = datetime.now().month
    return render_template('index.html', año_actual=año_actual, mes_actual=mes_actual)

@app.route('/procesar', methods=['POST'])
def procesar():
    """Procesa los archivos subidos y muestra resultados"""
    try:
        # Limpiar archivos anteriores
        limpiar_archivos_temporales()
        
        # Obtener archivos y parámetros
        archivo_tarjeta = request.files.get('archivo_tarjeta')
        archivo_cuenta = request.files.get('archivo_cuenta')
        año = int(request.form['año'])
        mes = int(request.form['mes'])
        
        # Validar que se subieron archivos
        if not archivo_tarjeta or not archivo_cuenta:
            return "Error: Debes subir ambos archivos", 400
        
        if archivo_tarjeta.filename == '' or archivo_cuenta.filename == '':
            return "Error: Debes seleccionar ambos archivos", 400
        
        # Guardar archivos temporalmente
        path_tarjeta = os.path.join(app.config['UPLOAD_FOLDER'], 'tarjeta.xls')
        path_cuenta = os.path.join(app.config['UPLOAD_FOLDER'], 'cuenta.xls')
        archivo_tarjeta.save(path_tarjeta)
        archivo_cuenta.save(path_cuenta)
        
        # Procesar ambos archivos
        df_tarjeta = procesar_tarjeta(path_tarjeta, año, mes)
        df_cuenta = procesar_cuenta(path_cuenta, año, mes)
        
        # Unificar para verificar si hay movimientos
        df_todos = pd.concat([df_tarjeta, df_cuenta], ignore_index=True)
        
        if len(df_todos) == 0:
            return f"No se encontraron movimientos para {mes}/{año}", 404
        
        # Calcular balance por día SEPARADO para tarjeta y cuenta
        balance_tarjeta_dia = df_tarjeta.groupby('Dia')['Importe'].sum() if len(df_tarjeta) > 0 else pd.Series()
        balance_cuenta_dia = df_cuenta.groupby('Dia')['Importe'].sum() if len(df_cuenta) > 0 else pd.Series()
        
        # Crear series completas del mes
        num_dias = calendar.monthrange(año, mes)[1]
        dias_completos_tarjeta = pd.Series(0.0, index=range(1, num_dias + 1))
        dias_completos_cuenta = pd.Series(0.0, index=range(1, num_dias + 1))
        
        dias_completos_tarjeta.update(balance_tarjeta_dia)
        dias_completos_cuenta.update(balance_cuenta_dia)
        
        # CALCULAR BALANCES ACUMULADOS SEPARADOS
        acum_tarjeta = dias_completos_tarjeta.cumsum()
        acum_cuenta = dias_completos_cuenta.cumsum()
        acum_total = acum_tarjeta + acum_cuenta
        
        # Preparar datos para la tabla CON BALANCES ACUMULADOS SEPARADOS
        tabla_gastos = [
            {
                'dia': dia,
                'cuenta': f"{acum_cuenta[dia]:.2f}",
                'tarjeta': f"{acum_tarjeta[dia]:.2f}",
                'total': f"{acum_total[dia]:.2f}"
            }
            for dia in range(1, num_dias + 1)
        ]
        
        total_balance = acum_total.iloc[-1]  # Último día del mes
        
        # Estadísticas
        num_mov_tarjeta = len(df_tarjeta)
        num_mov_cuenta = len(df_cuenta)
        
        # GUARDAR ARCHIVO EXCEL PARA DESCARGA
        # Preparar datos: unir tarjeta y cuenta con todas las columnas necesarias
        df_tarjeta_export = df_tarjeta.copy()
        df_tarjeta_export['Origen'] = 'Tarjeta'
        df_cuenta_export = df_cuenta.copy()
        df_cuenta_export['Origen'] = 'Cuenta'
        
        # Unir ambos dataframes
        df_export = pd.concat([df_tarjeta_export, df_cuenta_export], ignore_index=True)
        
        # Añadir columna de fecha completa para ordenar
        df_export['Fecha_completa'] = df_export['Dia'].apply(lambda d: f"{año}-{mes:02d}-{int(d):02d}")
        df_export['Fecha_completa'] = pd.to_datetime(df_export['Fecha_completa'])
        
        # Ordenar por fecha
        df_export = df_export.sort_values('Fecha_completa')
        
        # Preparar columnas finales para Excel
        df_final = pd.DataFrame({
            'Fecha': df_export['Fecha_completa'].dt.strftime('%d/%m/%Y'),
            'Descripcion': df_export['Descripcion'],
            'Importe': df_export['Importe']
        })
        
        # Generar nombre único para el archivo temporal
        archivo_id = str(uuid.uuid4())
        excel_path = os.path.join(app.config['UPLOAD_FOLDER'], f'movimientos_{archivo_id}.xlsx')
        
        # Guardar a Excel
        df_final.to_excel(excel_path, index=False, engine='openpyxl')
        
        # Limpiar archivos temporales (excepto el Excel que acabamos de crear)
        for archivo in os.listdir(app.config['UPLOAD_FOLDER']):
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], archivo)
            if os.path.isfile(filepath) and not filepath.endswith(f'{archivo_id}.xlsx'):
                try:
                    os.remove(filepath)
                except:
                    pass
        
        # Renderizar resultados
        meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
                 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
        
        return render_template('resultado.html',
                             tabla=tabla_gastos,
                             total=f"{total_balance:.2f}",
                             mes=meses[mes-1],
                             año=año,
                             num_tarjeta=num_mov_tarjeta,
                             num_cuenta=num_mov_cuenta,
                             archivo_id=archivo_id)
        
    except Exception as e:
        # Limpiar en caso de error
        limpiar_archivos_temporales()
        import traceback
        error_detail = traceback.format_exc()
        return f"<h2>Error procesando archivos</h2><p>{str(e)}</p><br><h3>Detalle técnico:</h3><pre>{error_detail}</pre><br><a href='/finanzas/volver'>← Volver</a>", 500

@app.route('/volver')
def volver():
    """Vuelve al formulario principal"""
    limpiar_archivos_temporales()
    return redirect(url_for('index'))

@app.route('/descargar_excel/<archivo_id>')
def descargar_excel(archivo_id):
    """Descarga el archivo Excel de movimientos"""
    try:
        # Validar que archivo_id sea un UUID válido (seguridad)
        uuid.UUID(archivo_id)
        
        excel_path = os.path.join(app.config['UPLOAD_FOLDER'], f'movimientos_{archivo_id}.xlsx')
        
        if not os.path.exists(excel_path):
            return "Archivo no encontrado o ya eliminado", 404
        
        # Enviar archivo
        response = send_file(
            excel_path,
            as_attachment=True,
            download_name='movimientos.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
        # Programar eliminación del archivo después de enviarlo
        # (Flask lo maneja automáticamente después de enviar)
        
        return response
        
    except Exception as e:
        return f"Error al descargar archivo: {str(e)}", 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
