#!/usr/bin/env python3
"""
Script de entrenamiento para SageMaker que lee datos desde RDS
Basado en AnalisisDeSentimientos.ipynb
"""

import argparse
import os
import pickle
import pandas as pd
import psycopg2
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

def get_db_connection():
    """Obtiene conexión a RDS desde variables de entorno"""
    return psycopg2.connect(
        host=os.environ.get('RDS_HOST'),
        port=os.environ.get('RDS_PORT', '5432'),
        database=os.environ.get('RDS_DATABASE'),
        user=os.environ.get('RDS_USER'),
        password=os.environ.get('RDS_PASSWORD')
    )

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-dir', type=str, default=os.environ.get('SM_MODEL_DIR', './models'))
    parser.add_argument('--train', type=str, default=None)  # No usado, leemos de RDS
    
    args = parser.parse_args()
    
    # Crear directorio de modelos si no existe
    os.makedirs(args.model_dir, exist_ok=True)
    
    print("📊 Leyendo datos desde RDS...")
    
    # Leer dataset desde RDS
    conn = get_db_connection()
    query = "SELECT texto, sentimiento FROM sentimientos_medico;"
    train_data = pd.read_sql_query(query, conn)
    conn.close()
    
    print(f"✅ Datos cargados: {len(train_data)} filas")
    
    # Preprocesamiento
    df2 = train_data[['texto', 'sentimiento']].copy()
    target_map = {'neutral': 0, 'positivo': 1, 'negativo': -1}
    df2['target'] = df2['sentimiento'].map(target_map)
    
    # Split
    df2_train, df2_test = train_test_split(df2, test_size=0.2, random_state=42, stratify=df2['target'])
    
    print(f"📊 Train: {len(df2_train)} filas, Test: {len(df2_test)} filas")
    
    # Vectorización
    vectorizer = TfidfVectorizer(max_features=2000)
    X_train = vectorizer.fit_transform(df2_train['texto'])
    Y_train = df2_train['target']
    
    # Entrenar modelo
    print("🤖 Entrenando modelo...")
    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, Y_train)
    
    # Evaluar
    X_test = vectorizer.transform(df2_test['texto'])
    Y_test = df2_test['target']
    train_acc = model.score(X_train, Y_train)
    test_acc = model.score(X_test, Y_test)
    
    print(f"✅ Modelo entrenado")
    print(f"   Train accuracy: {train_acc:.4f}")
    print(f"   Test accuracy: {test_acc:.4f}")
    
    # Guardar modelo y vectorizador
    with open(f'{args.model_dir}/modelo_sentimientos.pkl', 'wb') as f:
        pickle.dump(model, f)
    
    with open(f'{args.model_dir}/vectorizador_sentimientos.pkl', 'wb') as f:
        pickle.dump(vectorizer, f)
    
    print(f"💾 Modelo guardado en: {args.model_dir}")
    print("✅ Proceso completado exitosamente")

