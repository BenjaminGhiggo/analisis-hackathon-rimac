#!/usr/bin/env python3
"""
Script para configurar el Security Group de RDS y permitir conexiones
"""

import boto3
from botocore.exceptions import ClientError

DB_INSTANCE_IDENTIFIER = 'rimqhali-db'

def configurar_security_group():
    """Configura el security group de RDS para permitir conexiones en puerto 5432"""
    print("🔐 Configurando Security Group de RDS...\n", flush=True)

    try:
        # Clientes de AWS
        rds = boto3.client('rds')
        ec2 = boto3.client('ec2')

        # Obtener información de la instancia RDS
        print("   Obteniendo información de la instancia RDS...", flush=True)
        response = rds.describe_db_instances(DBInstanceIdentifier=DB_INSTANCE_IDENTIFIER)
        db_instance = response['DBInstances'][0]

        # Obtener security groups
        vpc_security_groups = db_instance['VpcSecurityGroups']
        if not vpc_security_groups:
            print("   ❌ No se encontraron security groups")
            return False

        security_group_id = vpc_security_groups[0]['VpcSecurityGroupId']
        print(f"   Security Group ID: {security_group_id}\n", flush=True)

        # Verificar reglas actuales
        print("   Verificando reglas actuales...", flush=True)
        sg_response = ec2.describe_security_groups(GroupIds=[security_group_id])
        security_group = sg_response['SecurityGroups'][0]

        # Verificar si ya existe la regla
        ingress_rules = security_group.get('IpPermissions', [])
        rule_exists = False

        for rule in ingress_rules:
            if rule.get('FromPort') == 5432 and rule.get('ToPort') == 5432:
                for ip_range in rule.get('IpRanges', []):
                    if ip_range.get('CidrIp') == '0.0.0.0/0':
                        rule_exists = True
                        break

        if rule_exists:
            print("   ✅ La regla para permitir conexiones en puerto 5432 ya existe\n", flush=True)
            return True

        # Agregar regla para permitir conexiones desde cualquier IP en puerto 5432
        print("   Agregando regla para permitir conexiones en puerto 5432...", flush=True)
        try:
            ec2.authorize_security_group_ingress(
                GroupId=security_group_id,
                IpPermissions=[
                    {
                        'IpProtocol': 'tcp',
                        'FromPort': 5432,
                        'ToPort': 5432,
                        'IpRanges': [
                            {
                                'CidrIp': '0.0.0.0/0',
                                'Description': 'PostgreSQL access from anywhere'
                            }
                        ]
                    }
                ]
            )
            print("   ✅ Regla agregada exitosamente\n", flush=True)
            return True

        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'InvalidPermission.Duplicate':
                print("   ✅ La regla ya existe\n", flush=True)
                return True
            else:
                print(f"   ❌ Error agregando regla: {e}\n", flush=True)
                return False

    except Exception as e:
        print(f"❌ Error configurando security group: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print("=" * 80, flush=True)
    print("🚀 CONFIGURAR SECURITY GROUP DE RDS", flush=True)
    print("=" * 80 + "\n", flush=True)

    if configurar_security_group():
        print("=" * 80, flush=True)
        print("✅ SECURITY GROUP CONFIGURADO", flush=True)
        print("=" * 80, flush=True)
        print("\n💡 Ahora puedes volver a ejecutar el script crear_rds_y_subir_csv.py\n", flush=True)
    else:
        print("\n❌ No se pudo configurar el security group\n", flush=True)
