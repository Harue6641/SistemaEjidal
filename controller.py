# --- LÍNEA 1 DE TU ARCHIVO controller.py ---
print("\n>>> ¡SÍ SE ESTÁ CARGANDO EL ARCHIVO CONTROLLER NUEVO! <<<\n")

import sys
import tkinter as tk
from tkinter import messagebox, ttk
from model import SACEModelV2 
from datetime import datetime
import os
import qrcode
import tempfile
from PIL import Image
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
import textwrap

# Función vital para que el logo aparezca en el .EXE
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

import tkinter as tk
from tkinter import messagebox
import os
import sys

# NOTA: NO IMPORTES NADA DE "VIEW" AQUÍ ARRIBA

class Controller:
    def __init__(self):
        # 1. Primero el modelo (sin conectar todavía)
        from model import SACEModelV2
        self.model = SACEModelV2()
        self.usuario_actual_app = "admin"
        self.sesion_iniciada = False
        self.orden_terrenos = "Id"
        self.orden_usuarios = "Nombre"
        self.direccion_usuarios = "ASC"

    def run(self):
        # 2. Creamos el ÚNICO root de la aplicación
        self.root = tk.Tk()
        self.root.withdraw() # Lo escondemos

        # 3. Importación local de la ventana de Login
        from view import LoginWindow
        login = LoginWindow(self.root, self.validar_login_desde_vista)
        
        # El programa espera aquí
        self.root.wait_window(login)

        # 4. Si el login puso la bandera en True, lanzamos la MainView
        if self.sesion_iniciada:
            from view import MainView
            self.view = MainView(self) # Aquí se crea la ventana principal

            try:
                self.view.iconbitmap(resource_path("logo.ico"))
            except Exception as e:
                print(f"No se pudo cargar el icono de la ventana: {e}")
            
            # Cargamos los datos de la DB una vez que la ventana existe
            self.inicializar_datos_post_login()
            
            self.view.mainloop()
        else:
            # Si cerraron el login sin entrar
            self.root.destroy()
            os._exit(0)

    def validar_login_desde_vista(self, u, p):
        # Intentar conectar solo cuando el usuario le da al botón
        if self.model.login(u, p):
            self.usuario_actual_app = u
            self.sesion_iniciada = True
            return True
        return False

    def inicializar_datos_post_login(self):
        """Carga la info de la DB cuando ya estamos dentro"""
        try:
            print("Cargando catálogos...")
            comus = self.model.get_catalogo("CatComunidades")
            if comus:
                self.view.combo_terr_com['values'] = ["Todas"] + comus
            
            print("Cargando Padrón...")
            self.buscar_usuario()
            
            print("Cargando Derechos Agrarios...")
            self.buscar_terrenos() # Esto llamará al método que acabamos de agregar

            print("Cargando Gastos...")
            self.buscar_gastos()
            
            print("Cargando Donativos...")
            self.buscar_donativo()
            
            if hasattr(self.view, 'notebook'): 
                self.view.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
            
            print("Sistema listo.")
        except Exception as e:
            # Ahora sí veremos el error real en la terminal
            print(f"Error detallado al cargar datos iniciales: {e}")

            if hasattr(self.view, 'notebook'): 
                self.view.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
            
            print("Sistema listo.")
        except Exception as e:
            print(f"Error detallado al cargar datos iniciales: {e}")


    def on_tab_changed(self, event):
        """Detecta qué pestaña se seleccionó y refresca su tabla correspondiente"""
        try:
            notebook = event.widget
            # Obtenemos el texto visible de la pestaña seleccionada
            tab_text = notebook.tab(notebook.select(), "text")
            
            # Dependiendo del título de la pestaña, refrescamos su información
            if "Padrón" in tab_text or "Titulares" in tab_text:
                self.buscar_usuario()
            elif "Terrenos" in tab_text or "Derechos" in tab_text:
                self.buscar_terrenos()
            elif "Gastos" in tab_text or "Egresos" in tab_text:
                self.buscar_gastos()
            elif "Donativos" in tab_text:
                self.buscar_donativo()
        except Exception as e:
            print(f"Error al refrescar al cambiar de pestaña: {e}")

    def alternar_orden_usuarios(self):
        """ Alterna el orden entre Nombre ASC -> Nombre DESC -> Id ASC -> Id DESC """
        if self.orden_usuarios == "Nombre" and self.direccion_usuarios == "ASC":
            self.direccion_usuarios = "DESC"
        elif self.orden_usuarios == "Nombre" and self.direccion_usuarios == "DESC":
            self.orden_usuarios = "Id"
            self.direccion_usuarios = "ASC"
        elif self.orden_usuarios == "Id" and self.direccion_usuarios == "ASC":
            self.direccion_usuarios = "DESC"
        else:
            self.orden_usuarios = "Nombre"
            self.direccion_usuarios = "ASC"
            
        # Actualizamos el texto del botón en la vista para informar al usuario
        if hasattr(self.view, 'btn_orden_usuarios'):
            self.view.btn_orden_usuarios.config(text=f"Orden: {self.orden_usuarios} {self.direccion_usuarios}")
            
        self.buscar_usuario()

    # --- MÉTODOS DE BÚSQUEDA (Mantenlos igual que antes) ---
    # Revisa que en tu controller.py el método luzca similar a esto:
    def buscar_usuario(self):
        try:
            # --- CAMBIO AQUÍ: Leemos directamente del Entry de la vista ---
            busqueda = self.view.entry_busqueda.get().strip()
            calidad = self.view.combo_filtro_tipo.get()
            

            df = self.model.buscar_sujetos_avanzado(busqueda, calidad, self.orden_usuarios, self.direccion_usuarios)

            
            for i in self.view.tree_users.get_children():
                self.view.tree_users.delete(i)
                
            for _, r in df.iterrows():
                self.view.tree_users.insert("", "end", values=list(r))
        except Exception as e:
            print(f"[PADRÓN] Error en buscar_usuario: {e}")

    def buscar_terrenos(self):
        try:
            comu = self.view.combo_terr_com.get()
            lote = self.view.entry_lote.get().strip()
            cert = self.view.entry_busqueda_cert.get().strip()
            est = self.view.combo_estado_terreno.get()
            
            print(f"\n[DERECHOS] Cargando: Comu='{comu}', Lote='{lote}', Est='{est}', Certificado='{cert}'")
            
            df = self.model.buscar_terrenos_avanzado(comu, lote, est, cert)
            
            print(f"[DERECHOS] Renglones devueltos por la BD: {len(df)}")
            
            for i in self.view.tree_terrenos.get_children():
                self.view.tree_terrenos.delete(i)
                
            for _, row in df.iterrows():
                medida = f"{row['MedidaCantidad']} {row['MedidaUnidad']}"
                # --- NUEVO ORDEN DE COLUMNAS CON MANZANA REINCORPORADO ---
                valores = [
                    row["Id"],                            # Posición 0
                    row["Comunidad"],                     # Posición 1
                    row["NoCertificado"],                 # Posición 2
                    row["Manzana"] or "0",                # Posición 3 (Manzana de vuelta)
                    row["Lote"],                          # Posición 4 (Lote / Parcela)
                    medida,                               # Posición 5
                    f"${float(row['PrecioBase']):,.2f}",  # Posición 6
                    row["EstatusVenta"],                  # Posición 7 (Estado)
                    row["NombreCompleto"] or "---",        # Posición 8
                    row["ActoJuridico"]                   # Posición 9
                ]
                self.view.tree_terrenos.insert("", "end", values=valores)
        except Exception as e:
            print(f"[DERECHOS] Error en buscar_terrenos: {e}")

    def abrir_registro_terreno(self):
        from view import RegistroTerrenoForm
        RegistroTerrenoForm(self.view, self)

    def registrar_derecho_nuevo(self, datos):
        # datos: (IdSujeto, NoCert, TipoCert, NoParc, Acto, ComuId, Cant, Unid, Manzana)
        # Si IdSujeto viene como 0 o vacío, lo mandamos como None para que sea "Disponible"
        lista = list(datos)
        if lista[0] == 0 or lista[0] == "" or lista[0] is None:
            lista[0] = None
        
        if self.model.registrar_derecho_agrario(tuple(lista)):
            messagebox.showinfo("Éxito", "Registro guardado correctamente.")
            self.buscar_terrenos()
            return True
        return False

    def actualizar_boton_terreno(self, event):
        """Actualiza el texto y color del botón de acción según el estado del terreno seleccionado"""
        sel = self.view.tree_terrenos.selection()
        if not sel:
            self.view.btn_accion_terreno.config(
                text="Seleccione un terreno...", state="disabled", bg="SystemButtonFace"
            )
            return

        vals = self.view.tree_terrenos.item(sel[0])["values"]
        
        # --- REVERTIDO ÍNDICE: Cambia de 6 de vuelta a 7 por reincorporación de Manzana ---
        estado_venta = str(vals[7]).strip()  

        if estado_venta == "Disponible":
            self.view.btn_accion_terreno.config(
                text="🛒 VENDER DERECHO", state="normal", bg="#27AE60", fg="white"
            )
        elif estado_venta in ("Vendido", "En Proceso de Cesión"):
            self.view.btn_accion_terreno.config(
                text="🔄 TRASPASAR DERECHOS", state="normal", bg="#E67E22", fg="white"
            )
        else:
            self.view.btn_accion_terreno.config(
                text="No disponible", state="disabled", bg="gray"
            )
        
    def ejecutar_accion_terreno(self):
        """Lógica del botón dinámico"""
        sel = self.view.tree_terrenos.selection()
        if not sel: return
        vals = self.view.tree_terrenos.item(sel[0])["values"]
        
        # --- REVERTIDO ÍNDICE: Cambia de 6 de vuelta a 7 ---
        if str(vals[7]).strip() == "Disponible":
            self.abrir_venta_terreno()
        else:
            self.abrir_traspaso_terreno()

    def abrir_venta_terreno(self):
        sel = self.view.tree_terrenos.selection()
        if not sel: return
        vals = self.view.tree_terrenos.item(sel[0])["values"]
        
        # Llamada corregida al modelo v2
        sujetos = self.model.obtener_lista_sujetos_simple()
        
        from view import VentaTerrenoWindow
        VentaTerrenoWindow(self.view, self, vals, sujetos)

    def abrir_traspaso_terreno(self):
        sel = self.view.tree_terrenos.selection()
        if not sel: return
        vals = self.view.tree_terrenos.item(sel[0])["values"]
        
        # Llamada corregida al modelo v2
        sujetos = self.model.obtener_lista_sujetos_simple()
        
        from view import TraspasoTerrenoWindow
        TraspasoTerrenoWindow(self.view, self, vals, sujetos)

    # En controller.py
    def procesar_venta_terreno(self, id_t, id_u, costo_s, ant_s, tit, window, no_certificado, acto_juridico="ADDAT"):
        try:
            c = float(costo_s)
            a = float(ant_s)
            
            # Se envía el séptimo parámetro 'no_certificado' obtenido de la nueva ventana de venta
            if self.model.procesar_venta_terreno(id_t, id_u, c, a, tit, self.usuario_actual_app, no_certificado):
                
                # --- NUEVO: Guardar el Acto Jurídico seleccionado ---
                conn = self.model.get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE DerechosAgrarios 
                    SET ActoJuridico = ? 
                    WHERE IdDerecho = ?
                """, acto_juridico, id_t)
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Éxito", "Venta registrada correctamente.")
                window.destroy()
                self.buscar_terrenos() # Refrescar la tabla principal de terrenos
                
                # Generar ticket si hubo dinero de por medio (anticipo > 0)
                if a > 0:
                    self.generar_ticket_pdf(id_u, "RECIBO DE ANTICIPO", "Venta de Terreno", a, datetime.now(), f"ID Lote: {id_t}")
            else:
                messagebox.showerror("Error", "No se pudo procesar la venta en la base de datos.")
                
        except Exception as e:
            messagebox.showerror("Error Crítico", f"Fallo al procesar: {e}")

    def procesar_traspaso(self, id_derecho, id_nuevo_u, anterior_nom, nuevo_nom, tipo_t, costo_s, window):
        try:
            costo = float(costo_s or 0)
            if self.model.procesar_traspaso_v2(id_derecho, id_nuevo_u, anterior_nom, nuevo_nom, tipo_t, costo, self.usuario_actual_app):
                messagebox.showinfo("Éxito", "Traspaso de derechos finalizado.")
                window.destroy()
                self.buscar_terrenos()
        except Exception as e:
            messagebox.showerror("Error", f"Fallo en traspaso: {e}")

    def entregar_titulo_terreno(self):
        sel = self.view.tree_terrenos.selection()
        if not sel: return
        vals = self.view.tree_terrenos.item(sel[0])['values']
        
        # --- REVERTIDO ÍNDICE: Cambia de 6 de vuelta a 7 ---
        if str(vals[7]).strip() != "Vendido":
            messagebox.showwarning("Atención", "Solo se puede entregar título a derechos ya vendidos/asignados.")
            return
        if messagebox.askyesno("Confirmar", f"¿Marcar Título del Lote {vals[0]} como ENTREGADO?"):
            if self.model.actualizar_estatus_titulo(vals[0], "Entregado"):
                messagebox.showinfo("OK", "Estatus actualizado."); self.buscar_terrenos()

    # --- SECCIÓN 3: MOTOR CONTABLE Y COMPROBANTES ---
    def procesar_transaccion_compleja(self, uid, tipo_op, concepto_base, items, mt_s, mp_s, fecha):
        try:
            def conv(v): return float(str(v).replace('$','').replace(',','').strip() or 0)
            mt, mp = conv(mt_s), conv(mp_s)
            
            # Unimos los items seleccionados para crear el concepto final
            # Ejemplo: "Aportación Anual Riego 2026"
            sub_conceptos = " ".join(items)
            concepto_final = f"{concepto_base} {sub_conceptos}".strip()
            anio = fecha.year

            if tipo_op == "Cargo":
                # Registrar Deuda (Enviando exactamente los 6 parámetros del modelo)
                self.model.registrar_movimiento_v2(uid, 'Cargo', concepto_final, mt, sub_conceptos, self.usuario_actual_app)
                # Registrar pago si hubo anticipo
                if mp > 0:
                    self.model.registrar_movimiento_v2(uid, 'Abono', concepto_final, mp, f"Anticipo: {sub_conceptos}", self.usuario_actual_app)
                
                self.generar_ticket_pdf(uid, "COMPROBANTE", concepto_final, mp if mp > 0 else mt, fecha, sub_conceptos)
            else:
                # ABONO a una deuda que ya existe (Enviando exactamente los 6 parámetros del modelo)
                self.model.registrar_movimiento_v2(uid, 'Abono', concepto_base, mp, sub_conceptos, self.usuario_actual_app)
                self.generar_ticket_pdf(uid, "RECIBO DE PAGO", concepto_base, mp, fecha, sub_conceptos)
            return True
        except Exception as e: 
            # Imprime el error real en la terminal para facilitar la depuración si algo más falla
            print(f"Error en procesar_transaccion_compleja: {e}")
            return False

    def generar_ticket_pdf(self, uid, titulo, concepto, monto, fecha, detalles):
        # 1. Obtener datos y limpiar nombre para el archivo
        res = self.model.get_sujeto_detalle(uid)
        if not res or not res[0]: return
        datos = res[0]
        nombre_f = "".join(x for x in datos["NombreCompleto"] if x.isalnum() or x in " -_")
        name_file = os.path.join("Comprobantes", f"{nombre_f}_{datetime.now().strftime('%H%M%S')}.pdf")
        
        try:
            # Creamos el lienzo del PDF con tamaño CARTA VERTICAL estándar (Portrait)
            from reportlab.lib.pagesizes import letter
            c = canvas.Canvas(name_file, pagesize=letter)
            
            # Generar el código QR una sola vez de forma segura
            qr_p = os.path.join(tempfile.gettempdir(), f"qr_sace_{uid}.png")
            qrcode.make(f"SACE-LA-CRUZ|FOLIO:{uid}|MONTO:{monto}").save(qr_p)

            # Función interna ayudante que dibuja el diseño de un solo recibo
            # asumiendo que el origen (0,0) es la esquina inferior izquierda de la media hoja
            def dibujar_diseño_recibo(canvas_obj):
                width, height = 21.59*cm, 13.97*cm # Dimensiones exactas de media hoja carta
                
                # Borde azul perimetral elegante
                canvas_obj.setStrokeColor(colors.HexColor("#1B4F72"))
                canvas_obj.setLineWidth(1)
                canvas_obj.rect(0.5*cm, 0.5*cm, width-1*cm, height-1*cm) # Borde Pro
                
                # Logotipo
                try:
                    logo = ImageReader(resource_path("logo.png"))
                    canvas_obj.drawImage(logo, 1.2*cm, height-2.8*cm, 2.2*cm, 2.2*cm, mask='auto')
                except: 
                    pass
                
                # Cabecera
                canvas_obj.setFont("Helvetica-Bold", 16)
                canvas_obj.setFillColor(colors.HexColor("#1B4F72"))
                canvas_obj.drawString(3.5*cm, height-1.8*cm, "EJIDO LA CRUZ")
                
                # Fecha y Folio
                canvas_obj.setFillColor(colors.black)
                canvas_obj.setFont("Helvetica", 10)
                canvas_obj.drawRightString(width-1.2*cm, height-1.5*cm, f"FECHA: {str(fecha)[:10]}")
                canvas_obj.drawRightString(width-1.2*cm, height-2.1*cm, f"FOLIO: {uid}")
                canvas_obj.line(1.2*cm, height-3.2*cm, width-1.2*cm, height-3.2*cm)
                
                # Titular
                canvas_obj.setFont("Helvetica-Bold", 11)
                canvas_obj.drawString(1.5*cm, height-4.2*cm, "TITULAR DEL DERECHO:")
                canvas_obj.setFont("Helvetica", 12)
                canvas_obj.drawString(1.5*cm, height-4.8*cm, datos['NombreCompleto'].upper())
                
                # Concepto y detalles (Recuadro gris de fondo)
                canvas_obj.setFillColor(colors.HexColor("#F4F6F7"))
                canvas_obj.rect(1.2*cm, height-7.5*cm, width-2.4*cm, 2*cm, fill=1, stroke=0)
                
                canvas_obj.setFillColor(colors.black)
                canvas_obj.setFont("Helvetica-Bold", 11)
                canvas_obj.drawString(1.7*cm, height-6.2*cm, f"CONCEPTO: {concepto.upper()}")
                canvas_obj.setFont("Helvetica", 10)
                detalles_l = str(detalles).replace('[','').replace(']','').replace("'","")
                canvas_obj.drawString(1.7*cm, height-7*cm, f"DETALLES: {detalles_l[:80]}")
                
                # Código QR
                canvas_obj.drawImage(qr_p, width-4.5*cm, 1*cm, 3*cm, 3*cm)
                
                # Firmas de conformidad (Espaciado de 0.6cm para evitar tachaduras)
                canvas_obj.setLineWidth(1)
                canvas_obj.setFont("Helvetica", 8)
                canvas_obj.setStrokeColor(colors.black)
                
                # Firma 1: Titular
                canvas_obj.line(5*cm, 2.5*cm, 9*cm, 2.5*cm)
                canvas_obj.drawCentredString(7*cm, 1.9*cm, "FIRMA TITULAR")
                
                # Firma 2: Caja
                canvas_obj.line(11*cm, 2.5*cm, 15*cm, 2.5*cm)
                canvas_obj.drawCentredString(13*cm, 1.9*cm, "CAJA / COMISARIADO")
                
                # Monto Total destacado
                canvas_obj.setFont("Helvetica-Bold", 18)
                canvas_obj.drawString(1.2*cm, 2.5*cm, f"TOTAL: ${float(monto):,.2f}")

            # --- DIBUJAR COPIA 1: MITAD INFERIOR (Caja) ---
            c.saveState()
            c.translate(0, 0) # El origen se queda abajo
            dibujar_diseño_recibo(c)
            c.restoreState()
            
            # --- DIBUJAR LÍNEA PUNTEADA DIVISORIA EN MEDIO DE LA HOJA ---
            c.setStrokeColor(colors.HexColor("#7F8C8D"))
            c.setLineWidth(1)
            c.setDash([5, 5]) # Formato de línea de corte punteada
            # Hoja carta mide 27.94cm de alto. La mitad exacta es 13.97cm
            c.line(0.5*cm, 13.97*cm, 21.09*cm, 13.97*cm)
            c.setDash([]) # Limpiar el patrón punteado
            
            # --- DIBUJAR COPIA 2: MITAD SUPERIOR (Entrega) ---
            c.saveState()
            c.translate(0, 13.97*cm) # Movemos el origen hacia la mitad superior
            dibujar_diseño_recibo(c)
            c.restoreState()
            
            # Guardamos el PDF de forma física
            c.save()
            os.startfile(name_file)
            
            # Eliminar el archivo temporal del código QR
            if os.path.exists(qr_p): 
                os.remove(qr_p)
                
        except Exception as e: 
            print(f"Error Ticket: {e}")

    def reimprimir_transaccion(self, v, uid):
        # v: [Fecha, Concepto, Detalles, Tipo, Monto]
        self.generar_ticket_pdf(uid, "COPIA FIEL", v[1], v[4], v[0], v[2])
    
    # --- SECCIÓN 4: REPORTES PROFESIONALES (DIARIOS Y RANGOS) ---
    def imprimir_reporte_diario(self, tipo, fecha):
        if not os.path.exists("Reportes"): os.makedirs("Reportes")
        nombre_base = f"Reporte_Diario_{tipo}_{fecha.strftime('%d-%m-%Y')}_{datetime.now().strftime('%H%M%S')}.pdf"
        nombre_file = os.path.join("Reportes", nombre_base)
        
        # --- DEFINITIVO: Cambiamos landscape(letter) a letter vertical ---
        c = canvas.Canvas(nombre_file, pagesize=letter)
        ancho_pag, alto_pag = letter

        # Coordenadas X optimizadas para el ancho de la hoja vertical (Portrait)
        if tipo == "Movimientos":
            df = self.model.obtener_reporte_diario_movimientos(fecha)
            headers = ["USUARIO", "CONCEPTO", "TIPO", "MONTO", "REGISTRÓ"]
            col_pos = [1*cm, 6*cm, 11*cm, 14*cm, 17.5*cm]
            idx_m = 3
        elif tipo == "Gastos":
            df = self.model.obtener_reporte_diario_gastos(fecha)
            headers = ["CONCEPTO", "A QUIEN SE PAGÓ", "MONTO", "DETALLES"]
            col_pos = [1*cm, 6.5*cm, 11.5*cm, 14.5*cm]
            idx_m = 2
        else: # Donativos
            df = self.model.obtener_reporte_diario_donativos(fecha)
            headers = ["BENEFACTOR", "RECIBE", "MONTO", "DETALLES"]
            col_pos = [1*cm, 6.5*cm, 11.5*cm, 14.5*cm]
            idx_m = 2

        def head(canvas_obj):
            try: canvas_obj.drawImage(ImageReader(resource_path("logo.png")), 1*cm, alto_pag - 2.5*cm, 2*cm, 2*cm, mask='auto')
            except: pass
            canvas_obj.setFont("Helvetica-Bold", 14); canvas_obj.setFillColor(colors.HexColor("#1B4F72"))
            canvas_obj.drawString(3.5*cm, alto_pag - 1.5*cm, "SACE - SISTEMA DE GESTIÓN EJIDAL")
            canvas_obj.setFont("Helvetica", 10); canvas_obj.setFillColor(colors.black)
            canvas_obj.drawString(3.5*cm, alto_pag - 2.1*cm, f"REPORTE DETALLADO DE {tipo.upper()}")
            canvas_obj.drawRightString(ancho_pag - 1*cm, alto_pag - 1.5*cm, f"Fecha: {fecha.strftime('%d/%m/%Y')}")
            
            y_h = alto_pag - 4*cm
            canvas_obj.setFillColor(colors.HexColor("#2C3E50")); canvas_obj.rect(1*cm, y_h, ancho_pag - 2*cm, 0.8*cm, fill=1)
            canvas_obj.setFillColor(colors.white); canvas_obj.setFont("Helvetica-Bold", 10)
            for i, h in enumerate(headers): canvas_obj.drawString(col_pos[i] + 0.2*cm, y_h + 0.25*cm, h)
            return y_h - 0.5*cm

        y = head(c); total = 0.0
        c.setFillColor(colors.black); c.setFont("Courier", 9)

        if df.empty:
            c.drawString(1*cm, y, "No se encontraron registros para esta fecha.")
        else:
            for _, row in df.iterrows():
                if y < 3*cm: # Salto de página
                    c.showPage(); y = head(c)
                    c.setFillColor(colors.black); c.setFont("Courier", 9)

                vals = list(row)
                for i, v in enumerate(vals): c.drawString(col_pos[i] + 0.2*cm, y, str(v)[:23])
                try: total += float(vals[idx_m])
                except: pass
                c.setStrokeColor(colors.lightgrey); c.line(1*cm, y-0.2*cm, ancho_pag-1*cm, y-0.2*cm); y -= 0.7*cm

        c.setFont("Helvetica-Bold", 11); c.setFillColor(colors.black)
        c.drawString(12*cm, y-1*cm, f"TOTAL ACUMULADO: ${total:,.2f}")
        c.save(); os.startfile(nombre_file)

    # 1. MÉTODO PUENTE (Llamado directamente desde la ventana de Reportes en la Vista)
    def generar_reporte_financiero(self, tipo_view, fecha_ini_str, fecha_fin_str):
        """
        Recibe los parámetros de fecha como strings desde el DateEntry de la vista
        y los mapea para ejecutarlos con tu generador de PDF existente.
        """
        # Mapeamos los nombres visuales del combo a los nombres internos que usa tu BD/Model
        mapeo_tipos = {
            "Pagos (Ingresos)": "Movimientos",
            "Gastos (Egresos)": "Gastos",
            "Donativos": "Donativos"
        }
        tipo_interno = mapeo_tipos.get(tipo_view, tipo_view)

        # Convertimos las fechas strings 'YYYY-MM-DD' a objetos datetime de Python
        from datetime import datetime
        fi_obj = datetime.strptime(fecha_ini_str, "%Y-%m-%d")
        ff_obj = datetime.strptime(fecha_fin_str, "%Y-%m-%d")

        # Llamamos a la impresión del reporte
        self.imprimir_reporte_rango(tipo_interno, fi_obj, ff_obj)


    def imprimir_reporte_rango(self, tipo, fi, ff):
        import os
        import pandas as pd
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter  # <-- Cambiado a letter vertical
        from reportlab.lib.units import cm
        from reportlab.lib import colors

        if not os.path.exists("Reportes"): 
            os.makedirs("Reportes")
            
        nombre_file = os.path.join("Reportes", f"Reporte_Rango_{tipo}_{fi.strftime('%Y%m%d')}_al_{ff.strftime('%Y%m%d')}.pdf")
        
        # --- DEFINITIVO: Cambiamos landscape(letter) a letter vertical ---
        c = canvas.Canvas(nombre_file, pagesize=letter)
        ancho, alto = letter
        df, _ = self.model.obtener_reporte_rango(tipo, fi, ff)
        
        # Coordenadas X optimizadas para el ancho de la hoja vertical (Portrait)
        col_x = [1.2*cm, 6.0*cm, 11.5*cm, 14.2*cm, 17.2*cm]

        # --- NUEVO: Definimos encabezados dinámicos inteligentes para el PDF ---
        if tipo == "Movimientos":
            headers = ["USUARIO", "CONCEPTO", "TIPO", "MONTO", "FECHA"]
        elif tipo == "Gastos":
            headers = ["PAGADO A", "CONCEPTO", "TIPO", "MONTO", "FECHA"]
        else: # Donativos
            headers = ["BENEFACTOR", "DETALLES", "TIPO", "MONTO", "FECHA"]

        def head(canvas_obj):
            try:
                ruta_logo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")
                if os.path.exists(ruta_logo):
                    canvas_obj.drawImage(ruta_logo, 1.2*cm, alto - 2.8*cm, width=1.8*cm, height=1.8*cm, mask='auto')
            except Exception as e:
                print(f"No se pudo cargar el logo en el PDF: {e}")

            canvas_obj.setFont("Helvetica-Bold", 14)
            canvas_obj.setFillColor(colors.HexColor("#1B4F72"))
            canvas_obj.drawString(3.3*cm, alto - 1.4*cm, "SISTEMA DE GESTIÓN INTEGRAL EJIDAL")
            
            canvas_obj.setFont("Helvetica-Bold", 9)
            canvas_obj.setFillColor(colors.HexColor("#5D6D7E"))
            canvas_obj.drawString(3.3*cm, alto - 2.1*cm, f"REPORTE DETALLADO DE {tipo.upper()} POR PERIODO")

            canvas_obj.setFont("Helvetica", 9)
            canvas_obj.setFillColor(colors.black)
            canvas_obj.drawRightString(ancho - 1.2*cm, alto - 1.4*cm, f"Fecha: {datetime.now().strftime('%d/%m/%Y')}")
            canvas_obj.drawRightString(ancho - 1.2*cm, alto - 2.1*cm, f"Rango: {fi.strftime('%d/%m/%Y')} al {ff.strftime('%d/%m/%Y')}")

            canvas_obj.setFillColor(colors.HexColor("#2C3E50"))
            canvas_obj.rect(1.2*cm, alto - 4.1*cm, ancho - 2.4*cm, 0.8*cm, fill=1, stroke=0)

            # --- NUEVO: Dibujamos los encabezados de forma dinámica ---
            canvas_obj.setFillColor(colors.white)
            canvas_obj.setFont("Helvetica-Bold", 10)
            y_text = alto - 3.6*cm
            canvas_obj.drawString(col_x[0], y_text, headers[0])
            canvas_obj.drawString(col_x[1], y_text, headers[1])
            canvas_obj.drawString(col_x[2], y_text, headers[2])
            canvas_obj.drawString(col_x[3], y_text, headers[3])
            canvas_obj.drawString(col_x[4], y_text, headers[4])

            return alto - 4.7*cm

        y = head(c)
        total_periodo = 0.0
        
        for _, row in df.iterrows():
            if y < 2*cm: 
                c.showPage()
                y = head(c)
                
            vals = list(row)
            
            c.setFont("Helvetica", 8)
            c.setFillColor(colors.HexColor("#2C3E50"))
            
            c.drawString(col_x[0], y, str(vals[0])[:25])
            c.drawString(col_x[1], y, str(vals[1])[:30])
            c.drawString(col_x[2], y, str(vals[2]))
            c.drawString(col_x[3], y, f"{float(vals[3]):,.1f}")
            # --- IMPRESIÓN DIRECTA DE LA FECHA DE LA TRANSACCIÓN (Sin variables intermedias) ---
            c.drawString(col_x[4], y, str(vals[4])[:10])

            c.setStrokeColor(colors.HexColor("#D5DBDB"))
            c.setLineWidth(0.5)
            c.line(1.2*cm, y - 0.2*cm, ancho - 1.2*cm, y - 0.2*cm)
            
            total_periodo += float(vals[3])
            y -= 0.7*cm
            
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(colors.HexColor("#1B4F72"))
        c.drawRightString(ancho - 1.2*cm, y - 1*cm, f"TOTAL DEL PERIODO: ${total_periodo:,.2f}")
        
        c.save()
        os.startfile(nombre_file)

    # --- SECCIÓN 5: CAJA EXTERNA (EGRESOS / DONATIVOS) ---
    def buscar_gastos(self, event=None):
        """ Filtra dinámicamente la tabla de gastos con mapeo seguro y formato """
        try:
            if hasattr(self.view, 'entry_busqueda_gasto'):
                term = self.view.entry_busqueda_gasto.get().strip()
            elif hasattr(self.view, 'search_gasto_var'):
                term = self.view.search_gasto_var.get().strip()
            else:
                term = ""
            
            # --- SEÑAL EN TERMINAL (Asegura que veas el rastro) ---
            print(f"\n[GASTOS] Buscando: '{term}'")
            
            df = self.model.buscar_gastos(term)
            
            # --- SEÑAL EN TERMINAL ---
            print(f"[GASTOS] Renglones devueltos por la BD: {len(df)}")
            
            for item in self.view.tree_gastos.get_children(): 
                self.view.tree_gastos.delete(item)
                
            for _, r in df.iterrows(): 
                # MAPEO SEGURO: Extraemos únicamente las 5 columnas requeridas por el Treeview
                # La tabla visual espera: "ID", "Concepto", "Beneficiario" (PagadoA), "Monto", "Fecha"
                valores = [
                    r.get("Id", r.get("id", "---")),
                    r.get("Concepto", "---"),
                    r.get("PagadoA", "---"),
                    f"${float(r.get('Monto', 0)):,.2f}",      # Formato de moneda elegante
                    str(r.get("Fecha", "---"))[:10]           # Solo la fecha YYYY-MM-DD
                ]
                self.view.tree_gastos.insert("", "end", values=valores)
        except Exception as e:
            print(f"[GASTOS] Error al buscar: {e}")

    def buscar_donativo(self, event=None):
        """ Filtra dinámicamente la tabla de donativos con mapeo seguro y formato """
        try:
            if hasattr(self.view, 'entry_busqueda_donativo'):
                term = self.view.entry_busqueda_donativo.get().strip()
            elif hasattr(self.view, 'search_don_var'):
                term = self.view.search_don_var.get().strip()
            else:
                term = ""
                
            # --- SEÑAL EN TERMINAL (Asegura que veas el rastro) ---
            print(f"\n[DONATIVOS] Buscando: '{term}'")
            
            df = self.model.get_donativos(term)
            
            # --- SEÑAL EN TERMINAL ---
            print(f"[DONATIVOS] Renglones devueltos por la BD: {len(df)}")
            
            for item in self.view.tree_donativos.get_children(): 
                self.view.tree_donativos.delete(item)
                
            for _, r in df.iterrows(): 
                # MAPEO SEGURO: Extraemos únicamente las 4 columnas requeridas por el Treeview
                # La tabla visual espera: "ID", "Benefactor", "Monto", "Fecha"
                valores = [
                    r.get("Id", r.get("id", "---")),
                    r.get("Benefactor", "---"),
                    f"${float(r.get('Monto', 0)):,.2f}",      # Formato de moneda elegante
                    str(r.get("Fecha", "---"))[:10]           # Solo la fecha YYYY-MM-DD
                ]
                self.view.tree_donativos.insert("", "end", values=valores)
        except Exception as e:
            print(f"[DONATIVOS] Error al buscar: {e}")

    def abrir_registro_gasto(self):
        from view import RegistroGastoForm
        RegistroGastoForm(self.view, self)

    def registrar_gasto_completo(self, d):
        # d: (Concepto, PagadoA, Monto, Autoriza, Detalles)
        if self.model.registrar_gasto_v2(d):
            self.buscar_gastos()
            self.generar_voucher_gasto(d[0], d[1], d[2], datetime.now(), d[3], d[4])
            return True
        return False

    def generar_voucher_gasto(self, c, p, m, f, a, d):
        if not os.path.exists("Egresos"): 
            os.makedirs("Egresos")
            
        nombre_l = "".join(x for x in p if x.isalnum() or x in " -_")
        path = os.path.join("Egresos", f"EGRESO_{nombre_l}_{datetime.now().strftime('%H%M%S')}.pdf")
        
        try:
            from reportlab.lib.pagesizes import letter
            can = canvas.Canvas(path, pagesize=letter)
            
            def dibujar_diseño_gasto(canvas_obj):
                width, height = 21.59*cm, 13.97*cm
                
                # Borde azul perimetral elegante
                canvas_obj.setStrokeColor(colors.HexColor("#1B4F72"))
                canvas_obj.setLineWidth(1)
                canvas_obj.rect(0.5*cm, 0.5*cm, width-1*cm, height-1*cm)
                
                # Logotipo
                try:
                    logo = ImageReader(resource_path("logo.png"))
                    canvas_obj.drawImage(logo, 1.2*cm, height-2.8*cm, 2.2*cm, 2.2*cm, mask='auto')
                except: 
                    pass
                
                # Cabecera
                canvas_obj.setFont("Helvetica-Bold", 16)
                canvas_obj.setFillColor(colors.HexColor("#1B4F72"))
                canvas_obj.drawString(3.8*cm, height-1.8*cm, "EJIDO LA CRUZ")
                
                # Subtítulo
                canvas_obj.setFont("Helvetica-Bold", 12)
                canvas_obj.setFillColor(colors.black)
                canvas_obj.drawCentredString(width/2, height-2.5*cm, "COMPROBANTE DE EGRESO")
                
                # Fecha
                canvas_obj.setFont("Helvetica", 10)
                canvas_obj.drawRightString(width-1.5*cm, height-1.5*cm, f"FECHA: {f.strftime('%d/%m/%Y')}")
                
                # Datos del egreso
                canvas_obj.setFont("Helvetica-Bold", 11)
                canvas_obj.drawString(1.5*cm, height-4.5*cm, f"PAGADO A: {p.upper()}")
                
                canvas_obj.setFont("Helvetica", 10)
                canvas_obj.drawString(1.5*cm, height-5.2*cm, f"CONCEPTO: {c.upper()}")
                canvas_obj.drawString(1.5*cm, height-5.9*cm, f"DETALLES: {d}")
                
                # Recuadro gris para el total
                canvas_obj.setFillColor(colors.HexColor("#F4F6F7"))
                canvas_obj.rect(width/2-4*cm, height-7.8*cm, 8*cm, 1.2*cm, fill=1, stroke=0)
                
                canvas_obj.setFillColor(colors.black)
                canvas_obj.setFont("Helvetica-Bold", 16)
                canvas_obj.drawCentredString(width/2, height-7.3*cm, f"${float(m):,.2f} M.N.")
                
                # Firmas de conformidad (Espaciado de 0.6cm para evitar tachaduras)
                canvas_obj.setLineWidth(1)
                canvas_obj.setFont("Helvetica", 8)
                canvas_obj.setStrokeColor(colors.black)
                
                # Firma 1: Autorizó
                canvas_obj.line(2*cm, 2.5*cm, 8*cm, 2.5*cm)
                canvas_obj.drawCentredString(5*cm, 1.9*cm, f"AUTORIZÓ: {a.upper()}")
                
                # Firma 2: Recibió conformidad
                canvas_obj.line(width-8*cm, 2.5*cm, width-2*cm, 2.5*cm)
                canvas_obj.drawCentredString(width-5*cm, 1.9*cm, "RECIBÍ CONFORMIDAD")
            
            # Dibujar copia inferior (Caja)
            can.saveState()
            can.translate(0, 0)
            dibujar_diseño_gasto(can)
            can.restoreState()
            
            # Línea divisoria punteada
            can.setStrokeColor(colors.HexColor("#7F8C8D"))
            can.setLineWidth(1)
            can.setDash(5, 5)
            can.line(0.5*cm, 13.97*cm, 21.09*cm, 13.97*cm)
            can.setDash()
            
            # Dibujar copia superior (Entrega)
            can.saveState()
            can.translate(0, 13.97*cm)
            dibujar_diseño_gasto(can)
            can.restoreState()
            
            can.save()
            os.startfile(path)
            
        except Exception as e: 
            print(f"Error Gasto: {e}")

    def abrir_registro_donativo(self):
        from view import RegistroDonativoForm
        RegistroDonativoForm(self.view, self)

    def registrar_donativo_completo(self, d):
        if self.model.registrar_donativo_v2(d):
            self.buscar_donativo()
            self.generar_ticket_donativo(d[0], d[1], d[2], datetime.now(), d[3])
            return True
        return False

    def generar_ticket_donativo(self, be, re, mo, fe, de):
        if not os.path.exists("Donativos"): 
            os.makedirs("Donativos")
            
        nombre_l = "".join(x for x in be if x.isalnum() or x in " -_")
        path = os.path.join("Donativos", f"DONATIVO_{nombre_l}_{datetime.now().strftime('%H%M%S')}.pdf")
        
        try:
            from reportlab.lib.pagesizes import letter
            can = canvas.Canvas(path, pagesize=letter)
            
            def dibujar_diseño_donativo(canvas_obj):
                width, height = 21.59*cm, 13.97*cm
                
                # Borde azul perimetral elegante
                canvas_obj.setStrokeColor(colors.HexColor("#1B4F72"))
                canvas_obj.setLineWidth(1)
                canvas_obj.rect(0.5*cm, 0.5*cm, width-1*cm, height-1*cm)
                
                # Logotipo
                try:
                    logo = ImageReader(resource_path("logo.png"))
                    canvas_obj.drawImage(logo, 1.2*cm, height-2.8*cm, 2.2*cm, 2.2*cm, mask='auto')
                except: 
                    pass
                
                # Cabecera
                canvas_obj.setFont("Helvetica-Bold", 16)
                canvas_obj.setFillColor(colors.HexColor("#1B4F72"))
                canvas_obj.drawString(3.8*cm, height-1.8*cm, "EJIDO LA CRUZ")
                
                # Subtítulo
                canvas_obj.setFont("Helvetica-Bold", 12)
                canvas_obj.setFillColor(colors.black)
                canvas_obj.drawCentredString(width/2, height-2.5*cm, "CONSTANCIA DE DONATIVO")
                
                # Fecha
                canvas_obj.setFont("Helvetica", 10)
                canvas_obj.drawRightString(width-1.5*cm, height-1.5*cm, f"FECHA: {fe.strftime('%d/%m/%Y')}")
                
                # Texto descriptivo (Mapeando al beneficiario que recibe)
                canvas_obj.setFont("Helvetica", 11)
                txt = f"El Ejido La Cruz hace constar el donativo otorgado a {be.upper()} por la cantidad de:"
                lines = textwrap.wrap(txt, width=80)
                y_t = height-4.2*cm
                for l in lines:
                    canvas_obj.drawString(1.5*cm, y_t, l)
                    y_t -= 0.5*cm
                
                # Recuadro gris para el monto
                canvas_obj.setFillColor(colors.HexColor("#F4F6F7"))
                canvas_obj.rect(width/2-4*cm, y_t-1.5*cm, 8*cm, 1.2*cm, fill=1, stroke=0)
                
                canvas_obj.setFillColor(colors.black)
                canvas_obj.setFont("Helvetica-Bold", 16)
                canvas_obj.drawCentredString(width/2, y_t-1*cm, f"${float(mo):,.2f} M.N.")
                
                # Firmas de conformidad (Espaciado de 0.6cm libre de tachaduras)
                canvas_obj.setLineWidth(1)
                canvas_obj.setFont("Helvetica", 8)
                canvas_obj.setStrokeColor(colors.black)
                
                canvas_obj.line(2*cm, 2.5*cm, 8*cm, 2.5*cm)
                canvas_obj.drawCentredString(5*cm, 1.9*cm, "DONANTE")
                
                canvas_obj.line(width-8*cm, 2.5*cm, width-2*cm, 2.5*cm)
                canvas_obj.drawCentredString(width-5*cm, 1.9*cm, "RECIBE (SACE)")
            
            # Dibujar copia inferior (Caja)
            can.saveState()
            can.translate(0, 0)
            dibujar_diseño_donativo(can)
            can.restoreState()
            
            # Línea divisoria punteada
            can.setStrokeColor(colors.HexColor("#7F8C8D"))
            can.setLineWidth(1)
            can.setDash(5, 5)
            can.line(0.5*cm, 13.97*cm, 21.09*cm, 13.97*cm)
            can.setDash()
            
            # Dibujar copia superior (Entrega)
            can.saveState()
            can.translate(0, 13.97*cm)
            dibujar_diseño_donativo(can)
            can.restoreState()
            
            can.save()
            os.startfile(path)
            
        except Exception as e: 
            print(f"Error Donativo: {e}")

    # --- SECCIÓN 6: MÉTODOS AUXILIARES ---
    def get_historial(self, uid): 
        return self.model.obtener_historial_v2(uid)

    def get_catalogo_maquinaria(self): 
        return self.model.get_catalogo("CatMaquinaria")

    def alternar_orden_terrenos(self):
        self.orden_terrenos = "Comunidad" if self.orden_terrenos == "Id" else "Id"
        self.view.btn_orden.config(text=f"Orden: {self.orden_terrenos}")
        self.buscar_terrenos()

    def limpiar_filtros(self):
        # Borramos el contenido del cuadro de texto directamente
        self.view.entry_busqueda.delete(0, tk.END) 
        self.view.combo_filtro_tipo.current(0)
        self.buscar_usuario()

    def limpiar_filtros_terreno(self):
        """ Limpia todas las cajas de texto de los filtros de terrenos """
        self.view.combo_terr_com.set("Todas")
        self.view.entry_lote.delete(0, "end")          # Limpia caja de lote
        self.view.entry_busqueda_cert.delete(0, "end") # Limpia caja de certificado
        self.view.combo_estado_terreno.current(0)
        self.buscar_terrenos()

# --- GESTIÓN DE SUJETOS (TITULARES) ---
    def abrir_registro_usuario(self):
        """Abre el formulario para un nuevo titular (Sujeto)"""
        from view import RegistroUsuarioForm
        RegistroUsuarioForm(self.view, self)

    def guardar_sujeto_nuevo(self, d):
        # d es una tupla: (IdSujeto, Nombre, Paterno, Materno, Calidad, Tipo, CURP, Tel, Genero)
        try:
            # --- NUEVO: Validar si el ID ya existe en la base de datos ---
            if self.model.existe_sujeto(d[0]):
                messagebox.showwarning("Atención", f"El ID de Sujeto {d[0]} ya se encuentra registrado en el sistema.")
                return False
                
            if self.model.registrar_sujeto(d[0], d[1], d[2], d[3], d[4], d[5], d[6], d[7], d[8]):
                messagebox.showinfo("Éxito", f"Sujeto con ID {d[0]} ha sido registrado.")
                self.buscar_usuario()
                return True
            else:
                messagebox.showerror("Error", "El modelo no pudo registrar al sujeto.")
                return False
        except Exception as e:
            messagebox.showerror("Error Crítico", f"Fallo en el controlador: {e}")
            return False

    # --- GESTIÓN DE DERECHOS (TERRENOS/CERTIFICADOS) ---
    def registrar_terreno_nuevo(self, datos, es_legacy, id_dueno):
        """
        Adaptador para que el formulario viejo de terrenos funcione con 
        el modelo v2 de Derechos Agrarios
        """
        try:
            # En la v2, el modelo espera los datos para el SP sp_RegistrarDerecho
            # datos: (IdSujeto, NoCert, TipoCert, NoParc, Acto, ComuId, Cant, Unid)
            if self.model.registrar_derecho_agrario(datos):
                messagebox.showinfo("Éxito", "Certificado/Parcela registrada")
                self.buscar_terrenos()
                return True
        except Exception as e:
            messagebox.showerror("Error", f"Fallo al registrar derecho: {e}")
        return False
    
    # 1. El que se activa con el Doble Clic en la tabla
    def abrir_detalle_usuario(self, event):
        try:
            selection = self.view.tree_users.selection()
            if not selection:
                return

            # Obtener el ID del Sujeto de la columna 0
            item = self.view.tree_users.item(selection[0])
            user_id = item["values"][0]

            # Llamamos al método que carga los datos y abre la ventana
            self.abrir_detalle_usuario_por_id(user_id)
        except Exception as e:
            messagebox.showerror("Error", f"Error al identificar sujeto: {e}")

    # 2. El que realmente carga la info del modelo v2 y abre la ventana
    def abrir_detalle_usuario_por_id(self, user_id):
        try:
            # En la v2, el modelo nos da (DiccionarioDatos, DataFrameDerechos)
            user_data, derechos = self.model.get_sujeto_detalle(user_id)
            # Obtenemos el balance contable v2
            balance = self.model.obtener_balance_v2(user_id)

            if user_data:
                from view import DetalleUsuarioWindow
                DetalleUsuarioWindow(self.view, self, user_data, balance, derechos)
            else:
                messagebox.showerror("Error", "No se encontraron datos del sujeto.")
        except Exception as e:
            messagebox.showerror("Error", f"Error al abrir expediente: {e}")

    def actualizar_certificados_en_formulario(self, id_sujeto, combo_widget):
        """Cuando seleccionas un usuario en el formulario, cargamos sus certificados"""
        certs = self.model.obtener_certificados_unicos_sujeto(id_sujeto)
        if certs:
            combo_widget['values'] = certs
            combo_widget.current(0)
        else:
            combo_widget['values'] = ["Sin certificados previos"]
            combo_widget.set("Sin certificados previos")
    

    def abrir_edicion_terreno(self, event=None):
        """ Abre la ventana para editar los datos físicos de un terreno seleccionado """
        sel = self.view.tree_terrenos.selection()
        if not sel: 
            messagebox.showwarning("Atención", "Por favor, seleccione un terreno de la lista.")
            return
        
        # Obtenemos los valores de la fila seleccionada
        vals = self.view.tree_terrenos.item(sel[0])["values"]
        
        comunidades = self.model.get_catalogo("CatComunidades")
        
        # --- NUEVO: Cargamos la lista de sujetos para el combobox interactivo de la edición ---
        sujetos = self.model.obtener_lista_sujetos_simple()
        
        from view import EditarTerrenoWindow
        EditarTerrenoWindow(self.view, self, vals, comunidades, sujetos)

    def procesar_edicion_terreno(self, id_derecho, comu_nombre, dueño_nombre, manzana, no_parcela, med_cant, med_un, estatus, acto, no_cert, window, map_u):
        """ Convierte los datos de la interfaz y los manda a guardar al modelo """
        try:
            comu_id = self.model.obtener_id_comunidad_por_nombre(comu_nombre)
            cant = float(med_cant or 0)
            
            # --- NUEVO: Buscamos el ID del titular en el mapa de usuarios ---
            # Si el campo está vacío o no es un titular válido, se guarda como None (NULL en base de datos)
            id_sujeto = map_u.get(dueño_nombre, None)
            
            # Mandamos a guardar los datos incluyendo el ID del Sujeto
            if self.model.actualizar_datos_terreno(id_derecho, comu_id, id_sujeto, manzana, no_parcela, cant, med_un, estatus, acto, no_cert):
                messagebox.showinfo("Éxito", "Datos del terreno actualizados correctamente.")
                window.destroy()
                self.buscar_terrenos() # Refrescar la tabla de la pantalla principal
            else:
                messagebox.showerror("Error", "No se pudieron guardar los cambios en la base de datos.")
        except Exception as e:
            messagebox.showerror("Error", f"Fallo al actualizar: {e}")


    def abrir_edicion_sujeto(self, user_data, window):
        """ Abre la ventana de edición para la información personal del ejidatario """
        from view import EditarUsuarioWindow
        # Le pasamos la ventana de expediente (window) para poder refrescarla al guardar
        EditarUsuarioWindow(window, self, user_data)

    def procesar_edicion_sujeto(self, id_sujeto, nombre, paterno, materno, genero, calidad, curp, tel, window, parent_window):
        """ Guarda los cambios del titular y cierra la cadena de ventanas para refrescar todo """
        try:
            if self.model.actualizar_datos_sujeto(id_sujeto, nombre, paterno, materno, genero, calidad, curp, tel):
                messagebox.showinfo("Éxito", "Datos del ejidatario actualizados correctamente.")
                
                # Cerramos el formulario de edición
                window.destroy()
                
                # --- CORRECCIÓN: Cierra en cascada la ventana de expediente y la de cobros del fondo ---
                try:
                    # parent_window.master es la ventana de cobros (DetalleUsuarioWindow)
                    # Al destruirla, se cierran automáticamente ella y su expediente hijo
                    parent_window.master.destroy() 
                except:
                    parent_window.destroy() # Fallback seguro
                
                self.buscar_usuario()   # Refrescar la tabla del padrón principal
            else:
                messagebox.showerror("Error", "No se pudieron guardar los cambios en la base de datos.")
        except Exception as e:
            messagebox.showerror("Error", f"Fallo al actualizar titular: {e}")


    