from fpdf import FPDF
from database import get_connection
import os

class InvoicePDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.cell(0, 10, "FACTURA", ln=True, align="C")
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Pagina {self.page_no()}", align="C")

def generate_invoice_pdf(invoice_id):
    conn = get_connection()
    cursor = conn.cursor()

    # Datos de la factura + cliente
    cursor.execute("""
        SELECT 
            invoices.*,
            clients.name as client_name,
            clients.nif as client_nif,
            clients.address as client_address,
            clients.email as client_email
        FROM invoices
        JOIN clients ON invoices.client_id = clients.id
        WHERE invoices.id = ?
    """, (invoice_id,))
    invoice = cursor.fetchone()

    if not invoice:
        conn.close()
        return None

    # Conceptos
    cursor.execute("""
        SELECT * FROM invoice_items WHERE invoice_id = ?
    """, (invoice_id,))
    items = cursor.fetchall()
    conn.close()

    # Crear PDF
    pdf = InvoicePDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Número y fecha
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, f"Numero: {invoice['invoice_number']}", ln=True)
    pdf.cell(0, 8, f"Fecha: {invoice['date']}", ln=True)
    pdf.ln(5)

    # Datos del cliente
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, "Cliente:", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, invoice["client_name"], ln=True)
    if invoice["client_nif"]:
        pdf.cell(0, 6, f"NIF/CIF: {invoice['client_nif']}", ln=True)
    if invoice["client_address"]:
        pdf.multi_cell(0, 6, invoice["client_address"])
    if invoice["client_email"]:
        pdf.cell(0, 6, invoice["client_email"], ln=True)

    pdf.ln(8)

    # Tabla de conceptos
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_fill_color(240, 240, 240)

    # Cabecera de la tabla
    pdf.cell(80, 8, "Descripcion", border=1, fill=True)
    pdf.cell(25, 8, "Cantidad", border=1, fill=True, align="C")
    pdf.cell(30, 8, "Precio", border=1, fill=True, align="R")
    pdf.cell(25, 8, "IVA %", border=1, fill=True, align="C")
    pdf.cell(30, 8, "Total", border=1, fill=True, align="R")
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)

    subtotal = 0
    total_iva = 0

    for item in items:
        line_total = item["quantity"] * item["unit_price"]
        iva = line_total * (item["tax_rate"] / 100)

        subtotal += line_total
        total_iva += iva

        pdf.cell(80, 8, str(item["description"])[:40], border=1)
        pdf.cell(25, 8, f"{item['quantity']:.2f}", border=1, align="C")
        pdf.cell(30, 8, f"{item['unit_price']:.2f} EUR", border=1, align="R")
        pdf.cell(25, 8, f"{item['tax_rate']:.0f}%", border=1, align="C")
        pdf.cell(30, 8, f"{line_total:.2f} EUR", border=1, align="R")
        pdf.ln()

    pdf.ln(6)

    # Totales
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(135, 8, "Base imponible:", align="R")
    pdf.cell(55, 8, f"{subtotal:.2f} EUR", align="R", ln=True)

    pdf.cell(135, 8, "IVA:", align="R")
    pdf.cell(55, 8, f"{total_iva:.2f} EUR", align="R", ln=True)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(135, 10, "TOTAL:", align="R")
    pdf.cell(55, 10, f"{subtotal + total_iva:.2f} EUR", align="R", ln=True)

    if invoice["notes"]:
        pdf.ln(8)
        pdf.set_font("Helvetica", "I", 10)
        pdf.multi_cell(0, 6, f"Notas: {invoice['notes']}")

    # Guardar PDF
    os.makedirs("data/pdfs", exist_ok=True)
    filename = f"data/pdfs/{invoice['invoice_number']}.pdf"
    pdf.output(filename)

    return filename
