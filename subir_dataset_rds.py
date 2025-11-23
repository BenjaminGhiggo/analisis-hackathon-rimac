#!/usr/bin/env python3
"""
Script para subir el dataset de sentimientos a RDS PostgreSQL
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

# Cargar variables de entorno
env_file = Path(__file__).parent / '.env'
if env_file.exists():
    load_dotenv(env_file)
else:
    load_dotenv()

print("📊 Subiendo dataset a RDS PostgreSQL")
print("=" * 80)

# Configuración de RDS desde .env
db_host = os.getenv('RDS_HOST')
db_port = os.getenv('RDS_PORT', '5432')
db_name = os.getenv('RDS_DATABASE')
db_user = os.getenv('RDS_USER')
db_password = os.getenv('RDS_PASSWORD')

if not all([db_host, db_name, db_user, db_password]):
    print("❌ Faltan variables de entorno para RDS")
    print("   Configura en .env:")
    print("   RDS_HOST=tu-instancia.xxxxx.us-east-1.rds.amazonaws.com")
    print("   RDS_PORT=5432")
    print("   RDS_DATABASE=rimqhali")
    print("   RDS_USER=admin")
    print("   RDS_PASSWORD=tu_password")
    sys.exit(1)

# Ruta del dataset
dataset_path = Path(__file__).parent / 'dataset_sentimientos_medico.csv'
if not dataset_path.exists():
    print(f"❌ No se encontró el dataset en: {dataset_path}")
    sys.exit(1)

print(f"📁 Dataset: {dataset_path}")
print(f"🗄️  Host RDS: {db_host}")
print(f"📦 Base de datos: {db_name}\n")

try:
    # Leer dataset
    print("📖 Leyendo dataset...")
    df = pd.read_csv(dataset_path)
    print(f"✅ Dataset cargado: {len(df)} filas, {len(df.columns)} columnas\n")
    
    # Conectar a RDS
    print("🔌 Conectando a RDS...")
    conn = psycopg2.connect(
        host=db_host,
        port=db_port,
        database=db_name,
        user=db_user,
        password=db_password
    )
    print("✅ Conexión exitosa\n")
    
    # Crear tabla si no existe
    print("📋 Creando tabla si no existe...")
    cursor = conn.cursor()
    
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS sentimientos_medico (
        id SERIAL PRIMARY KEY,
        texto TEXT NOT NULL,
        sentimiento VARCHAR(20) NOT NULL,
        intensidad VARCHAR(20),
        categoria VARCHAR(50),
        riesgo_medico VARCHAR(20),
        canal VARCHAR(20),
        tipo_poliza VARCHAR(50),
        edad INTEGER,
        genero VARCHAR(10),
        ciudad VARCHAR(100),
        timestamp TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    
    cursor.execute(create_table_sql)
    conn.commit()
    print("✅ Tabla creada/verificada\n")
    
    # Limpiar datos existentes (opcional)
    print("🧹 Limpiando datos existentes...")
    cursor.execute("TRUNCATE TABLE sentimientos_medico RESTART IDENTITY;")
    conn.commit()
    print("✅ Tabla limpiada\n")
    
    # Preparar datos para inserción
    print("📤 Insertando datos...")
    df_clean = df.copy()
    
    # Asegurar que las columnas existan
    required_columns = ['texto', 'sentimiento', 'intensidad', 'categoria', 
                       'riesgo_medico', 'canal', 'tipo_poliza', 'edad', 
                       'genero', 'ciudad', 'timestamp']
    
    for col in required_columns:
        if col not in df_clean.columns:
            df_clean[col] = None
    
    # Seleccionar solo las columnas necesarias
    df_clean = df_clean[required_columns]
    
    # Convertir timestamp si es necesario
    if 'timestamp' in df_clean.columns:
        df_clean['timestamp'] = pd.to_datetime(df_clean['timestamp'], errors='coerce')
    
    # Insertar datos usando execute_values para mejor rendimiento
    insert_sql = """
    INSERT INTO sentimientos_medico 
    (texto, sentimiento, intensidad, categoria, riesgo_medico, canal, 
     tipo_poliza, edad, genero, ciudad, timestamp)
    VALUES %s
    """
    
    values = [tuple(row) for row in df_clean.values]
    execute_values(cursor, insert_sql, values)
    conn.commit()
    
    print(f"✅ {len(df_clean)} filas insertadas exitosamente\n")
    
    # Verificar inserción
    cursor.execute("SELECT COUNT(*) FROM sentimientos_medico;")
    count = cursor.fetchone()[0]
    print(f"📊 Total de registros en la base de datos: {count}")
    
    # Mostrar muestra de datos
    cursor.execute("SELECT texto, sentimiento FROM sentimientos_medico LIMIT 5;")
    print("\n📝 Muestra de datos:")
    for row in cursor.fetchall():
        print(f"   - {row[0][:50]}... -> {row[1]}")
    
    cursor.close()
    conn.close()
    
    print("\n✅ Dataset subido exitosamente a RDS")
    
except FileNotFoundError:
    print(f"❌ No se encontró el archivo: {dataset_path}")
    sys.exit(1)
except psycopg2.Error as e:
    print(f"❌ Error de base de datos: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

