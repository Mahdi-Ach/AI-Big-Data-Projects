from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from pathlib import Path


output_path = Path("data/raw/credit_immobilier.pdf")

pdf = canvas.Canvas(str(output_path), pagesize=A4)

pdf.setTitle("Guide bancaire - Credit immobilier")

pdf.setFont("Helvetica-Bold", 16)
pdf.drawString(50, 790, "GUIDE BANCAIRE - CREDIT IMMOBILIER")

pdf.setFont("Helvetica", 11)

content = [
    "1. Definition",
    "Le credit immobilier est un financement accorde par une banque",
    "a un particulier pour financer l'achat d'un bien immobilier.",
    "",
    "2. Conditions generales",
    "L'emprunteur doit presenter des revenus reguliers et une capacite",
    "de remboursement suffisante.",
    "",
    "3. Duree du financement",
    "La duree depend du montant emprunte et du profil de l'emprunteur.",
    "",
    "4. Garanties",
    "La banque peut demander une garantie pour securiser le financement."
]

y = 750

for line in content:
    pdf.drawString(50, y, line)
    y -= 25

pdf.save()

print(f"PDF created: {output_path}")
