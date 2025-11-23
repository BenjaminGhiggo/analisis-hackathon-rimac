print("Vienvenido")

import numpy as np
import pandas as pd
import seaborn as sn
import matplotlib.pyplot as plt
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, f1_score, confusion_matrix
from sklearn.model_selection import train_test_split

# Cargar el dataset
df = pd.read_csv('dataset_sentimientos_medico.csv')

# Mostrar las primeras filas
print(df.head())

# Crear dataframe con solo texto y sentimiento
df2 = df[['texto', 'sentimiento']].copy()

# Histograma de sentimientos
df2['sentimiento'].hist()
plt.title('Distribución de sentimientos')
plt.xlabel('Sentimiento')
plt.ylabel('Frecuencia')
plt.savefig('histograma_sentimientos.png')
plt.close()

# Mapear sentimientos a valores numéricos
target_map = {'neutral':0,'positivo': 1, 'negativo': -1}
df2['target'] = df2['sentimiento'].map(target_map)

print(df2.head())

# Dividir en train y test
df2_train, df2_test = train_test_split(df2, test_size=0.2, random_state=42, stratify=df2['target'])

# Vectorización con TF-IDF
vectorizer = TfidfVectorizer(max_features=2000)

X_train = vectorizer.fit_transform(df2_train['texto'])
print("X_train shape:", X_train.shape)

X_test = vectorizer.transform(df2_test['texto'])
print("X_test shape:", X_test.shape)

Y_train = df2_train['target']
Y_test = df2_test['target']

# Entrenar modelo de regresión logística
model = LogisticRegression(max_iter=1000)
model.fit(X_train, Y_train)
print("Train acc:", model.score(X_train, Y_train))
print("Test acc:", model.score(X_test, Y_test))

# Predicciones
P_train = model.predict(X_train)
P_test = model.predict(X_test)

# Matriz de confusión del conjunto de entrenamiento
cm = confusion_matrix(Y_train, P_train, normalize='true')
print("Confusion Matrix (Train):")
print(cm)

# Función para graficar matriz de confusión
def plot_cm(cm, filename='confusion_matrix.png'):
    classes = ['negativo', 'positivo','neutro']
    df_cm = pd.DataFrame(cm, index=classes, columns=classes)
    ax = sn.heatmap(df_cm, annot=True, fmt='g')
    ax.set_xlabel("Predicción")
    ax.set_ylabel("Objetivo")
    plt.savefig(filename)
    plt.close()

plot_cm(cm, 'confusion_matrix_train.png')

# Matriz de confusión del conjunto de test
cm = confusion_matrix(Y_test, P_test, normalize='true')
plot_cm(cm, 'confusion_matrix_test.png')

# Histograma de coeficientes
plt.hist(model.coef_[0], bins=30)
plt.title('Distribución de coeficientes del modelo')
plt.xlabel('Valor del coeficiente')
plt.ylabel('Frecuencia')
plt.savefig('histograma_coeficientes.png')
plt.close()

# Pruebas con comentarios nuevos
prueba = [
    "Me atendieron rápido y ya me siento mejor",
    "La atención fue pésima, sigo con dolor",
    "No recomiendo esta clínica",
    "No sé si debo preocuparme por este dolor",
    "Todo estuvo bien, muy clara la explicación",
    "Me dejaron esperando más de una hora",
    "Estoy tranquilo, el tratamiento está funcionando",
    "No entiendo el resultado del examen",
    "Sigo con molestias luego de la consulta",
    "Excelente atención del personal",
    "No recibí la ayuda que necesitaba",
    "Tengo fiebre desde ayer",
    "Me cancelaron la cita sin aviso",
    "Buena atención, pero tardaron mucho",
    "No sé qué medicamento debo tomar",
    "Estoy preocupado por estos síntomas",
    "Muy mala experiencia, no volveré",
    "Me siento mejor después de seguir las indicaciones",
    "No obtuve respuesta de soporte",
    "Dolor leve, pero persistente"
]

# Transformar la entrada con el vectorizador
x = vectorizer.transform(prueba)

# Predecir
P = model.predict(x)

# Obtener las clases
clases = model.classes_
print("Clases del modelo:", clases)

# Mostrar predicciones
print("\n=== PREDICCIONES ===")
for i in range(len(prueba)):
    if clases[P[i]] == -1:
        print(f"el Comentario: '{prueba[i]}' es: Negativo")
    elif clases[P[i]] == 0:
        print(f"el Comentario: '{prueba[i]}' es: Neutro")
    else:
        print(f"el Comentario: '{prueba[i]}' es: Positivo")
