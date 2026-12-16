import streamlit as st
from datetime import date
from database import (
    init_db, add_client, get_all_clients, delete_client,
    get_next_invoice_number, create_invoice, get_all_invoices,
    save_company_info, get_company_info
)

init_db()

st.set_page_config(
    page_title="Generador de Facturas",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos básicos
st.markdown("""
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }
        h1 {
            font-size: 1.8rem !important;
        }
        .stButton>button {
            width: 100%;
        }
    </style>
""", unsafe_allow_html=True)

# Menú lateral
st.sidebar.title("🧾 Facturas App")
menu = st.sidebar.radio(
    "Navegación",
    ["Inicio", "Clientes", "Crear Factura", "Historial", "Configuración"]
)

# ======================
# PÁGINA: INICIO
# ======================
if menu == "Inicio":
    st.title("🧾 Generador de Facturas")
    st.write("Aplicación simple para crear y gestionar facturas.")
    
    st.markdown("---")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("**1. Configura** tu empresa")
    with col2:
        st.info("**2. Añade** clientes")
    with col3:
        st.info("**3. Crea** facturas")

    st.markdown("---")
    st.write("Usa el menú de la izquierda para navegar.")

# ======================
# PÁGINA: CLIENTES
# ======================
elif menu == "Clientes":
    st.title("👥 Gestión de Clientes")

    st.subheader("Añadir nuevo cliente")

    with st.form("form_cliente", clear_on_submit=True):
        name = st.text_input("Nombre / Razón social *")
        nif = st.text_input("NIF / CIF")
        address = st.text_area("Dirección")
        email = st.text_input("Email")

        submitted = st.form_submit_button("💾 Guardar cliente")

        if submitted:
            if name.strip() == "":
                st.error("El nombre es obligatorio.")
            else:
                add_client(name.strip(), nif.strip(), address.strip(), email.strip())
                st.success(f"Cliente **{name}** guardado correctamente.")

    st.divider()
    st.subheader("Listado de clientes")

    clients = get_all_clients()

    if not clients:
        st.warning("Todavía no hay clientes registrados.")
    else:
        for client in clients:
            with st.container():
                col1, col2, col3 = st.columns([3, 2, 1])

                with col1:
                    st.markdown(f"**{client['name']}**")
                    if client["nif"]:
                        st.caption(f"NIF: {client['nif']}")
                    if client["email"]:
                        st.caption(client["email"])

                with col2:
                    st.caption(client["address"] if client["address"] else "Sin dirección")

                with col3:
                    if st.button("🗑️ Eliminar", key=f"del_{client['id']}"):
                        delete_client(client["id"])
                        st.rerun()
                
                st.markdown("---")

# ======================
# PÁGINA: CREAR FACTURA
# ======================
elif menu == "Crear Factura":
    st.title("🧾 Crear Factura")

    clients = get_all_clients()

    if not clients:
        st.warning("Primero tienes que crear al menos un cliente.")
        st.stop()

    client_options = {f"{c['name']} (ID: {c['id']})": c['id'] for c in clients}
    selected_client_label = st.selectbox("Cliente *", list(client_options.keys()))
    client_id = client_options[selected_client_label]

    col1, col2 = st.columns(2)
    with col1:
        invoice_number = st.text_input("Número de factura", value=get_next_invoice_number())
    with col2:
        invoice_date = st.date_input("Fecha", value=date.today())

    notes = st.text_area("Notas / Observaciones (opcional)")

    st.divider()
    st.subheader("Conceptos de la factura")

    if "invoice_items" not in st.session_state:
        st.session_state.invoice_items = []

    with st.form("add_item_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns([4, 1, 1, 1])
        with c1:
            description = st.text_input("Descripción")
        with c2:
            quantity = st.number_input("Cantidad", min_value=0.01, value=1.0, step=0.5)
        with c3:
            unit_price = st.number_input("Precio (€)", min_value=0.0, value=0.0, step=1.0)
        with c4:
            tax_rate = st.number_input("IVA %", min_value=0.0, value=21.0, step=1.0)

        add_item = st.form_submit_button("➕ Añadir concepto")

        if add_item:
            if description.strip() == "":
                st.error("La descripción es obligatoria.")
            else:
                st.session_state.invoice_items.append({
                    "description": description.strip(),
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "tax_rate": tax_rate
                })

    if st.session_state.invoice_items:
        st.write("**Conceptos añadidos:**")
        for i, item in enumerate(st.session_state.invoice_items):
            col1, col2 = st.columns([6, 1])
            with col1:
                st.write(f"{item['quantity']} x {item['description']} — {item['unit_price']} € (IVA {item['tax_rate']}%)")
            with col2:
                if st.button("🗑️", key=f"remove_{i}"):
                    st.session_state.invoice_items.pop(i)
                    st.rerun()

        subtotal = sum(i["quantity"] * i["unit_price"] for i in st.session_state.invoice_items)
        total_iva = sum(i["quantity"] * i["unit_price"] * (i["tax_rate"] / 100) for i in st.session_state.invoice_items)
        total = subtotal + total_iva

        st.divider()
        st.write(f"**Base imponible:** {subtotal:.2f} €")
        st.write(f"**IVA:** {total_iva:.2f} €")
        st.markdown(f"### **Total: {total:.2f} €**")

        if st.button("✅ Guardar factura", type="primary"):
            create_invoice(
                client_id=client_id,
                invoice_number=invoice_number,
                date=str(invoice_date),
                notes=notes,
                items=st.session_state.invoice_items
            )
            st.success(f"Factura **{invoice_number}** guardada correctamente.")
            st.session_state.invoice_items = []
            st.balloons()
    else:
        st.info("Añade al menos un concepto para poder crear la factura.")

# ======================
# PÁGINA: HISTORIAL
# ======================
elif menu == "Historial":
    st.title("📂 Historial de Facturas")

    from pdf_generator import generate_invoice_pdf

    invoices = get_all_invoices()

    if not invoices:
        st.warning("Todavía no has creado ninguna factura.")
    else:
        for inv in invoices:
            with st.expander(f"**{inv['invoice_number']}** — {inv['client_name']} ({inv['date']})"):
                st.write(f"**Cliente:** {inv['client_name']}")
                st.write(f"**Fecha:** {inv['date']}")
                if inv["notes"]:
                    st.write(f"**Notas:** {inv['notes']}")

                if st.button("📄 Generar PDF", key=f"pdf_{inv['id']}"):
                    pdf_path = generate_invoice_pdf(inv["id"])
                    if pdf_path:
                        with open(pdf_path, "rb") as f:
                            st.download_button(
                                label="⬇️ Descargar PDF",
                                data=f,
                                file_name=f"{inv['invoice_number']}.pdf",
                                mime="application/pdf",
                                key=f"download_{inv['id']}"
                            )
                    else:
                        st.error("No se pudo generar el PDF.")

# ======================
# PÁGINA: CONFIGURACIÓN
# ======================
elif menu == "Configuración":
    st.title("⚙️ Configuración de la Empresa")
    st.write("Estos datos aparecerán en las facturas que generes.")

    company = get_company_info()

    with st.form("company_form"):
        name = st.text_input("Nombre de la empresa *", value=company["name"] if company else "")
        nif = st.text_input("NIF / CIF", value=company["nif"] if company else "")
        address = st.text_area("Dirección", value=company["address"] if company else "")
        email = st.text_input("Email", value=company["email"] if company else "")
        phone = st.text_input("Teléfono", value=company["phone"] if company else "")

        submitted = st.form_submit_button("💾 Guardar configuración")

        if submitted:
            if name.strip() == "":
                st.error("El nombre de la empresa es obligatorio.")
            else:
                save_company_info(name.strip(), nif.strip(), address.strip(), email.strip(), phone.strip())
                st.success("Datos de la empresa guardados correctamente.")
