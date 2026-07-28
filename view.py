import tkinter as tk
from tkinter import ttk, messagebox
from tkinter import font
from tkcalendar import DateEntry
from datetime import datetime
from PIL import Image, ImageTk
import sys
import os

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def centrar_ventana(win, w, h):
    """Calcula y posiciona cualquier ventana en el centro del monitor"""
    win.update_idletasks()
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    x = (screen_w // 2) - (w // 2)
    y = (screen_h // 2) - (h // 2)
    win.geometry(f"{w}x{h}+{x}+{y}")

class LoginWindow(tk.Toplevel):
    def __init__(self, parent, callback):
        super().__init__(parent)
        self.title("Acceso SACE")
        self.grab_set() # Bloquea el root oculto
        
        # Centrar la ventana de login
        centrar_ventana(self, 350, 250)
        
        self.callback = callback # Esta es la función del controlador

        tk.Label(self, text="USUARIO:", font=("Arial", 10, "bold")).pack(pady=(20, 5))
        self.entry_user = tk.Entry(self); self.entry_user.pack()
        
        tk.Label(self, text="CONTRASEÑA:", font=("Arial", 10, "bold")).pack(pady=5)
        self.entry_pass = tk.Entry(self, show="*"); self.entry_pass.pack()
        
        tk.Button(self, text="INGRESAR", command=self.attempt_login, bg="#2C3E50", fg="white").pack(pady=20)
        
        # Flujo de teclado con Enter
        self.entry_user.bind("<Return>", lambda e: self.entry_pass.focus_set())
        self.entry_pass.bind("<Return>", lambda e: self.attempt_login())
        
        self.entry_user.focus_set()

    def attempt_login(self):
        u, p = self.entry_user.get(), self.entry_pass.get()
        if self.callback(u, p):
            self.destroy() # Éxito: el controlador lanzará la principal
        else:
            messagebox.showerror("Error", "Datos incorrectos")

class MainView(tk.Tk):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("SACE v2.0 - Gestión Integral Ejidal 'La Cruz'")
        
        # --- MAXIMIZAR VENTANA AL INICIAR ---
        try:
            self.state('zoomed')  # Nativo en Windows
        except Exception:
            try:
                self.attributes('-zoomed', True)  # Linux/X11
            except Exception:
                self.geometry("1100x750")  # Fallback seguro
        
        # Intentar cargar icono sin morir
        try:
            self.iconbitmap(resource_path("app_icon.ico"))
        except: pass

        # --- HEADER ---
        color_h = "#E5E7E9"
        self.header = tk.Frame(self, bg=color_h, height=100)
        self.header.pack(fill="x", side="top")
        self.header.pack_propagate(False)

        # Logo Protegido
        try:
            from PIL import Image, ImageTk
            img = Image.open(resource_path("logo.png")).resize((80, 80), Image.LANCZOS)
            self.logo_img = ImageTk.PhotoImage(img, master=self)
            tk.Label(self.header, image=self.logo_img, bg=color_h).pack(side="left", padx=25)
        except Exception as e:
            print(f"Error al cargar el logo en la interfaz: {e}")
            tk.Label(self.header, text="LOGO", bg="#BDC3C7", width=12).pack(side="left", padx=25)

        tk.Label(self.header, text="EJIDO LA CRUZ", font=("Impact", 28), fg="#212F3D", bg=color_h).pack(side="left")

        # --- CUERPO ---
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=10, pady=10)

        # Crear pestañas vacías primero
        self.tab_ejidatarios = ttk.Frame(self.nb)
        self.tab_terrenos = ttk.Frame(self.nb)
        self.tab_donativos = ttk.Frame(self.nb)
        self.tab_gastos = ttk.Frame(self.nb)

        self.nb.add(self.tab_ejidatarios, text=" 👥 PADRÓN ")
        self.nb.add(self.tab_terrenos, text=" 🗺️ DERECHOS ")
        self.nb.add(self.tab_donativos, text=" 🎁 DONATIVOS ")
        self.nb.add(self.tab_gastos, text=" 💸 GASTOS ")

        # Montar la interfaz (sin llamadas a la DB)
        self.setup_ejidatarios_tab()
        self.setup_terrenos_tab()
        self.setup_donativos_tab()
        self.setup_gastos_tab()
        # Al final del __init__ de MainView
        self.protocol("WM_DELETE_WINDOW", self.cerrar_aplicacion_total)

    def cerrar_aplicacion_total(self):
        if messagebox.askyesno("Salir", "¿Desea cerrar el sistema por completo?"):
            self.destroy()
            os._exit(0) # Esto mata cualquier proceso de fondo inmediatamente

    # --- MÉTODOS DE DISPARO DE REPORTES ---
    def abrir_reportes_pagos(self):
        ReportesWindow(self, self.controller, "Pagos (Ingresos)")

    def abrir_reportes_gastos(self):
        ReportesWindow(self, self.controller, "Gastos (Egresos)")

    def abrir_reportes_donativos(self):
        ReportesWindow(self, self.controller, "Donativos")

    def setup_ejidatarios_tab(self):
        f = tk.LabelFrame(self.tab_ejidatarios, text="Búsqueda por Nombre o ID Sujeto")
        f.pack(fill="x", padx=10, pady=5)
        
        self.search_var = tk.StringVar()
        self.entry_busqueda = tk.Entry(f, textvariable=self.search_var, width=40)
        self.entry_busqueda.pack(side="left", padx=10, pady=10)
        self.entry_busqueda.bind("<KeyRelease>", lambda e: self.controller.buscar_usuario())
        
        tk.Label(f, text="Calidad:").pack(side="left")
        # --- AGREGADO "OTRO" EN FILTRO ---
        self.combo_filtro_tipo = ttk.Combobox(f, values=["Todos", "EJIDATARIO", "POSESIONARIO", "AVECINDADO", "OTRO"], state="readonly")
        self.combo_filtro_tipo.current(0); self.combo_filtro_tipo.pack(side="left", padx=5)
        self.combo_filtro_tipo.bind("<<ComboboxSelected>>", lambda e: self.controller.buscar_usuario())

        ttk.Button(f, text="BUSCAR", command=self.controller.buscar_usuario).pack(side="left", padx=5)
        self.btn_orden_usuarios = ttk.Button(f, text="Orden: Nombre ASC", command=self.controller.alternar_orden_usuarios)
        self.btn_orden_usuarios.pack(side="left", padx=5)
        ttk.Button(f, text="📊 REPORTES", command=self.abrir_reportes_pagos).pack(side="left", padx=5)
        ttk.Button(f, text="NUEVO TITULAR", command=self.controller.abrir_registro_usuario).pack(side="right", padx=10)

        cols = ("ID", "Nombre Titular", "Género", "Calidad", "Certificados")
        self.tree_users = ttk.Treeview(self.tab_ejidatarios, columns=cols, show="headings")
        for c in cols: self.tree_users.heading(c, text=c)
        self.tree_users.column("ID", width=70)
        self.tree_users.column("Género", width=80)
        self.tree_users.column("Certificados", width=250)
        self.tree_users.pack(fill="both", expand=True, padx=10, pady=5)
        self.tree_users.bind("<Double-1>", self.controller.abrir_detalle_usuario)

    # --- REEMPLAZO EN view.py (dentro de MainView.setup_terrenos_tab) ---
    def setup_terrenos_tab(self):
        f = tk.LabelFrame(self.tab_terrenos, text="Filtros de Tierras")
        f.pack(fill="x", padx=10, pady=5)
        
        tk.Label(f, text="Comunidad:").pack(side="left")
        self.combo_terr_com = ttk.Combobox(f, values=["Todas"], state="readonly", width=18)
        self.combo_terr_com.current(0)
        self.combo_terr_com.pack(side="left", padx=5)
        self.combo_terr_com.bind("<<ComboboxSelected>>", lambda e: self.controller.buscar_terrenos())

        tk.Label(f, text="Lote (Parcela):").pack(side="left")
        self.entry_lote = tk.Entry(f, width=10)
        self.entry_lote.pack(side="left", padx=5)
        self.entry_lote.bind("<KeyRelease>", lambda e: self.controller.buscar_terrenos())
        
        tk.Label(f, text="Certificado:").pack(side="left")
        self.entry_busqueda_cert = tk.Entry(f, width=15)
        self.entry_busqueda_cert.pack(side="left", padx=5)
        self.entry_busqueda_cert.bind("<KeyRelease>", lambda e: self.controller.buscar_terrenos())

        tk.Label(f, text="Estado:").pack(side="left")
        self.combo_estado_terreno = ttk.Combobox(f, values=["Todos", "Disponible", "Vendido"], state="readonly", width=12)
        self.combo_estado_terreno.current(0); self.combo_estado_terreno.pack(side="left", padx=5)
        self.combo_estado_terreno.bind("<<ComboboxSelected>>", lambda e: self.controller.buscar_terrenos())
        
        ttk.Button(f, text="BUSCAR", command=self.controller.buscar_terrenos).pack(side="left", padx=5)

        f2 = tk.Frame(self.tab_terrenos); f2.pack(fill="x", padx=10, pady=5)
        self.btn_accion_terreno = tk.Button(f2, text="Seleccione un terreno...", state="disabled", command=self.controller.ejecutar_accion_terreno)
        self.btn_accion_terreno.pack(side="right", padx=5)
        
        ttk.Button(f2, text="+ NUEVO CERTIFICADO", command=self.controller.abrir_registro_terreno).pack(side="right")

        # --- SECCIÓN DEL TREEVIEW (REINCORPORADA LA COLUMNA MANZANA) ---
        cols = ("ID", "Comunidad", "Certificado", "Manzana", "Lote", "Medida", "Precio", "Estado", "Titular", "Acto Jurídico")
        self.tree_terrenos = ttk.Treeview(self.tab_terrenos, columns=cols, show="headings")
        for c in cols: 
            self.tree_terrenos.heading(c, text=c)
            self.tree_terrenos.column(c, width=100)
        self.tree_terrenos.column("ID", width=40)
        self.tree_terrenos.column("Manzana", width=70, anchor="center")
        self.tree_terrenos.column("Lote", width=70, anchor="center")
        
        self.tree_terrenos.pack(fill="both", expand=True, padx=10, pady=5)
        self.tree_terrenos.bind("<<TreeviewSelect>>", self.controller.actualizar_boton_terreno)
        self.tree_terrenos.bind("<Double-1>", self.controller.abrir_edicion_terreno)

    def setup_donativos_tab(self):
        f = tk.Frame(self.tab_donativos); f.pack(fill="x", padx=10, pady=5)
        self.search_don_var = tk.StringVar()
        
        # --- CORRECCIÓN: Asignamos variable y enlazamos búsqueda automática ---
        self.entry_busqueda_donativo = tk.Entry(f, textvariable=self.search_don_var, width=30)
        self.entry_busqueda_donativo.pack(side="left")
        self.entry_busqueda_donativo.bind("<KeyRelease>", lambda e: self.controller.buscar_donativo())
        
        ttk.Button(f, text="Buscar", command=self.controller.buscar_donativo).pack(side="left", padx=5)
        # BOTÓN DE REPORTES UNIFICADO
        ttk.Button(f, text="📊 REPORTES", command=self.abrir_reportes_donativos).pack(side="left", padx=5)
        ttk.Button(f, text="+ REGISTRAR DONATIVO", command=self.controller.abrir_registro_donativo).pack(side="right")
        
        self.tree_donativos = ttk.Treeview(self.tab_donativos, columns=("ID", "Benefactor", "Monto", "Fecha"), show="headings")
        for c in ("ID", "Benefactor", "Monto", "Fecha"): self.tree_donativos.heading(c, text=c)
        self.tree_donativos.pack(fill="both", expand=True, padx=10, pady=5)

    def setup_gastos_tab(self):
        f = tk.Frame(self.tab_gastos); f.pack(fill="x", padx=10, pady=5)
        self.search_gasto_var = tk.StringVar()
        
        # --- CORRECCIÓN: Asignamos variable y enlazamos búsqueda automática ---
        self.entry_busqueda_gasto = tk.Entry(f, textvariable=self.search_gasto_var, width=30)
        self.entry_busqueda_gasto.pack(side="left")
        self.entry_busqueda_gasto.bind("<KeyRelease>", lambda e: self.controller.buscar_gastos())
        
        ttk.Button(f, text="Buscar", command=self.controller.buscar_gastos).pack(side="left", padx=5)
        # BOTÓN DE REPORTES UNIFICADO
        ttk.Button(f, text="📊 REPORTES", command=self.abrir_reportes_gastos).pack(side="left", padx=5)
        ttk.Button(f, text="+ REGISTRAR GASTO", command=self.controller.abrir_registro_gasto).pack(side="right")
        
        self.tree_gastos = ttk.Treeview(self.tab_gastos, columns=("ID", "Concepto", "Beneficiario", "Monto", "Fecha"), show="headings")
        for c in ("ID", "Concepto", "Beneficiario", "Monto", "Fecha"): self.tree_gastos.heading(c, text=c)
        self.tree_gastos.pack(fill="both", expand=True, padx=10, pady=5)

class DetalleUsuarioWindow(tk.Toplevel):
    def __init__(self, parent, controller, user_data, balance, derechos_df):
        super().__init__(parent)
        self.controller = controller
        self.user_data = user_data
        self.balance = balance
        self.mis_derechos_df = derechos_df # Guardamos los derechos para usarlos en el combo
        
        self.title(f"Expediente RAN: {user_data['IdSujeto']}")
        self.grab_set()
        self.configure(bg="white")
        
        # Centrar la ventana de expediente
        centrar_ventana(self, 1100, 750)

        header = tk.Frame(self, bg="#F2F4F4", pady=10); header.pack(fill='x')
        tk.Label(header, text=user_data['Nombre'].upper(), font=("Arial", 14, "bold"), bg="#F2F4F4", fg="#2C3E50").pack()

        tk.Button(self, text="📋 VER EXPEDIENTE COMPLETO", bg="#1B4F72", fg="white", font=("Arial", 10, "bold"), height=2, command=self.abrir_expediente_completo).pack(fill="x", padx=20, pady=5)
        
        # --- TARJETAS DE SALDO (BOTÓN ELIMINADO) ---
        f_saldos = tk.Frame(self, bg="white", pady=10); f_saldos.pack(fill='x')
        
        f_total = tk.Frame(f_saldos, bg="white", padx=20); f_total.pack(side='left')
        tk.Label(f_total, text="SALDO PENDIENTE TOTAL:", font=("Arial", 9, "bold"), fg="gray", bg="white").pack(anchor='w')
        self.lbl_deuda_total = tk.Label(f_total, text=f"${balance['saldo_final']:,.2f}", font=("Arial", 20, "bold"), fg="#C0392B", bg="white")
        self.lbl_deuda_total.pack(anchor='w')

        # --- 3. PANEL CENTRAL (Contenedor de Tablas y Caja) ---
        main_pane = tk.Frame(self, bg="white") # <--- AHORA SE LLAMA main_pane SIEMPRE
        main_pane.pack(fill='both', expand=True, padx=10)

        # IZQUIERDA: Lista de Derechos
        f_izq = tk.LabelFrame(main_pane, text="Terrenos en posesión", bg="white", padx=5, pady=5, width=450)
        f_izq.pack(side='left', fill='y', expand=False)
        f_izq.pack_propagate(False) 
        
        cols_d = ("ID", "Ubicación", "Certificado")
        self.tr_derechos = ttk.Treeview(f_izq, columns=cols_d, show="headings")
        for c in cols_d: 
            self.tr_derechos.heading(c, text=c)
            self.tr_derechos.column(c, width=120)
        self.tr_derechos.column("ID", width=40)
        self.tr_derechos.pack(fill='both', expand=True)
        
        # Llenar tabla de la izquierda
        for _, r in self.mis_derechos_df.iterrows():
            manzana = r['Manzana'] if r['Manzana'] else "S/N"
            lote = r['NoParcela'] if r['NoParcela'] else "S/N"
            comunidad = r['Comunidad'] if r['Comunidad'] else "---"
            cert = r['NoCertificado'] if r['NoCertificado'] else "S/N"
            
            self.tr_derechos.insert("", "end", values=(r["IdDerecho"], f"{comunidad} M:{manzana} L:{lote}", cert))

        # DERECHA: Caja de Operaciones
        self.f_caja = tk.LabelFrame(main_pane, text="Caja / Operaciones", bg="white", padx=15, pady=10)
        self.f_caja.pack(side='right', fill='both', expand=True, padx=5)

        # Se pasa 'self' como master para evitar colisiones
        self.var_op = tk.StringVar(self, value="Abono")
        
        f_radio = tk.Frame(self.f_caja, bg="white")
        f_radio.pack(fill='x', pady=5)
        tk.Radiobutton(f_radio, text="RECIBIR PAGO", variable=self.var_op, value="Abono", command=self.update_ui, bg="white", font=("Arial", 10, "bold")).pack(side='left', padx=10)
        tk.Radiobutton(f_radio, text="GENERAR CARGO", variable=self.var_op, value="Cargo", command=self.update_ui, bg="white", font=("Arial", 10, "bold")).pack(side='left')

        self.lbl_instruccion = tk.Label(self.f_caja, text="1. Seleccione:", bg="white", fg="#2980B9", font=("Arial", 9, "bold"))
        self.lbl_instruccion.pack(anchor='w', pady=(10,0))
        
        self.c_conc = ttk.Combobox(self.f_caja, state="readonly", font=("Arial", 11))
        self.c_conc.pack(fill='x', pady=5)
        self.c_conc.bind("<<ComboboxSelected>>", self.on_concepto_change)

        self.lbl_list = tk.Label(self.f_caja, text="2. Detalles adicionales:", bg="white")
        self.lbl_list.pack(anchor='w')
        self.lb_opts = tk.Listbox(self.f_caja, selectmode='multiple', height=4, font=("Arial", 10))
        self.lb_opts.pack(fill='x', pady=5)

        self.f_montos = tk.Frame(self.f_caja, bg="white")
        self.f_montos.pack(fill='x', pady=10)
        
        self.lbl_p = tk.Label(self.f_montos, text="Monto ($):", bg="white")
        self.lbl_p.pack(side='left')
        self.e_mp = tk.Entry(self.f_montos, width=12); self.e_mp.pack(side='left', padx=5)
        
        self.lbl_t = tk.Label(self.f_montos, text="Total Deuda ($):", bg="white")
        self.lbl_t.pack(side='left', padx=(15, 0))
        self.e_mt = tk.Entry(self.f_montos, width=12); self.e_mt.pack(side='left', padx=5)

        tk.Button(self.f_caja, text="💾 PROCESAR E IMPRIMIR", bg="#27AE60", fg="white", 
                  font=("Arial", 11, "bold"), height=2, command=self.process).pack(fill='x', pady=15)

        # Flujo de teclado con Enter
        self.c_conc.bind("<Return>", lambda e: self.e_mp.focus_set())
        self.e_mp.bind("<Return>", lambda e: self.process())
        self.e_mt.bind("<Return>", lambda e: self.e_mp.focus_set())

        # --- 4. HISTORIAL (Abajo) ---
        f_h = tk.LabelFrame(self, text="Historial de Movimientos", bg="white")
        f_h.pack(fill='both', expand=True, padx=10, pady=10)
        
        f_btn_h = tk.Frame(f_h, bg="white"); f_btn_h.pack(fill='x')
        tk.Button(f_btn_h, text="🖨️ Reimprimir Seleccionado", command=self.reprint_selected, 
                  bg="#E67E22", fg="white", font=("Arial", 8, "bold")).pack(side='right', padx=5, pady=2)

        self.tr_hist = ttk.Treeview(f_h, columns=("F", "C", "D", "T", "M"), show='headings', height=5)
        for c in ("F", "C", "D", "T", "M"): self.tr_hist.heading(c, text=c)
        self.tr_hist.pack(side='left', fill='both', expand=True)
        
        scroll = ttk.Scrollbar(f_h, orient="vertical", command=self.tr_hist.yview)
        self.tr_hist.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')

        self.update_ui()
        self.load_hist()

    def abrir_expediente_completo(self):
        """ Método de enlace para abrir la nueva ventana de datos personales """
        from view import ExpedienteUsuarioWindow
        # --- CORRECCIÓN: Enviamos self.mis_derechos_df (el DataFrame) en lugar de la tabla visual ---
        ExpedienteUsuarioWindow(self, self.controller, self.user_data, self.balance, self.mis_derechos_df)

    def update_ui(self):
        op = self.var_op.get()
        self.lb_opts.delete(0, tk.END)
        
        if op == "Abono":
            self.lbl_instruccion.config(text="1. Seleccione qué deuda va a pagar:")
            self.lbl_t.pack_forget(); self.e_mt.pack_forget() # Ocultar Total
            self.lbl_p.config(text="Monto a Abonar ($):")
            
            # Cargar deudas reales desde la base de datos
            df_deuda = self.controller.model.obtener_desglose_deuda(self.user_data['IdSujeto'])
            if not df_deuda.empty:
                self.c_conc['values'] = list(df_deuda['Concepto'])
                self.c_conc.current(0)
            else:
                self.c_conc['values'] = ["Abono General"]
                self.c_conc.current(0)
        else:
            self.lbl_instruccion.config(text="1. Seleccione servicio para generar cargo:")
            self.lbl_t.pack(side='left', padx=(10, 0)); self.e_mt.pack(side='left', padx=5)
            self.lbl_p.config(text="Anticipo hoy ($):")
            
            self.c_conc['values'] = ["Aportación Anual", "Maquinaria", "Salón Ejidal", "Venta Terreno", "Otro"]
            self.c_conc.current(0)

        self.on_concepto_change(None)

    def on_concepto_change(self, e=None):
        conc = self.c_conc.get()
        self.lb_opts.delete(0, tk.END)
        anio_actual = datetime.now().year
        
        # MODO ABONO (PAGAR)
        if self.var_op.get() == "Abono":
            df_deuda = self.controller.model.obtener_desglose_deuda(self.user_data['IdSujeto'])
            if not df_deuda.empty and conc in df_deuda['Concepto'].values:
                saldo = df_deuda[df_deuda['Concepto'] == conc]['Saldo'].values[0]
                self.lb_opts.insert(tk.END, f"SALDO PENDIENTE: ${saldo:,.2f}")
                self.e_mp.delete(0, tk.END); self.e_mp.insert(0, str(saldo))
        
        # MODO CARGO (COBRAR)
        else:
            if conc == "Aportación Anual":
                servicios = ["Riego", "Temporal", "Uso Común", "Terreno Urbano"]
                for s in servicios:
                    self.lb_opts.insert(tk.END, f"{s} {anio_actual}")
                    
            elif conc == "Maquinaria":
                maquinas = ["Retroexcavadora", "Tractor", "Rastra"]
                for m in maquinas:
                    self.lb_opts.insert(tk.END, m)
            
            elif conc == "Salón Ejidal":
                self.lb_opts.insert(tk.END, "Renta de Salón")
                self.lb_opts.insert(tk.END, "Depósito de Limpieza")
                
            elif conc == "Venta Terreno":
                for i in self.tr_derechos.get_children():
                    v = self.tr_derechos.item(i)['values']
                    self.lb_opts.insert(tk.END, f"ID:{v[0]} - {v[1]}")

    def process(self):
        c = self.c_conc.get()
        if not c: return
        
        # Helper para validar si un string es convertible a float
        def es_numero_valido(valor_str):
            try:
                limpio = str(valor_str).replace('$','').replace(',','').strip()
                if not limpio: 
                    return True
                float(limpio)
                return True
            except ValueError:
                return False

        # Obtenemos los valores escritos
        m_t_raw = self.e_mt.get().strip() if self.var_op.get() == "Cargo" else self.e_mp.get().strip()
        m_p_raw = self.e_mp.get().strip() or "0"

        # Validamos que los montos sean numéricos
        if not es_numero_valido(m_t_raw) or not es_numero_valido(m_p_raw):
            messagebox.showerror("Atención", "Por favor, ingrese únicamente montos numéricos válidos.")
            return

        # Convertimos a float para las validaciones contables de negocio
        m_t_val = float(m_t_raw.replace('$','').replace(',','').strip() or 0)
        m_p_val = float(m_p_raw.replace('$','').replace(',','').strip() or 0)

        # --- CORRECCIÓN: Obtener deuda pendiente actual de forma segura ---
        deuda_pendiente = 0.0
        if isinstance(self.balance, dict):
            deuda_pendiente = float(self.balance.get('saldo_final', self.balance.get('SaldoTotal', 0)))
        else:
            deuda_pendiente = float(self.balance or 0)

        op = self.var_op.get()
        
        # Validación de cargos (deudas)
        if op == "Cargo":
            if m_t_val <= 0:
                messagebox.showerror("Atención", "Para generar un cargo, el campo 'Total Deuda ($)' es obligatorio y debe ser mayor a $0.00")
                return
            if m_p_val > m_t_val:
                messagebox.showerror("Atención", "El anticipo de hoy no puede ser mayor que la deudad total generada.")
                return

        # --- CORRECCIÓN: EVITAR ABONAR SIN DEUDA O PAGAR DE MÁS ---
        if op == "Abono":
            if deuda_pendiente <= 0:
                messagebox.showerror("Atención", "El ejidatario no tiene deudas pendientes. No se puede registrar un abono.")
                return
            if m_p_val > deuda_pendiente:
                messagebox.showerror("Atención", f"El pago de hoy (${m_p_val:,.2f}) no puede ser mayor que la deuda pendiente (${deuda_pendiente:,.2f}).")
                return

        m_t = m_t_raw
        m_p = m_p_raw
        
        items = [self.lb_opts.get(i) for i in self.lb_opts.curselection()]
        if self.controller.procesar_transaccion_compleja(self.user_data['IdSujeto'], self.var_op.get(), c, items, m_t, m_p, datetime.now()):
            self.destroy()
            self.controller.abrir_detalle_usuario_por_id(self.user_data['IdSujeto'])

    def load_hist(self):
        for i in self.tr_hist.get_children(): self.tr_hist.delete(i)
        df = self.controller.get_historial(self.user_data['IdSujeto'])
        for _, r in df.iterrows(): self.tr_hist.insert('', 'end', values=list(r))

    def reprint_selected(self):
        sel = self.tr_hist.selection()
        if sel: self.controller.reimprimir_transaccion(self.tr_hist.item(sel[0])['values'], self.user_data['IdSujeto'])

# --- FORMULARIOS ---

class RegistroUsuarioForm(tk.Toplevel):
    def __init__(self, parent, controller):
        super().__init__(parent); self.controller = controller; self.title("Alta de Titular RAN"); self.grab_set()
        
        centrar_ventana(self, 400, 550)
        
        tk.Label(self, text="ID SUJETO (RAN):", font=("Arial", 9, "bold")).pack(pady=5)
        self.e_id = tk.Entry(self); self.e_id.pack()
        
        tk.Label(self, text="Nombre(s):").pack(pady=2)
        self.e1 = tk.Entry(self); self.e1.pack()
        
        tk.Label(self, text="Ap. Paterno:").pack(pady=2)
        self.e2 = tk.Entry(self); self.e2.pack()
        
        tk.Label(self, text="Ap. Materno:").pack(pady=2)
        self.e3 = tk.Entry(self); self.e3.pack()
        
        tk.Label(self, text="Género / Sexo:").pack(pady=2)
        self.combo_genero = ttk.Combobox(self, values=["M (Masculino)", "F (Femenino)"], state="readonly")
        self.combo_genero.current(0)
        self.combo_genero.pack(pady=5)
        
        tk.Label(self, text="Calidad Agraria:").pack(pady=2)
        # --- AGREGADO "OTRO" ---
        self.c_cal = ttk.Combobox(self, values=["EJIDATARIO", "POSESIONARIO", "AVECINDADO", "OTRO"], state="readonly"); self.c_cal.current(0); self.c_cal.pack()
        
        tk.Label(self, text="CURP:").pack(pady=2)
        self.e_curp = tk.Entry(self); self.e_curp.pack()
        
        tk.Label(self, text="Teléfono:").pack(pady=2)
        self.e_tel = tk.Entry(self); self.e_tel.pack()
        
        tk.Button(self, text="GUARDAR TITULAR", command=self.save, bg="#27AE60", fg="white", font=("Arial", 10, "bold")).pack(pady=25)
        
        self.e_id.bind("<Return>", lambda e: self.e1.focus_set())
        self.e1.bind("<Return>", lambda e: self.e2.focus_set())
        self.e2.bind("<Return>", lambda e: self.e3.focus_set())
        self.e3.bind("<Return>", lambda e: self.combo_genero.focus_set())
        self.combo_genero.bind("<Return>", lambda e: self.c_cal.focus_set())
        self.c_cal.bind("<Return>", lambda e: self.e_curp.focus_set())
        self.e_curp.bind("<Return>", lambda e: self.e_tel.focus_set())
        self.e_tel.bind("<Return>", lambda e: self.save())
        
        self.e_id.focus_set()

    def save(self):
        raw_id = self.e_id.get().strip()
        nombres = self.e1.get().strip()
        ap_paterno = self.e2.get().strip()
        ap_materno = self.e3.get().strip()
        
        if not raw_id or not nombres or not ap_paterno or not ap_materno:
            messagebox.showwarning("Atención", "Todos los campos obligatorios deben ser llenados")
            return

        try:
            id_numerico = int(raw_id)
            genero_sel = self.combo_genero.get()
            genero = "M" if "M" in genero_sel else "F"
            
            datos = (
                id_numerico, 
                nombres, 
                ap_paterno, 
                ap_materno, 
                self.c_cal.get(), 
                "General", 
                self.e_curp.get().strip(), 
                self.e_tel.get().strip(),
                genero
            )
            
            if self.controller.guardar_sujeto_nuevo(datos):
                self.destroy()
                
        except ValueError:
            messagebox.showerror("Error", "El ID debe ser un número entero (sin letras ni puntos)")
        except Exception as e:
            messagebox.showerror("Error de Base de Datos", f"No se pudo guardar: {e}")

class RegistroTerrenoForm(tk.Toplevel):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.title("Registro de Tierra / Certificado")
        self.grab_set()
        self.configure(bg="#F2F4F4")
        
        centrar_ventana(self, 500, 780)

        # --- VARIABLES ---
        self.var_has_owner = tk.BooleanVar(self, value=False)
        self.var_cert_opcion = tk.StringVar(self, value="nuevo")

        # --- ENCABEZADO ---
        header = tk.Frame(self, bg="#2C3E50", pady=10)
        header.pack(fill='x')
        tk.Label(header, text="ALTA DE DERECHO AGRARIO", fg="white", bg="#2C3E50", font=("Arial", 10, "bold")).pack()

        container = tk.Frame(self, bg="#F2F4F4", padx=20, pady=10)
        container.pack(fill='both', expand=True)

        # --- 1. SECCIÓN: TITULAR ---
        self.f_owner = tk.LabelFrame(container, text="Titular del Derecho", padx=10, pady=10, bg="#F2F4F4")
        self.f_owner.pack(fill='x', pady=5)

        self.chk_dueño = tk.Checkbutton(self.f_owner, text="¿VINCULAR A UN DUEÑO AHORA?", 
                                       variable=self.var_has_owner, 
                                       onvalue=True, offvalue=False,
                                       command=self.refrescar_interfaz,
                                       bg="#F2F4F4", font=("Arial", 9, "bold"), fg="#2980B9")
        self.chk_dueño.pack(anchor='w')

        self.sujetos_data = self.controller.model.obtener_lista_sujetos_simple()
        self.nombres_lista = [f"{s[0]} | {s[1]}" for s in self.sujetos_data]
        
        self.c_sujeto = ttk.Combobox(self.f_owner, values=self.nombres_lista, font=("Arial", 10), state="disabled")
        self.c_sujeto.pack(fill='x', pady=5)
        self.c_sujeto.bind("<KeyRelease>", self.filtrar_sujetos)
        self.c_sujeto.bind("<<ComboboxSelected>>", lambda e: self.cargar_certs_usuario())

        # --- 2. SECCIÓN: CERTIFICADO ---
        self.f_cert = tk.LabelFrame(container, text="Información del Certificado", padx=10, pady=10, bg="#F2F4F4")
        self.f_cert.pack(fill='x', pady=5)

        # --- NUEVO: Menú para elegir Tipo de Certificado (Soporta LOTE URBANO) ---
        tk.Label(self.f_cert, text="Tipo de Certificado:", bg="#F2F4F4").pack(anchor='w', pady=(0,5))
        self.c_tipo_cert = ttk.Combobox(self.f_cert, values=["PARCELARIO", "USO COMÚN", "LOTE URBANO"], state="readonly", font=("Arial", 10))
        self.c_tipo_cert.current(0)
        self.c_tipo_cert.pack(fill='x', pady=5)

        self.rb_nuevo = tk.Radiobutton(self.f_cert, text="Nuevo Certificado (Manual)", 
                                       variable=self.var_cert_opcion, value="nuevo", 
                                       command=self.refrescar_interfaz, bg="#F2F4F4")
        self.rb_nuevo.pack(anchor='w')
        self.e_cert_nuevo = tk.Entry(self.f_cert, font=("Arial", 10))
        self.e_cert_nuevo.pack(fill='x', pady=2)
        self.e_cert_nuevo.insert(0, "S/N")

        self.rb_existente = tk.Radiobutton(self.f_cert, text="Usar Certificado registrado", 
                                          variable=self.var_cert_opcion, value="existente", 
                                          command=self.refrescar_interfaz, bg="#F2F4F4", state="disabled")
        self.rb_existente.pack(anchor='w')
        self.c_cert_exist = ttk.Combobox(self.f_cert, state="disabled", font=("Arial", 10))
        self.c_cert_exist.pack(fill='x', pady=2)

        # --- 3. UBICACIÓN ---
        self.f_loc = tk.LabelFrame(container, text="Ubicación y Medida", padx=10, pady=10, bg="#F2F4F4")
        self.f_loc.pack(fill='x', pady=5)

        tk.Label(self.f_loc, text="Comunidad:", bg="#F2F4F4").pack(anchor='w')
        comus = self.controller.model.get_catalogo_completo("CatComunidades")
        self.comus_map = {c[1]: c[0] for c in comus}
        
        self.c_comu = ttk.Combobox(self.f_loc, values=list(self.comus_map.keys()), state="readonly")
        self.c_comu.pack(fill='x', pady=5)

        # Reincorporación física de Manzana
        f_grid = tk.Frame(self.f_loc, bg="#F2F4F4")
        f_grid.pack(fill='x')
        tk.Label(f_grid, text="Manzana (Opcional):", bg="#F2F4F4").grid(row=0, column=0, sticky='w')
        self.e_mza = tk.Entry(f_grid, width=15)
        self.e_mza.grid(row=1, column=0, padx=(0,10), pady=5)
        self.e_mza.insert(0, "0")
        
        tk.Label(f_grid, text="Lote:", bg="#F2F4F4").grid(row=0, column=1, sticky='w')
        self.e_lote = tk.Entry(f_grid, width=15)
        self.e_lote.grid(row=1, column=1, pady=5)

        # --- NUEVO: Campo interactivo para Acto Jurídico ---
        tk.Label(self.f_loc, text="Acto Jurídico:", bg="#F2F4F4").pack(anchor='w', pady=(5,0))
        opciones_acto = ["ADDAT", "ENAJENACIÓN DE DERECHOS", "CESIÓN DE DERECHOS", "SENTENCIAS", "TRANSMISIÓN DE DERECHOS", "S/N"]
        self.c_acto = ttk.Combobox(self.f_loc, values=opciones_acto, font=("Arial", 10))
        self.c_acto.set("ADDAT")
        self.c_acto.pack(fill='x', pady=5)

        tk.Label(self.f_loc, text="Superficie / Cantidad:", bg="#F2F4F4").pack(anchor='w')
        f_med = tk.Frame(self.f_loc, bg="#F2F4F4")
        f_med.pack(fill='x')
        self.e_cant = tk.Entry(f_med, width=15)
        self.e_cant.pack(side='left')
        self.e_cant.insert(0, "0.0")
        self.c_unid = ttk.Combobox(f_med, values=["m2", "Hectáreas"], state="readonly", width=12)
        self.c_unid.current(0)
        self.c_unid.pack(side='left', padx=10)

        # Botón Final
        tk.Button(self, text="💾 REGISTRAR DERECHO", bg="#27AE60", fg="white", 
                  font=("Arial", 11, "bold"), height=2, command=self.save).pack(side='bottom', fill='x', padx=40, pady=20)

        # Flujo de teclado con Enter
        self.e_cert_nuevo.bind("<Return>", lambda e: self.c_comu.focus_set())
        self.c_comu.bind("<Return>", lambda e: self.e_mza.focus_set())
        self.e_mza.bind("<Return>", lambda e: self.e_lote.focus_set())
        self.e_lote.bind("<Return>", lambda e: self.c_acto.focus_set())
        self.c_acto.bind("<Return>", lambda e: self.e_cant.focus_set())
        self.e_cant.bind("<Return>", lambda e: self.c_unid.focus_set())
        self.c_unid.bind("<Return>", lambda e: self.save())

        self.refrescar_interfaz() 

    def refrescar_interfaz(self):
        if self.var_has_owner.get():
            self.c_sujeto.config(state="normal")
            self.rb_existente.config(state="normal")
        else:
            self.c_sujeto.config(state="disabled")
            self.rb_existente.config(state="disabled")
            self.var_cert_opcion.set("nuevo")

        if self.var_cert_opcion.get() == "nuevo":
            self.e_cert_nuevo.config(state="normal")
            self.c_cert_exist.config(state="disabled")
        else:
            self.e_cert_nuevo.config(state="disabled")
            self.c_cert_exist.config(state="readonly")
            self.cargar_certs_usuario()

    def filtrar_sujetos(self, event):
        val = self.c_sujeto.get().lower()
        filtrados = [n for n in self.nombres_lista if val in n.lower()]
        self.c_sujeto['values'] = filtrados
        self.c_sujeto.event_generate('<Down>')

    def cargar_certs_usuario(self):
        try:
            id_s = int(self.c_sujeto.get().split('|')[0].strip())
            certs = self.controller.model.obtener_certificados_unicos_sujeto(id_s)
            self.c_cert_exist['values'] = certs if certs else ["Sin certificados previos"]
            if certs: self.c_cert_exist.current(0)
        except: 
            pass

    def save(self):
        try:
            id_s = int(self.c_sujeto.get().split('|')[0].strip()) if self.var_has_owner.get() else None
            no_cert = self.e_cert_nuevo.get() if self.var_cert_opcion.get() == "nuevo" else self.c_cert_exist.get()
            mza = self.e_mza.get().strip() or "0"
            acto = self.c_acto.get().strip() or "ADDAT"
            tipo_cert = self.c_tipo_cert.get()

            datos = (id_s, no_cert, tipo_cert, self.e_lote.get().strip(), acto, 
                     self.comus_map[self.c_comu.get()], float(self.e_cant.get() or 0), self.c_unid.get(), mza)
            if self.controller.registrar_derecho_nuevo(datos): 
                self.destroy()
        except Exception as e: 
            messagebox.showerror("Error", f"Revise los campos: {e}")

class RegistroGastoForm(tk.Toplevel):
    def __init__(self, parent, controller):
        super().__init__(parent); self.controller = controller; self.title("Salida de Caja"); self.grab_set()
        
        # Centrar el egreso
        centrar_ventana(self, 350, 450)
        
        tk.Label(self, text="Concepto:").pack(); self.e1 = tk.Entry(self); self.e1.pack(fill='x', padx=20)
        tk.Label(self, text="Pagado A:").pack(); self.e2 = tk.Entry(self); self.e2.pack(fill='x', padx=20)
        tk.Label(self, text="Monto ($):").pack(); self.e3 = tk.Entry(self); self.e3.pack(fill='x', padx=20)
        tk.Label(self, text="Detalles:").pack(); self.e5 = tk.Entry(self); self.e5.pack(fill='x', padx=20)
        tk.Button(self, text="REGISTRAR EGRESO", bg="#D32F2F", fg="white", command=self.save).pack(pady=20)
        
        # Flujo de teclado con Enter
        self.e1.bind("<Return>", lambda e: self.e2.focus_set())
        self.e2.bind("<Return>", lambda e: self.e3.focus_set())
        self.e3.bind("<Return>", lambda e: self.e5.focus_set())
        self.e5.bind("<Return>", lambda e: self.save())
        
        self.e1.focus_set()

    def save(self):
        # 1. Validar solo la conversión de número
        try:
            monto = float(self.e3.get().strip())
        except ValueError:
            messagebox.showerror("!", "Monto inválido. Ingrese solo números.")
            return

        # 2. Procesar la llamada (si falla la BD o el PDF, el error real saldrá en la terminal)
        d = (self.e1.get(), self.e2.get(), monto, self.controller.usuario_actual_app, self.e5.get())
        if self.controller.registrar_gasto_completo(d): 
            self.destroy()


class RegistroDonativoForm(tk.Toplevel):
    def __init__(self, parent, controller):
        super().__init__(parent); self.controller = controller; self.title("Donativo Recibido"); self.grab_set()
        
        # Centrar el donativo
        centrar_ventana(self, 350, 400)
        
        # --- CORRECCIÓN DE ETIQUETAS: El Ejido es quien dona, el otro recibe ---
        tk.Label(self, text="Beneficiario / Recibe (Nombre):").pack(pady=2) # Antes decía "Benefactor"
        self.e_1 = tk.Entry(self); self.e_1.pack(fill='x', padx=20)
        
        tk.Label(self, text="Concepto / Motivo:").pack(pady=2) # Antes decía "Motivo/Recibe"
        self.e_2 = tk.Entry(self); self.e_2.pack(fill='x', padx=20)
        
        tk.Label(self, text="Monto ($):").pack(pady=2)
        self.e_3 = tk.Entry(self); self.e_3.pack(fill='x', padx=20)
        
        tk.Label(self, text="Detalles adicionales:").pack(pady=2)
        self.e_4 = tk.Entry(self); self.e_4.pack(fill='x', padx=20)
        
        tk.Button(self, text="GUARDAR", command=self.save, bg="#2980B9", fg="white", font=("Arial", 10, "bold")).pack(pady=20)
        
        # Flujo de teclado con Enter
        self.e_1.bind("<Return>", lambda e: self.e_2.focus_set())
        self.e_2.bind("<Return>", lambda e: self.e_3.focus_set())
        self.e_3.bind("<Return>", lambda e: self.e_4.focus_set())
        self.e_4.bind("<Return>", lambda e: self.save())
        
        self.e_1.focus_set()

    def save(self):
        try:
            monto = float(self.e_3.get().strip())
        except ValueError:
            messagebox.showerror("!", "Monto inválido. Ingrese solo números.")
            return

        d = (self.e_1.get(), self.e_2.get(), monto, self.e_4.get())
        if self.controller.registrar_donativo_completo(d): 
            self.destroy()


# --- REEMPLAZO COMPLETO EN view.py ---
class VentaTerrenoWindow(tk.Toplevel):
    def __init__(self, parent, controller, t_info, users):
        super().__init__(parent)
        self.controller = controller
        self.tid = t_info[0] # ID del Derecho
        self.title("Venta de Lote / Parcela")
        self.grab_set()
        
        centrar_ventana(self, 450, 600)
        
        tk.Label(self, text=f"VENTA DE DERECHO ID: {self.tid}", font=("Arial", 12, "bold"), fg="#1B4F72").pack(pady=10)
        
        # Guardar lista de usuarios para el autofiltrado
        self.map_u = {n: i for i, n in users}
        self.nombres_lista = sorted([str(k) for k in self.map_u.keys() if k])

        # 1. SELECCIONAR COMPRADOR CON FILTRADO INTERACTIVO
        tk.Label(self, text="Seleccionar Comprador (Escribe para buscar):", font=("Arial", 9, "bold")).pack(anchor='w', padx=20)
        self.c_u = ttk.Combobox(self, values=self.nombres_lista, font=("Arial", 10))
        self.c_u.pack(fill='x', padx=20, pady=5)
        self.c_u.bind("<KeyRelease>", self.filtrar_compradores)

        # 2. CAPTURAR CERTIFICADO NUEVO
        tk.Label(self, text="Número de Certificado asignado:", font=("Arial", 9, "bold")).pack(anchor='w', padx=20, pady=(5,0))
        self.e_cert = tk.Entry(self, font=("Arial", 10))
        self.e_cert.insert(0, "S/N")
        self.e_cert.pack(fill='x', padx=20, pady=5)

        # 3. PRECIO Y ANTICIPO
        tk.Label(self, text="Precio Final de Venta ($):", font=("Arial", 9, "bold")).pack(anchor='w', padx=20, pady=(5,0))
        self.e_pr = tk.Entry(self, font=("Arial", 10))
        self.e_pr.pack(fill='x', padx=20, pady=5)
        
        tk.Label(self, text="Anticipo hoy ($):", font=("Arial", 9, "bold")).pack(anchor='w', padx=20, pady=(5,0))
        self.e_an = tk.Entry(self, font=("Arial", 10))
        self.e_an.insert(0, "0")
        self.e_an.pack(fill='x', padx=20, pady=5)

        tk.Label(self, text="Acto Jurídico de la transacción:", font=("Arial", 9, "bold")).pack(anchor='w', padx=20, pady=(5,0))
        opciones_acto = ["ADDAT", "ENAJENACIÓN DE DERECHOS", "CESIÓN DE DERECHOS", "SENTENCIAS", "TRANSMISIÓN DE DERECHOS"]
        self.c_acto = ttk.Combobox(self, values=opciones_acto, state="readonly", font=("Arial", 10))
        self.c_acto.current(1) # ENAJENACIÓN DE DERECHOS por defecto
        self.c_acto.pack(fill='x', padx=20, pady=5)
        
        tk.Button(self, text="💾 CONFIRMAR VENTA", bg="#27AE60", fg="white", font=("Arial", 10, "bold"), height=2, command=self.confirm).pack(fill='x', padx=20, pady=25)

        # Enlaces de teclado (Enter)
        self.c_u.bind("<Return>", lambda e: self.e_cert.focus_set())
        self.e_cert.bind("<Return>", lambda e: self.e_pr.focus_set())
        self.e_pr.bind("<Return>", lambda e: self.e_an.focus_set())
        self.e_an.bind("<Return>", lambda e: self.confirm())

    def filtrar_compradores(self, event):
        # Ignoramos teclas de navegación
        if event.keysym in ("Up", "Down", "Left", "Right", "Return", "Tab", "Shift_L", "Shift_R", "Control_L", "Control_R"):
            return

        val = self.c_u.get().lower()
        posicion_cursor = self.c_u.index(tk.INSERT) # Guardamos la posición del cursor de texto
        
        # Filtramos la lista de nombres
        filtrados = [n for n in self.nombres_lista if val in n.lower()]
        self.c_u['values'] = filtrados # Actualizamos las opciones en segundo plano
        
        # Mantenemos el foco del teclado y restauramos el cursor exactamente donde estaba
        self.c_u.focus()
        self.c_u.icursor(posicion_cursor)

    def confirm(self):
        u = self.c_u.get()
        no_cert = self.e_cert.get().strip()
        precio = self.e_pr.get().strip()
        anticipo = self.e_an.get().strip()
        acto = self.c_acto.get() # <-- NUEVO
        
        if u in self.map_u:
            # Mandamos el octavo parámetro 'acto'
            self.controller.procesar_venta_terreno(self.tid, self.map_u[u], precio, anticipo, "Entregado", self, no_cert, acto)
        else:
            messagebox.showerror("Error", "Seleccione un comprador válido de la lista.")


class TraspasoTerrenoWindow(tk.Toplevel):
    def __init__(self, parent, controller, t_info, users):
        super().__init__(parent)
        self.controller = controller
        self.tid = t_info[0] # ID del Derecho
        self.title("Traspaso de Derechos Agrarios")
        self.grab_set()
        self.configure(bg="#F2F4F4")
        
        # Centrar traspaso
        centrar_ventana(self, 450, 550)

        tk.Label(self, text=f"TRASPASAR DERECHO ID: {self.tid}", font=("Arial", 11, "bold"), fg="#C0392B", bg="#F2F4F4").pack(pady=15)
        
        # Datos informativos
        f_info = tk.Frame(self, bg="#D5DBDB", padx=10, pady=10)
        f_info.pack(fill='x', padx=20)
        tk.Label(f_info, text=f"Titular Actual: {t_info[7]}", font=("Arial", 10, "italic"), bg="#D5DBDB").pack()
        tk.Label(f_info, text=f"Ubicación: {t_info[1]} | Parcela: {t_info[3]}", font=("Arial", 9), bg="#D5DBDB").pack()

        # Selección de Nuevo Dueño con Autofiltro
        tk.Label(self, text="NUEVO TITULAR (Escribe para buscar):", font=("Arial", 9, "bold"), bg="#F2F4F4").pack(pady=(15, 0))
        self.map_u = {n: i for i, n in users}
        self.nombres_lista = sorted([str(k) for k in self.map_u.keys() if k])
        self.c_u = ttk.Combobox(self, values=self.nombres_lista, font=("Arial", 10))
        self.c_u.pack(fill='x', padx=30, pady=5)
        
        # Vinculamos el evento para el autofiltrado de Traspaso
        self.c_u.bind("<KeyRelease>", self.filtrar_compradores)

        # MOTIVO DE TRASPASO
        tk.Label(self, text="MOTIVO DEL TRÁMITE:", font=("Arial", 9, "bold"), bg="#F2F4F4").pack(pady=(10, 0))
        opciones_motivo = [
            "Compra-Venta (Enajenación)", 
            "Herencia (Sucesión)", 
            "Donación", 
            "Cesión de Derechos", 
            "Permuta", 
            "Sentencia Judicial"
        ]
        self.c_motivo = ttk.Combobox(self, values=opciones_motivo, state="readonly", font=("Arial", 10))
        self.c_motivo.current(0) # Selecciona el primero por defecto
        self.c_motivo.pack(fill='x', padx=30, pady=5)

        # Costo del trámite
        tk.Label(self, text="COSTO POR TRÁMITE ($):", font=("Arial", 9, "bold"), bg="#F2F4F4").pack(pady=(10, 0))
        self.e_c = tk.Entry(self, font=("Arial", 10), justify='center')
        self.e_c.insert(0, "0.0")
        self.e_c.pack(pady=5)

        # Botón Confirmar
        tk.Button(self, text="✅ CONFIRMAR TRASPASO", bg="#E67E22", fg="white", 
                  font=("Arial", 10, "bold"), height=2, command=self.confirm).pack(fill='x', padx=30, pady=30)

        # Flujo de teclado con Enter
        self.c_u.bind("<Return>", lambda e: self.c_motivo.focus_set())
        self.c_motivo.bind("<Return>", lambda e: self.e_c.focus_set())
        self.e_c.bind("<Return>", lambda e: self.confirm())

    def filtrar_compradores(self, event):
        # Ignoramos teclas especiales de navegación
        if event.keysym in ("Up", "Down", "Left", "Right", "Return", "Tab", "Shift_L", "Shift_R", "Control_L", "Control_R"):
            return

        val = self.c_u.get().lower()
        posicion_cursor = self.c_u.index(tk.INSERT)
        
        filtrados = [n for n in self.nombres_lista if val in n.lower()]
        self.c_u['values'] = filtrados
        
        self.c_u.focus()
        self.c_u.icursor(posicion_cursor)

    def confirm(self):
        u_nuevo_nom = self.c_u.get()
        motivo = self.c_motivo.get()
        costo = self.e_c.get()
        
        if u_nuevo_nom in self.map_u:
            # Obtenemos nombre del anterior desde la info de la tabla (t_info[7])
            anterior_nom = self.master.tree_terrenos.item(self.master.tree_terrenos.selection()[0])['values'][7]
            
            # Mandamos al controlador
            self.controller.procesar_traspaso(
                self.tid, 
                self.map_u[u_nuevo_nom], 
                anterior_nom, 
                u_nuevo_nom, 
                motivo, 
                costo, 
                self
            )
        else:
            messagebox.showerror("Error", "Seleccione un usuario válido de la lista.")
# --- NUEVO DIÁLOGO: VENTANA DE REPORTES UNIFICADA ---

class ReportesWindow(tk.Toplevel):
    def __init__(self, parent, controller, tipo_inicial="Pagos (Ingresos)"):
        super().__init__(parent)
        self.controller = controller
        self.title("Generación de Reportes Financieros")
        self.grab_set()
        self.configure(bg="#F2F4F4")
        
        # Centrar la ventana de reportes
        centrar_ventana(self, 400, 350)
        
        # Encabezado
        header = tk.Frame(self, bg="#2C3E50", pady=10)
        header.pack(fill='x')
        tk.Label(header, text="REPORTE DE CAJA Y MOVIMIENTOS", fg="white", bg="#2C3E50", font=("Arial", 11, "bold")).pack()
        
        container = tk.Frame(self, bg="#F2F4F4", padx=20, pady=15)
        container.pack(fill='both', expand=True)
        
        # 1. Tipo de Reporte
        tk.Label(container, text="Tipo de Reporte:", font=("Arial", 9, "bold"), bg="#F2F4F4").pack(anchor='w', pady=2)
        self.c_tipo = ttk.Combobox(container, values=["Pagos (Ingresos)", "Gastos (Egresos)", "Donativos"], state="readonly", font=("Arial", 10))
        self.c_tipo.pack(fill='x', pady=5)
        
        # Autoselección inicial según la pestaña desde donde se invocó
        self.c_tipo.set(tipo_inicial)
            
        # 2. Selección de Plazo (Hoy vs Rango)
        self.var_plazo = tk.StringVar(value="rango")
        f_plazo = tk.Frame(container, bg="#F2F4F4")
        f_plazo.pack(fill='x', pady=10)
        
        tk.Radiobutton(f_plazo, text="Del día de hoy", variable=self.var_plazo, value="hoy", command=self.toggle_fechas, bg="#F2F4F4", font=("Arial", 9)).pack(side='left', padx=10)
        tk.Radiobutton(f_plazo, text="Rango de fechas", variable=self.var_plazo, value="rango", command=self.toggle_fechas, bg="#F2F4F4", font=("Arial", 9)).pack(side='left', padx=10)
        
        # 3. Campos de Fechas (DateEntry)
        self.f_fechas = tk.Frame(container, bg="#F2F4F4")
        self.f_fechas.pack(fill='x', pady=5)
        
        # Fecha Inicio
        f_ini = tk.Frame(self.f_fechas, bg="#F2F4F4")
        f_ini.pack(side='left', expand=True, fill='x')
        tk.Label(f_ini, text="Fecha Inicio:", bg="#F2F4F4", font=("Arial", 8)).pack(anchor='w')
        self.de_inicio = DateEntry(f_ini, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.de_inicio.pack(pady=2, fill='x')
        
        # Fecha Fin
        f_fin = tk.Frame(self.f_fechas, bg="#F2F4F4")
        f_fin.pack(side='left', expand=True, fill='x', padx=(10, 0))
        tk.Label(f_fin, text="Fecha Fin:", bg="#F2F4F4", font=("Arial", 8)).pack(anchor='w')
        self.de_fin = DateEntry(f_fin, width=12, background='darkblue', foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.de_fin.pack(pady=2, fill='x')
        
        # Botón de Generar
        tk.Button(container, text="📊 GENERAR REPORTE", bg="#2980B9", fg="white", 
                  font=("Arial", 11, "bold"), height=2, command=self.generar).pack(fill='x', pady=20)
        
        # Flujo de teclado con Enter
        self.c_tipo.bind("<Return>", lambda e: self.de_inicio.focus_set())
        self.de_inicio.bind("<Return>", lambda e: self.de_fin.focus_set())
        self.de_fin.bind("<Return>", lambda e: self.generar())
        
    def toggle_fechas(self):
        if self.var_plazo.get() == "hoy":
            self.de_inicio.configure(state='disabled')
            self.de_fin.configure(state='disabled')
        else:
            self.de_inicio.configure(state='normal')
            self.de_fin.configure(state='normal')
            
    def generar(self):
        tipo = self.c_tipo.get()
        
        if self.var_plazo.get() == "hoy":
            fecha_ini = datetime.now().strftime("%Y-%m-%d")
            fecha_fin = datetime.now().strftime("%Y-%m-%d")
        else:
            fecha_ini = self.de_inicio.get_date().strftime("%Y-%m-%d")
            fecha_fin = self.de_fin.get_date().strftime("%Y-%m-%d")
            
        if fecha_ini > fecha_fin:
            messagebox.showerror("Error de Rango", "La fecha de inicio no puede ser posterior a la fecha de fin.")
            return
            
        # --- VERIFICACIÓN SEGURA CON hasattr ---
        # Esto evita capturar errores internos del controlador que confundan la depuración
        if hasattr(self.controller, "generar_reporte_financiero"):
            self.controller.generar_reporte_financiero(tipo, fecha_ini, fecha_fin)
            self.destroy()
        else:
            messagebox.showerror("Error de Conexión", 
                                 "El controlador aún no tiene implementado el método 'generar_reporte_financiero(tipo, f_inicio, f_fin)'.")
            

class EditarTerrenoWindow(tk.Toplevel):
    def __init__(self, parent, controller, vals, comunidades, users):
        super().__init__(parent)
        self.controller = controller
        
        # --- NUEVOS ÍNDICES AJUSTADOS (Con Manzana de vuelta) ---
        # vals: 0:ID, 1:Comunidad, 2:NoCertificado, 3:Manzana, 4:Lote, 5:Medida, 6:Precio, 7:Estado, 8:Dueño, 9:ActoJuridico
        self.id_derecho = vals[0]
        self.title(f"Editar Terreno ID: {self.id_derecho}")
        self.grab_set()
        centrar_ventana(self, 450, 620)
        
        tk.Label(self, text=f"EDITAR DATOS - DERECHO ID: {self.id_derecho}", font=("Arial", 11, "bold"), fg="#1B4F72").pack(pady=10)
        
        # 1. Comunidad
        tk.Label(self, text="Comunidad:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30)
        self.c_comu = ttk.Combobox(self, values=comunidades, state="readonly", font=("Arial", 10))
        self.c_comu.set(vals[1])
        self.c_comu.pack(fill='x', padx=30, pady=3)
        
        # 2. Titular / Dueño
        tk.Label(self, text="Titular / Dueño (Escribe para buscar o vacía para dejar Disponible):", font=("Arial", 9, "bold")).pack(anchor='w', padx=30, pady=(3,0))
        self.map_u = {n: i for i, n in users}
        self.nombres_lista = sorted([str(k) for k in self.map_u.keys() if k])
        self.c_sujeto = ttk.Combobox(self, values=self.nombres_lista, font=("Arial", 10))
        dueño_actual = str(vals[8]).strip()
        if dueño_actual != "---" and dueño_actual != "":
            self.c_sujeto.set(dueño_actual)
        self.c_sujeto.pack(fill='x', padx=30, pady=3)
        self.c_sujeto.bind("<KeyRelease>", self.filtrar_compradores)

        # 3. Número de Certificado
        tk.Label(self, text="Número de Certificado:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30, pady=(3,0))
        self.e_cert = tk.Entry(self, font=("Arial", 10))
        self.e_cert.insert(0, str(vals[2]))
        self.e_cert.pack(fill='x', padx=30, pady=3)

        # 4. Manzana (RESTAURADO FISICAMENTE)
        tk.Label(self, text="Manzana (Opcional):", font=("Arial", 9, "bold")).pack(anchor='w', padx=30, pady=(3,0))
        self.e_mza = tk.Entry(self, font=("Arial", 10))
        self.e_mza.insert(0, str(vals[3]))
        self.e_mza.pack(fill='x', padx=30, pady=3)
        
        # 5. No Parcela / Lote
        tk.Label(self, text="No. Parcela / Lote:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30, pady=(3,0))
        self.e_lote = tk.Entry(self, font=("Arial", 10))
        self.e_lote.insert(0, str(vals[4]))
        self.e_lote.pack(fill='x', padx=30, pady=3)
        
        # 6. Medidas (Cantidad y Unidad)
        medida_str = str(vals[5]).strip()
        partes = medida_str.split()
        med_cant = partes[0] if len(partes) > 0 else "0.0"
        med_un = partes[1] if len(partes) > 1 else "M2"
        
        tk.Label(self, text="Superficie / Medida (Cantidad):", font=("Arial", 9, "bold")).pack(anchor='w', padx=30, pady=(3,0))
        self.e_cant = tk.Entry(self, font=("Arial", 10))
        self.e_cant.insert(0, med_cant)
        self.e_cant.pack(fill='x', padx=30, pady=3)
        
        tk.Label(self, text="Unidad de Medida:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30, pady=(3,0))
        self.c_un = ttk.Combobox(self, values=["M2", "Hectáreas", "Solar"], state="readonly", font=("Arial", 10))
        self.c_un.set(med_un)
        self.c_un.pack(fill='x', padx=30, pady=3)
        
        # 7. Estatus de Venta
        tk.Label(self, text="Estatus de Venta:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30, pady=(3,0))
        self.c_est = ttk.Combobox(self, values=["Disponible", "Vendido", "En Proceso de Cesión"], state="readonly", font=("Arial", 10))
        self.c_est.set(vals[7])
        self.c_est.pack(fill='x', padx=30, pady=3)
        
        # 8. Acto Jurídico
        tk.Label(self, text="Acto Jurídico:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30, pady=(3,0))
        opciones_acto = ["ADDAT", "ENAJENACIÓN DE DERECHOS", "CESIÓN DE DERECHOS", "SENTENCIAS", "TRANSMISIÓN DE DERECHOS", "S/N"]
        self.c_acto = ttk.Combobox(self, values=opciones_acto, font=("Arial", 10))
        self.c_acto.set(str(vals[9]))
        self.c_acto.pack(fill='x', padx=30, pady=3)
        
        # Botón Guardar
        tk.Button(self, text="💾 GUARDAR CAMBIOS", bg="#1B4F72", fg="white", font=("Arial", 10, "bold"), height=2, command=self.save).pack(fill='x', padx=30, pady=15)

        # Enlaces de Enter actualizados (Saltando por manzana de nuevo)
        self.c_comu.bind("<Return>", lambda e: self.c_sujeto.focus_set())
        self.c_sujeto.bind("<Return>", lambda e: self.e_cert.focus_set())
        self.e_cert.bind("<Return>", lambda e: self.e_mza.focus_set())
        self.e_mza.bind("<Return>", lambda e: self.e_lote.focus_set())
        self.e_lote.bind("<Return>", lambda e: self.e_cant.focus_set())
        self.e_cant.bind("<Return>", lambda e: self.c_un.focus_set())
        self.c_un.bind("<Return>", lambda e: self.c_est.focus_set())
        self.c_est.bind("<Return>", lambda e: self.c_acto.focus_set())
        self.c_acto.bind("<Return>", lambda e: self.save())

    def filtrar_compradores(self, event):
        if event.keysym in ("Up", "Down", "Left", "Right", "Return", "Tab", "Shift_L", "Shift_R", "Control_L", "Control_R"):
            return

        val = self.c_sujeto.get().lower()
        posicion_cursor = self.c_sujeto.index(tk.INSERT)
        
        filtrados = [n for n in self.nombres_lista if val in n.lower()]
        self.c_sujeto['values'] = filtrados
        
        self.c_sujeto.focus()
        self.c_sujeto.icursor(posicion_cursor)

    def save(self):
        comu = self.c_comu.get()
        dueño = self.c_sujeto.get().strip()
        cert = self.e_cert.get().strip()
        mza = self.e_mza.get().strip() or "0"
        lote = self.e_lote.get().strip()
        cant = self.e_cant.get().strip()
        unidad = self.c_un.get()
        estatus = self.c_est.get()
        acto = self.c_acto.get().strip()
        
        self.controller.procesar_edicion_terreno(
            self.id_derecho, comu, dueño, mza, lote, cant, unidad, estatus, acto, cert, self, self.map_u
        )

    def filtrar_compradores(self, event):
        if event.keysym in ("Up", "Down", "Left", "Right", "Return", "Tab", "Shift_L", "Shift_R", "Control_L", "Control_R"):
            return

        val = self.c_sujeto.get().lower()
        posicion_cursor = self.c_sujeto.index(tk.INSERT)
        
        filtrados = [n for n in self.nombres_lista if val in n.lower()]
        self.c_sujeto['values'] = filtrados
        
        self.c_sujeto.focus()
        self.c_sujeto.icursor(posicion_cursor)

    def save(self):
        comu = self.c_comu.get()
        dueño = self.c_sujeto.get().strip()
        cert = self.e_cert.get().strip()
        lote = self.e_lote.get().strip()
        cant = self.e_cant.get().strip()
        unidad = self.c_un.get()
        estatus = self.c_est.get()
        acto = self.c_acto.get().strip()
        
        # --- CORRECCIÓN: Pasamos "0" fijo como valor de manzana ---
        self.controller.procesar_edicion_terreno(
            self.id_derecho, comu, dueño, "0", lote, cant, unidad, estatus, acto, cert, self, self.map_u
        )

class ExpedienteUsuarioWindow(tk.Toplevel):
    def __init__(self, parent, controller, user_data, balance, derechos):
        super().__init__(parent)
        self.controller = controller
        
        self.id_sujeto = user_data.get("IdSujeto", "S/N")
        nombre_completo = user_data.get("NombreCompleto", "---")
        
        # Extraer el valor numérico del balance de forma segura
        balance_val = 0.0
        if isinstance(balance, dict):
            for key in ['balance', 'saldo', 'total', 'Balance', 'Saldo', 'Monto']:
                if key in balance:
                    try:
                        balance_val = float(balance[key])
                        break
                    except:
                        pass
        else:
            try:
                balance_val = float(balance)
            except:
                balance_val = 0.0
        
        self.title(f"Expediente de Datos - ID: {self.id_sujeto}")
        self.grab_set()
        
        # --- CORRECCIÓN VISUAL: Reducido a 300 de altura por remover la tabla redundante ---
        centrar_ventana(self, 600, 300)
        self.configure(bg="#F2F4F4")
        
        # 1. ENCABEZADO PRINCIPAL
        tk.Label(
            self, text="EXPEDIENTE DE DATOS PERSONALES", font=("Arial", 11, "bold"), 
            fg="#1B4F72", bg="#F2F4F4"
        ).pack(pady=10)
        
        # 2. CUADRO DE DATOS PERSONALES
        f_datos = tk.LabelFrame(self, text=" Información Personal ", bg="#F2F4F4", font=("Arial", 9, "bold"), fg="#1B4F72")
        f_datos.pack(fill="x", padx=20, pady=5)
        
        # ID y Género
        tk.Label(f_datos, text="ID SUJETO:", font=("Arial", 9, "bold"), bg="#F2F4F4").grid(row=0, column=0, sticky='w', padx=15, pady=5)
        tk.Label(f_datos, text=str(self.id_sujeto), font=("Arial", 10), bg="#F2F4F4").grid(row=0, column=1, sticky='w', pady=5)
        
        tk.Label(f_datos, text="GÉNERO:", font=("Arial", 9, "bold"), bg="#F2F4F4").grid(row=0, column=2, sticky='w', padx=15, pady=5)
        tk.Label(f_datos, text=str(user_data.get("Genero", "M")), font=("Arial", 10), bg="#F2F4F4").grid(row=0, column=3, sticky='w', pady=5)
        
        # Nombre Completo
        tk.Label(f_datos, text="NOMBRE:", font=("Arial", 9, "bold"), bg="#F2F4F4").grid(row=1, column=0, sticky='w', padx=15, pady=5)
        tk.Label(f_datos, text=nombre_completo.upper(), font=("Arial", 10, "bold"), bg="#F2F4F4").grid(row=1, column=1, columnspan=3, sticky='w', pady=5)
        
        # Calidad Agraria y Teléfono
        tk.Label(f_datos, text="CALIDAD:", font=("Arial", 9, "bold"), bg="#F2F4F4").grid(row=2, column=0, sticky='w', padx=15, pady=5)
        tk.Label(f_datos, text=str(user_data.get("CalidadAgraria", "---")), font=("Arial", 10), bg="#F2F4F4").grid(row=2, column=1, sticky='w', pady=5)
        
        tk.Label(f_datos, text="TELÉFONO:", font=("Arial", 9, "bold"), bg="#F2F4F4").grid(row=2, column=2, sticky='w', padx=15, pady=5)
        tk.Label(f_datos, text=str(user_data.get("Telefono", "---") or "S/N"), font=("Arial", 10), bg="#F2F4F4").grid(row=2, column=3, sticky='w', pady=5)
        
        # CURP y Balance
        tk.Label(f_datos, text="CURP:", font=("Arial", 9, "bold"), bg="#F2F4F4").grid(row=3, column=0, sticky='w', padx=15, pady=5)
        tk.Label(f_datos, text=str(user_data.get("CURP", "---") or "S/N"), font=("Arial", 10), bg="#F2F4F4").grid(row=3, column=1, sticky='w', pady=5)
        
        tk.Label(f_datos, text="BALANCE:", font=("Arial", 9, "bold"), bg="#F2F4F4").grid(row=3, column=2, sticky='w', padx=15, pady=5)
        color_bal = "#27AE60" if balance_val >= 0 else "#C0392B"
        tk.Label(f_datos, text=f"${float(balance_val):,.2f}", font=("Arial", 10, "bold"), fg=color_bal, bg="#F2F4F4").grid(row=3, column=3, sticky='w', pady=5)

        # 3. BOTÓN DE EDICIÓN PERSONAL
        tk.Button(
            self, text="✏️ EDITAR DATOS PERSONALES", bg="#E67E22", fg="white", 
            font=("Arial", 9, "bold"), command=lambda: self.controller.abrir_edicion_sujeto(user_data, self)
        ).pack(pady=15)

class EditarUsuarioWindow(tk.Toplevel):
    def __init__(self, parent_window, controller, user_data):
        super().__init__(parent_window)
        self.controller = controller
        self.parent_window = parent_window # Para cerrarla al guardar
        self.id_sujeto = user_data.get("IdSujeto")
        self.title(f"Editar Titular - ID: {self.id_sujeto}")
        self.grab_set()
        centrar_ventana(self, 400, 520)
        
        tk.Label(self, text=f"EDITAR TITULAR ID: {self.id_sujeto}", font=("Arial", 11, "bold"), fg="#1B4F72").pack(pady=15)
        
        # Nombre
        tk.Label(self, text="Nombre(s):", font=("Arial", 9, "bold")).pack(anchor='w', padx=30)
        self.e_nom = tk.Entry(self, font=("Arial", 10))
        self.e_nom.insert(0, str(user_data.get("Nombre", "")))
        self.e_nom.pack(fill='x', padx=30, pady=3)
        
        # Paterno
        tk.Label(self, text="Ap. Paterno:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30)
        self.e_pat = tk.Entry(self, font=("Arial", 10))
        self.e_pat.insert(0, str(user_data.get("ApePaterno", "")))
        self.e_pat.pack(fill='x', padx=30, pady=3)
        
        # Materno
        tk.Label(self, text="Ap. Materno:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30)
        self.e_mat = tk.Entry(self, font=("Arial", 10))
        self.e_mat.insert(0, str(user_data.get("ApeMaterno", "")))
        self.e_mat.pack(fill='x', padx=30, pady=3)
        
        # Género
        tk.Label(self, text="Género / Sexo:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30)
        self.c_gen = ttk.Combobox(self, values=["M (Masculino)", "F (Femenino)"], state="readonly", font=("Arial", 10))
        gen_actual = "M (Masculino)" if user_data.get("Genero") == "M" else "F (Femenino)"
        self.c_gen.set(gen_actual)
        self.c_gen.pack(fill='x', padx=30, pady=3)
        
        # Calidad Agraria
        tk.Label(self, text="Calidad Agraria:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30)
        self.c_cal = ttk.Combobox(self, values=["EJIDATARIO", "POSESIONARIO", "AVECINDADO"], state="readonly", font=("Arial", 10))
        self.c_cal.set(user_data.get("CalidadAgraria", "EJIDATARIO"))
        self.c_cal.pack(fill='x', padx=30, pady=3)
        
        # CURP
        tk.Label(self, text="CURP:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30)
        self.e_curp = tk.Entry(self, font=("Arial", 10))
        self.e_curp.insert(0, str(user_data.get("CURP", "")))
        self.e_curp.pack(fill='x', padx=30, pady=3)
        
        # Teléfono
        tk.Label(self, text="Teléfono:", font=("Arial", 9, "bold")).pack(anchor='w', padx=30)
        self.e_tel = tk.Entry(self, font=("Arial", 10))
        self.e_tel.insert(0, str(user_data.get("Telefono", "")))
        self.e_tel.pack(fill='x', padx=30, pady=3)
        
        # Botón Guardar
        tk.Button(self, text="💾 GUARDAR CAMBIOS", bg="#27AE60", fg="white", font=("Arial", 10, "bold"), height=2, command=self.save).pack(fill='x', padx=30, pady=20)

        # Enlaces de Enter
        self.e_nom.bind("<Return>", lambda e: self.e_pat.focus_set())
        self.e_pat.bind("<Return>", lambda e: self.e_mat.focus_set())
        self.e_mat.bind("<Return>", lambda e: self.c_gen.focus_set())
        self.c_gen.bind("<Return>", lambda e: self.c_cal.focus_set())
        self.c_cal.bind("<Return>", lambda e: self.e_curp.focus_set())
        self.e_curp.bind("<Return>", lambda e: self.e_tel.focus_set())
        self.e_tel.bind("<Return>", lambda e: self.save())

    def save(self):
        nom = self.e_nom.get().strip().upper()
        pat = self.e_pat.get().strip().upper()
        mat = self.e_mat.get().strip().upper()
        gen_sel = self.c_gen.get()
        genero = "M" if "M" in gen_sel else "F"
        calidad = self.c_cal.get()
        curp = self.e_curp.get().strip().upper()
        tel = self.e_tel.get().strip()
        
        self.controller.procesar_edicion_sujeto(
            self.id_sujeto, nom, pat, mat, genero, calidad, curp, tel, self, self.parent_window
        )