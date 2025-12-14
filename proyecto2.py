from flask import Flask, render_template, request, redirect
import pandas as pd
import numpy as np
import os
import urllib.parse

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.utils import resample

from tensorflow.keras.utils import to_categorical
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense

from database import get_connection
from crearPDF import generar_pdf

app = Flask(__name__)
PDF_FOLDER = "static/reports"
os.makedirs(PDF_FOLDER, exist_ok=True)
# ==========================================
#        ORGANIZACIÓN DE DATOS
# ==========================================
df = pd.read_csv("heart.csv")

df = df[df["thal"] != 0]
df_sanos = df[df.target == 0]
df_enfermos = df[df.target == 1]

df_enfermos = resample( df_enfermos, replace=True, n_samples=len(df_sanos), random_state=42)
df_balanceado = pd.concat([df_sanos, df_enfermos])

X = df_balanceado.drop("target", axis=1)
y = df_balanceado["target"]

# Convertir la salida a Categorical (One-Hot Encoding)
#[Probabilidad Sano, Probabilidad Enfermo]
y_categorical = to_categorical(y, num_classes=2)

# Escalado de datos (StandardScaler)
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

X_train, X_test, y_train, y_test = train_test_split(
    X_scaled, y_categorical, test_size=0.2, random_state=42
)

modelo = Sequential()
modelo.add(Dense(16, activation='relu', input_shape=(13,))) # input_shape=(13,) porque tienes 13 columnas de datos médicos
modelo.add(Dense(8, activation='relu'))# Segunda Capa Oculta
modelo.add(Dense(2, activation='softmax')) # Capa de Salida 2 neuronas porque tenemos 2 clases (Sano o Enfermo)
# Compilación del modelo (adam= ajusta los pesos, loss= funcion de la perdida, accuracy= para ver que tal predice)
modelo.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])

historial = modelo.fit( X_train, y_train, epochs=100, batch_size=16, validation_split=0.1
)
loss, accuracy = modelo.evaluate(X_test, y_test, verbose=0)
print(f"\n¡Entrenamiento completado!")
print(f"Exactitud del modelo (Accuracy): {accuracy * 100:.2f}%")

#         RUTA DE LA PÁGINA WEB
@app.route('/')
def home():
    return render_template('index.html')

#   ANALISIS DEL PACIENTE
@app.route('/predict', methods=['POST'])
def predict():
    try:
        datos = [
            float(request.form['age']),
            float(request.form['sex']),
            float(request.form['cp']),
            float(request.form['trestbps']),
            float(request.form['chol']),
            float(request.form['fbs']),
            float(request.form['restecg']),
            float(request.form['thalach']),
            float(request.form['exang']),
            float(request.form['oldpeak']),
            float(request.form['slope']),
            float(request.form['ca']),
            float(request.form['thal'])
        ]

        paciente = pd.DataFrame([datos], columns=X.columns)
        paciente_escalado = scaler.transform(paciente)

        pred = modelo.predict(paciente_escalado)
        clase = np.argmax(pred)

        if clase == 1:
            resultado = "RIESGO DETECTADO"
            prob = pred[0][1] * 100
            color = "danger"
            recomendacion = "Se recomienda evaluación cardiológica prioritaria."
        else:
            resultado = "PACIENTE SANO"
            prob = pred[0][0] * 100
            color = "success"
            recomendacion = "Mantenga hábitos saludables y controles periódicos."

        return render_template(
            'index.html',
            prediction_text=resultado,
            prob=f"{prob:.2f}%",
            color_alerta=color,
            recomendacion=recomendacion
        )

    except Exception as e:
        return render_template(
            'index.html',
            prediction_text=f"Error: {e}",
            color_alerta="warning"
        )

# -------------------------------
#   ENVIAR REPORTE (PDF + BD)
# -------------------------------
@app.route('/send_report', methods=['POST'])
def send_report():
    try:
        datos = {
            "Edad": request.form['age'],
            "Sexo": "Hombre" if request.form['sex'] == "1" else "Mujer",
            "Dolor de pecho": request.form['cp'] == "0" ,
            "Presión arterial": request.form['trestbps'],
            "Colesterol": request.form['chol'],
            "Azúcar en ayunas":"Si" if request.form['fbs'] == 1 else "No",
            "ECG reposo": request.form['restecg'],
            "Ritmo cardíaco máx": request.form['thalach'],
            "Angina ejercicio":"Si" if request.form['exang'] == 1 else "No",
            "Oldpeak": request.form['oldpeak'],
            "Pendiente ST": request.form['slope'],
            "Vasos mayores": request.form['ca'],
            "Talasemia": request.form['thal']
        }

        telefono = request.form['telefono']
        diagnostico = request.form['diagnostico']
        probabilidad = float(request.form['probabilidad'])
        if "RIESGO" in diagnostico:
            recomendacion = "Se recomienda evaluación cardiológica prioritaria."
        else:
            recomendacion = "Mantenga hábitos saludables y controles periódicos."

        # Generar PDF
        generar_pdf(telefono, diagnostico, probabilidad, recomendacion, datos)

        # Guardar en PostgreSQL
        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO reportes (telefono, diagnostico, probabilidad, recomendacion)
            VALUES (%s, %s, %s, %s)
        """, (telefono, diagnostico, probabilidad, recomendacion))

        conn.commit()
        cur.close()
        conn.close()

        # WhatsApp
        mensaje = f"""
Hola
Este es tu reporte cardiológico:
Diagnóstico: {diagnostico}
Probabilidad: {probabilidad:.2f}%

Adjunto encontrarás tu reporte en PDF
"""
        mensaje_url = urllib.parse.quote(mensaje)
        whatsapp_url = f"https://wa.me/593{telefono}?text={mensaje_url}"

        return redirect(whatsapp_url)

    except Exception as e:
        return render_template(
            'index.html',
            prediction_text=f"Error al enviar reporte: {e}",
            color_alerta="warning"
        )

# ===============================
if __name__ == '__main__':
    app.run()