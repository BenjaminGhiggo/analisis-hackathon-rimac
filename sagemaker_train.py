#!/usr/bin/env python3
"""
Script de entrenamiento para SageMaker
Basado en AnalisisDeSentimientos.ipynb
"""

import argparse
import os
import pickle
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-dir', type=str, default=os.environ.get('SM_MODEL_DIR'))
    parser.add_argument('--train', type=str, default=os.environ.get('SM_CHANNEL_TRAINING'))
    
    args = parser.parse_args()
    
    # Leer dataset desde S3
    train_data = pd.read_csv(f'{args.train}/dataset_sentimientos_medico.csv')
    
    # Preprocesamiento
    df2 = train_data[['texto', 'sentimiento']].copy()
    target_map = {'neutral': 0, 'positivo': 1, 'negativo': -1}
    df2['target'] = df2['sentimiento'].map(target_map)
    
    # Split
    df2_train, df2_test = train_test_split(df2, test_size=0.2, random_state=42, stratify=df2['target'])
    
    # Vectorización
    vectorizer = TfidfVectorizer(max_features=2000)
    X_train = vectorizer.fit_transform(df2_train['texto'])
    Y_train = df2_train['target']
    
    # Entrenar modelo
    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, Y_train)
    
    # Guardar modelo y vectorizador
    with open(f'{args.model_dir}/modelo_sentimientos.pkl', 'wb') as f:
        pickle.dump(model, f)
    
    with open(f'{args.model_dir}/vectorizador_sentimientos.pkl', 'wb') as f:
        pickle.dump(vectorizer, f)
    
    print("Modelo entrenado y guardado exitosamente")

