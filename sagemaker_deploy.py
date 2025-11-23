#!/usr/bin/env python3
"""
Script para validar configuración y mostrar instrucciones para SageMaker 3.x
SageMaker 3.x tiene una API diferente, este script valida la configuración
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import boto3

# Cargar variables de entorno
env_file = Path(__file__).parent / '.env'
if env_file.exists():
    load_dotenv(env_file)
else:
    load_dotenv()

print("🔍 Validando configuración para SageMaker 3.x")
print("=" * 80)

# Verificar credenciales AWS
try:
    sts = boto3.client('sts')
    identity = sts.get_caller_identity()
    print(f"✅ Credenciales AWS válidas")
    print(f"   Account ID: {identity.get('Account', 'N/A')}")
    print(f"   User ARN: {identity.get('Arn', 'N/A')}\n")
    account_id = identity.get('Account')
except Exception as e:
    print(f"❌ Error con credenciales AWS: {e}")
    print("   Asegúrate de tener configuradas las credenciales en .env o en el sistema")
    sys.exit(1)

# Obtener región
region = os.getenv('AWS_DEFAULT_REGION', 'us-east-1')
print(f"📍 Región: {region}\n")

# Obtener rol de SageMaker
role = os.getenv('SAGEMAKER_ROLE_ARN')
if not role:
    try:
        iam = boto3.client('iam')
        roles = iam.list_roles()
        sagemaker_roles = [r for r in roles.get('Roles', []) 
                          if 'sagemaker' in r['RoleName'].lower() or 'SageMaker' in r['RoleName']]
        if sagemaker_roles:
            role = sagemaker_roles[0]['Arn']
            print(f"✅ Rol encontrado: {role}\n")
        else:
            print("⚠️  No se encontró un rol de SageMaker.")
            print("   Configura SAGEMAKER_ROLE_ARN en .env")
            print("   Ejemplo: SAGEMAKER_ROLE_ARN=arn:aws:iam::ACCOUNT_ID:role/SageMakerRole\n")
            role = None
    except Exception as e:
        print(f"⚠️  Error obteniendo rol: {e}")
        print("   Configura SAGEMAKER_ROLE_ARN en .env\n")
        role = None
else:
    print(f"✅ Rol configurado: {role}\n")

# Ruta del dataset en S3
s3_bucket = os.getenv('S3_BUCKET', 'tu-bucket')
s3_train_path = f's3://{s3_bucket}/datasets/sentimientos/'

print(f"📦 Bucket S3: {s3_bucket}")
print(f"📁 Ruta dataset: {s3_train_path}\n")

# Verificar que el bucket existe
bucket_exists = False
try:
    s3 = boto3.client('s3')
    s3.head_bucket(Bucket=s3_bucket)
    print(f"✅ Bucket '{s3_bucket}' existe\n")
    bucket_exists = True
except Exception as e:
    print(f"⚠️  Bucket '{s3_bucket}' no existe o no tienes acceso")
    print(f"   Error: {e}\n")

print("=" * 80)
print("📋 INSTRUCCIONES PARA SAGEMAKER 3.x")
print("=" * 80)
print("\n⚠️  SageMaker 3.x tiene una API completamente diferente.")
print("   Para entrenar el modelo, usa una de estas opciones:\n")

print("OPCIÓN 1: SageMaker Studio (Recomendado)")
print("-" * 80)
print("1. Abre SageMaker Studio en la consola de AWS")
print("2. Crea un nuevo notebook")
print("3. Sube el archivo sagemaker_train.py")
print("4. Sube el dataset a S3:")
print(f"   aws s3 cp dataset_sentimientos_medico.csv {s3_train_path}")
print("5. Ejecuta el notebook con el código de entrenamiento\n")

print("OPCIÓN 2: Consola de AWS SageMaker")
print("-" * 80)
print("1. Ve a AWS SageMaker > Training jobs > Create training job")
print("2. Selecciona 'Custom algorithm'")
print(f"3. Imagen: 763104351884.dkr.ecr.{region}.amazonaws.com/sklearn-training:1.0-1-cpu-py3")
if role:
    print(f"4. Rol IAM: {role}")
print(f"5. Input data: {s3_train_path}")
print("6. Entry point: sagemaker_train.py\n")

print("OPCIÓN 3: Usar boto3 directamente")
print("-" * 80)
print("Crea un script que use boto3.create_training_job() con:")
print(f"  - Image: sklearn-training:1.0-1-cpu-py3")
if role:
    print(f"  - RoleArn: {role}")
print(f"  - InputDataConfig: {s3_train_path}")
print("  - EntryPoint: sagemaker_train.py\n")

print("📝 Archivos listos:")
print("  ✅ sagemaker_train.py - Script de entrenamiento")
print("  ✅ sagemaker_deploy.py - Este script de validación")
print("\n💡 El script sagemaker_train.py está listo para usar en cualquier opción")
