from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import os
from datetime import datetime

def generar_pdf(telefono, diagnostico, probabilidad,recomendacion, datos):
    filename = f"reporte_{telefono}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
    path = os.path.join("static/reports", filename)
    c = canvas.Canvas(path, pagesize=A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 750, "REPORTE CARDIOLÓGICO")
    c.setFont("Helvetica", 12)
    c.drawString(50, 710, f"Paciente: {telefono}")
    c.drawString(50, 690, f"Diagnóstico: {diagnostico}")
    c.drawString(50, 670, f"Recomendación: {recomendacion}")
    c.drawString(50, 650, f"Probabilidad: {probabilidad:.2f}%")
    c.drawString(50, 630, "Este reporte no reemplaza una consulta médica.")
    y = 590
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Datos Clínicos:")
    c.drawString(50, 580, " ------------------------------------------------------- ")
    y -= 20
    c.setFont("Helvetica", 11)
    for clave, valor in datos.items():
        c.drawString(50, y-8 , " ------------------------------------------------------------ ")
        c.drawString(49, y-4, " | ")
        c.drawString(49, y +5, " | ")
        c.drawString(190, y-4 , " | ")
        c.drawString(190, y+5, " | ")
        c.drawString(60, y, f"{clave}")
        c.drawString(200, y, f"{valor}")
        c.drawString(269, y-4 , " | ")
        c.drawString(269, y+5, " | ")
        y -= 18
        if y < 50:
            c.showPage()
            y = 750
        c.drawString(50, 346, " ------------------------------------------------------------ ")
    c.drawImage(
        "./images/logo.png",
        430, 750, 
        width=120,
        height=120,
        preserveAspectRatio=True,
        mask='auto'
    )
    c.setFont("Helvetica", 11)
    c.drawImage(
        "./images/footer.png",
        30, 50,    
        width=60,
        height=60,
        preserveAspectRatio=True,
        mask='auto'
    )
    c.drawString(95, 85, f"Clinica: Los Angeles")
    c.drawString(95, 70, f"Direccion: Via Quevedo Km 10")
    c.drawString(95, 55, f"Teléfono de contacto: 0999889977")
    c.setFont("Helvetica-Oblique", 11)
    c.drawString(125, 20, f"Recuerde que este es un diagnostico basado en un modelo artificial,")
    c.drawString(120, 8, f"para obtener informacion certera es necesario que asista a un médico.")
    c.save()
    return path