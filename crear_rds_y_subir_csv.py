#!/usr/bin/env python3
"""
Script para crear instancia RDS PostgreSQL y subir dataset CSV
"""

import os
import sys
import time
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
import boto3
from botocore.exceptions import ClientError

# Cargar variables de entorno
env_file = Path(__file__).parent / '.env'
if env_file.exists():
    load_dotenv(env_file)
else:
    load_dotenv()

# Configuración RDS
DB_INSTANCE_IDENTIFIER = 'rimqhali-db'
DB_NAME = 'rimqhali'
DB_USERNAME = 'rimqhali_admin'
DB_PASSWORD = os.getenv('RDS_PASSWORD', 'Rimqhali2025!')  # Cambiar por una contraseña segura
DB_INSTANCE_CLASS = 'db.t3.micro'  # Elegible para free tier
ALLOCATED_STORAGE = 20  # GB mínimo
ENGINE = 'postgres'
ENGINE_VERSION = '14'  # Usará la última versión minor de PostgreSQL 14
PORT = 5432

# Archivo CSV
CSV_FILE = 'dataset_sentimientos_medico.csv'

def verificar_credenciales_aws():
    """Verifica que las credenciales AWS estén configuradas"""
    try:
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        print(f"✅ Credenciales AWS válidas")
        print(f"   Account ID: {identity.get('Account')}")
        print(f"   User ARN: {identity.get('Arn')}\n")
        return True
    except Exception as e:
        print(f"❌ Error con credenciales AWS: {e}")
        return False

def crear_instancia_rds():
    """Crea una instancia RDS PostgreSQL"""
    print("📦 Creando instancia RDS PostgreSQL...")
    print(f"   Identificador: {DB_INSTANCE_IDENTIFIER}")
    print(f"   Base de datos: {DB_NAME}")
    print(f"   Usuario: {DB_USERNAME}")
    print(f"   Tipo de instancia: {DB_INSTANCE_CLASS}")
    print(f"   Almacenamiento: {ALLOCATED_STORAGE} GB\n")

    rds = boto3.client('rds')

    try:
        # Verificar si ya existe
        try:
            response = rds.describe_db_instances(DBInstanceIdentifier=DB_INSTANCE_IDENTIFIER)
            print(f"⚠️  La instancia '{DB_INSTANCE_IDENTIFIER}' ya existe.")
            instance = response['DBInstances'][0]
            status = instance['DBInstanceStatus']
            print(f"   Estado: {status}")

            if status == 'available':
                endpoint = instance['Endpoint']['Address']
                print(f"   Endpoint: {endpoint}")
                return endpoint
            else:
                print(f"   Esperando a que esté disponible...")
                return esperar_disponibilidad(rds)
        except rds.exceptions.DBInstanceNotFoundFault:
            pass  # No existe, se creará

        # Crear instancia RDS
        response = rds.create_db_instance(
            DBInstanceIdentifier=DB_INSTANCE_IDENTIFIER,
            DBName=DB_NAME,
            DBInstanceClass=DB_INSTANCE_CLASS,
            Engine=ENGINE,
            EngineVersion=ENGINE_VERSION,
            MasterUsername=DB_USERNAME,
            MasterUserPassword=DB_PASSWORD,
            AllocatedStorage=ALLOCATED_STORAGE,
            Port=PORT,
            PubliclyAccessible=True,  # Para poder conectarse desde fuera
            BackupRetentionPeriod=0,  # Sin backups automáticos (para dev)
            StorageType='gp2'
        )

        print(f"✅ Instancia RDS creada exitosamente")
        print(f"   Estado inicial: {response['DBInstance']['DBInstanceStatus']}")
        print(f"\n⏳ Esperando a que la instancia esté disponible (esto puede tomar 5-10 minutos)...\n")

        return esperar_disponibilidad(rds)

    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'DBInstanceAlreadyExists':
            print(f"⚠️  La instancia ya existe, obteniendo información...")
            return esperar_disponibilidad(rds)
        else:
            print(f"❌ Error al crear instancia RDS: {e}")
            return None

def esperar_disponibilidad(rds_client):
    """Espera a que la instancia RDS esté disponible"""
    max_intentos = 60  # 30 minutos máximo (30s por intento)
    intento = 0

    while intento < max_intentos:
        try:
            response = rds_client.describe_db_instances(
                DBInstanceIdentifier=DB_INSTANCE_IDENTIFIER
            )
            instance = response['DBInstances'][0]
            status = instance['DBInstanceStatus']

            print(f"   [{intento + 1}/{max_intentos}] Estado: {status}")

            if status == 'available':
                endpoint = instance['Endpoint']['Address']
                print(f"\n✅ Instancia disponible!")
                print(f"   Endpoint: {endpoint}")
                print(f"   Puerto: {instance['Endpoint']['Port']}")
                return endpoint

            time.sleep(30)  # Esperar 30 segundos
            intento += 1

        except Exception as e:
            print(f"❌ Error verificando estado: {e}")
            return None

    print("❌ Timeout esperando disponibilidad de RDS")
    return None

def actualizar_env_con_rds(endpoint):
    """Actualiza el archivo .env con las credenciales de RDS"""
    env_path = Path(__file__).parent / '.env'

    # Leer contenido actual
    with open(env_path, 'r') as f:
        lines = f.readlines()

    # Buscar y actualizar o agregar variables RDS
    rds_vars = {
        'RDS_HOST': endpoint,
        'RDS_PORT': str(PORT),
        'RDS_DATABASE': DB_NAME,
        'RDS_USER': DB_USERNAME,
        'RDS_PASSWORD': DB_PASSWORD
    }

    # Crear diccionario de líneas existentes
    existing_vars = {}
    for i, line in enumerate(lines):
        if '=' in line and not line.strip().startswith('#'):
            key = line.split('=')[0].strip()
            existing_vars[key] = i

    # Actualizar o agregar
    new_lines = lines.copy()
    for var, value in rds_vars.items():
        new_line = f'{var}="{value}"\n'
        if var in existing_vars:
            new_lines[existing_vars[var]] = new_line
        else:
            new_lines.append(new_line)

    # Escribir archivo actualizado
    with open(env_path, 'w') as f:
        f.writelines(new_lines)

    print(f"\n✅ Archivo .env actualizado con credenciales de RDS")

def subir_csv_a_rds(endpoint):
    """Sube el CSV a la base de datos RDS"""
    print(f"\n📤 Subiendo datos del CSV a RDS...")

    try:
        # Importar psycopg2
        try:
            import psycopg2
        except ImportError:
            print("⚠️  Instalando psycopg2-binary...")
            os.system('pip install psycopg2-binary')
            import psycopg2

        # Leer CSV
        print(f"   Leyendo {CSV_FILE}...")
        df = pd.read_csv(CSV_FILE)
        print(f"   Filas: {len(df)}")
        print(f"   Columnas: {list(df.columns)}\n")

        # Conectar a RDS
        print(f"   Conectando a {endpoint}...")
        conn = psycopg2.connect(
            host=endpoint,
            port=PORT,
            database=DB_NAME,
            user=DB_USERNAME,
            password=DB_PASSWORD
        )
        cursor = conn.cursor()
        print(f"   ✅ Conexión establecida\n")

        # Crear tabla
        print(f"   Creando tabla 'sentimientos_medicos'...")
        cursor.execute("""
            DROP TABLE IF EXISTS sentimientos_medicos;

            CREATE TABLE sentimientos_medicos (
                id INTEGER PRIMARY KEY,
                texto TEXT,
                sentimiento VARCHAR(20),
                intensidad VARCHAR(20),
                categoria VARCHAR(50),
                riesgo_medico VARCHAR(20),
                canal VARCHAR(20),
                tipo_poliza VARCHAR(50),
                edad INTEGER,
                genero VARCHAR(1),
                ciudad VARCHAR(100),
                timestamp TIMESTAMP
            );
        """)
        conn.commit()
        print(f"   ✅ Tabla creada\n")

        # Insertar datos
        print(f"   Insertando {len(df)} registros...")
        for idx, row in df.iterrows():
            cursor.execute("""
                INSERT INTO sentimientos_medicos
                (id, texto, sentimiento, intensidad, categoria, riesgo_medico,
                 canal, tipo_poliza, edad, genero, ciudad, timestamp)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                int(row['id']),
                str(row['texto']),
                str(row['sentimiento']),
                str(row['intensidad']),
                str(row['categoria']),
                str(row['riesgo_medico']),
                str(row['canal']),
                str(row['tipo_poliza']),
                int(row['edad']),
                str(row['genero']),
                str(row['ciudad']),
                str(row['timestamp'])
            ))

            if (idx + 1) % 100 == 0:
                print(f"      Insertados {idx + 1}/{len(df)} registros...")

        conn.commit()
        print(f"   ✅ Todos los registros insertados\n")

        # Verificar
        cursor.execute("SELECT COUNT(*) FROM sentimientos_medicos;")
        count = cursor.fetchone()[0]
        print(f"   📊 Total de registros en la tabla: {count}")

        # Mostrar algunos registros
        cursor.execute("SELECT id, texto, sentimiento FROM sentimientos_medicos LIMIT 3;")
        print(f"\n   Primeros registros:")
        for row in cursor.fetchall():
            print(f"      ID {row[0]}: {row[1][:50]}... ({row[2]})")

        cursor.close()
        conn.close()

        print(f"\n✅ Datos subidos exitosamente a RDS")
        return True

    except Exception as e:
        print(f"❌ Error subiendo datos: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("=" * 80, flush=True)
    print("🚀 CREAR INSTANCIA RDS Y SUBIR DATASET CSV", flush=True)
    print("=" * 80 + "\n", flush=True)

    # Verificar credenciales AWS
    if not verificar_credenciales_aws():
        print("Configure las credenciales AWS en el archivo .env")
        sys.exit(1)

    # Crear instancia RDS
    endpoint = crear_instancia_rds()
    if not endpoint:
        print("❌ No se pudo crear o acceder a la instancia RDS")
        sys.exit(1)

    # Actualizar .env
    actualizar_env_con_rds(endpoint)

    # Subir CSV
    if not subir_csv_a_rds(endpoint):
        sys.exit(1)

    print("\n" + "=" * 80)
    print("✅ PROCESO COMPLETADO")
    print("=" * 80)
    print(f"\n📋 Información de conexión:")
    print(f"   Host: {endpoint}")
    print(f"   Puerto: {PORT}")
    print(f"   Base de datos: {DB_NAME}")
    print(f"   Usuario: {DB_USERNAME}")
    print(f"   Tabla: sentimientos_medicos")
    print(f"\n💡 Puedes conectarte usando:")
    print(f"   psql -h {endpoint} -p {PORT} -U {DB_USERNAME} -d {DB_NAME}")
    print()

if __name__ == '__main__':
    main()
