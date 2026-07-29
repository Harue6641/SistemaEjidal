import pyodbc
import pandas as pd
from tkinter import messagebox
import warnings
import configparser
import os

warnings.filterwarnings("ignore", category=UserWarning)

class SACEModelV2:
    def __init__(self):
        config = configparser.ConfigParser()
        if not os.path.exists("config.ini"):
            config["DATABASE"] = {
                "server": r"MAMALONA\SQLSERVER1",
                "database": "SACE_V2",
                "user": "sa",
                "password": "1234",
            }
            with open("config.ini", "w") as configfile:
                config.write(configfile)

        config.read("config.ini")
        self.conn_str = (
            "Driver={ODBC Driver 17 for SQL Server};"
            f"Server={config['DATABASE']['server']};"
            f"Database={config['DATABASE']['database']};"
            f"UID={config['DATABASE']['user']};"
            f"PWD={config['DATABASE']['password']};"
            "TrustServerCertificate=yes;Connection Timeout=2;"
        )

    def get_connection(self):
        try:
            return pyodbc.connect(self.conn_str)
        except Exception as e:
            print(f"Error Crítico de Conexión: {e}")
            return None

    def login(self, user, pwd):
        conn = self.get_connection()
        if not conn: return False
        cursor = conn.cursor()
        cursor.execute("SELECT Usuario, NivelAcceso FROM AdminUsuarios WHERE Usuario=? AND Password=?", (user, pwd))
        data = cursor.fetchone()
        conn.close()
        return data if data else False


    def registrar_sujeto(self, id_s, nom, pat, mat, calidad, tipo, curp, tel, genero="M"):
        """ Llama al SP para insertar y bitacorear automáticamente, luego guarda el Género """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            # 1. Llamamos al procedimiento almacenado existente con sus 8 parámetros de siempre
            cursor.execute("{CALL sp_RegistrarSujeto (?, ?, ?, ?, ?, ?, ?, ?)}", 
                           (id_s, nom, pat, mat, calidad, tipo, curp, tel))
            
            # 2. Guardamos el género de forma directa mediante un UPDATE en Python
            cursor.execute("""
                UPDATE Sujetos 
                SET Genero = ? 
                WHERE IdSujeto = ?
            """, genero, id_s)
            
            conn.commit()
            return True
        except Exception as e:
            # tkinter.messagebox se encarga de mostrar el error
            messagebox.showerror("Error SQL", f"No se pudo registrar: {e}")
            return False
        finally: 
            conn.close()

    def buscar_sujetos_avanzado(self, busqueda="", calidad="Todos", orden_por="Nombre", direccion="ASC"):
        """ Asegúrate de reemplazar esta función completa en tu model.py """
        conn = self.get_connection()
        if not conn: return pd.DataFrame()
        try:
            query = """
                SELECT s.IdSujeto, s.NombreCompleto, s.Genero, s.CalidadAgraria,
                       COUNT(d.NoCertificado) as CantidadCertificados,
                       ISNULL(STRING_AGG(CAST(d.NoCertificado AS VARCHAR), ', '), 'S/N') as Certificados
                FROM Sujetos s
                LEFT JOIN DerechosAgrarios d ON s.IdSujeto = d.IdSujeto
                WHERE (s.NombreCompleto LIKE ? OR CAST(s.IdSujeto AS VARCHAR) LIKE ?)
            """
            params = [f"%{busqueda}%", f"%{busqueda}%"]
            if calidad != "Todos":
                query += " AND s.CalidadAgraria = ?"
                params.append(calidad)
            
            # Ordenamiento dinámico
            if orden_por == "Id":
                query += f" GROUP BY s.IdSujeto, s.NombreCompleto, s.Genero, s.CalidadAgraria ORDER BY s.IdSujeto {direccion}"
            else:
                query += f" GROUP BY s.IdSujeto, s.NombreCompleto, s.Genero, s.CalidadAgraria ORDER BY s.NombreCompleto {direccion}"
            
            df = pd.read_sql(query, conn, params=params)
            return df
        except Exception as e:
            print(f"Error en buscar_sujetos_avanzado: {e}")
            return pd.DataFrame()
        finally:
            conn.close()

    def get_sujeto_detalle(self, id_sujeto):
        """ Obtiene el expediente de datos de un ejidatario de forma individual """
        conn = self.get_connection()
        if not conn: return None, pd.DataFrame()
        try:
            cursor = conn.cursor()
            # Seleccionamos s.Nombre (el primer nombre individual) y s.NombreCompleto por separado
            cursor.execute("""
                SELECT IdSujeto, Nombre, ApePaterno, ApeMaterno, NombreCompleto, CalidadAgraria, CURP, Telefono, Genero 
                FROM Sujetos 
                WHERE IdSujeto = ?
            """, id_sujeto)
            row = cursor.fetchone()
            if not row:
                return None, pd.DataFrame()
            
            # Guardamos los datos mapeándolos individualmente de forma correcta
            user_data = {
                "IdSujeto": row[0],
                "Nombre": row[1],        # <-- Nombre de pila individual (ej: MANUEL)
                "ApePaterno": row[2],    # <-- Apellido Paterno (ej: CASTAÑEDA)
                "ApeMaterno": row[3],    # <-- Apellido Materno (ej: IBARBOL)
                "NombreCompleto": row[4],
                "CalidadAgraria": row[5],
                "CURP": row[6],
                "Telefono": row[7],
                "Genero": row[8]
            }
            
            # --- CORRECCIÓN: Agregamos LEFT JOIN para traer el nombre de la comunidad ---
            query_derechos = """
                SELECT d.*, c.Nombre as Comunidad 
                FROM DerechosAgrarios d
                LEFT JOIN CatComunidades c ON d.ComunidadId = c.Id
                WHERE d.IdSujeto = ?
            """
            derechos = pd.read_sql(query_derechos, conn, params=[id_sujeto])
            return user_data, derechos
        except Exception as e:
            print(f"Error en get_sujeto_detalle: {e}")
            return None, pd.DataFrame()
        finally:
            conn.close()
    
    def obtener_lista_sujetos_simple(self):
        """ Retorna una lista de (IdSujeto, NombreCompleto) para los menús de selección """
        conn = self.get_connection()
        if not conn: return []
        try:
            cursor = conn.cursor()
            # En la v2 la tabla es Sujetos y la columna NombreCompleto es calculada
            cursor.execute("SELECT IdSujeto, NombreCompleto FROM Sujetos ORDER BY NombreCompleto")
            data = cursor.fetchall()
            return data
        except Exception as e:
            print(f"Error al obtener lista de sujetos: {e}")
            return []
        finally:
            conn.close()

    # ==========================================
    # 2. DERECHOS AGRARIOS (Tierras)
    # ==========================================
    def registrar_derecho_agrario(self, datos):
        # datos: (IdSujeto, NoCert, TipoCert, NoParc, Acto, ComuId, Cant, Unid, Manzana)
        id_sujeto, no_cert, tipo_cert, lote, acto, comu_id, cant, unid, manzana = datos
        
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            # --- MURO DE CONTENCIÓN ---
            # Verificar si ya existe un terreno con esa manzana y lote en esa comunidad
            cursor.execute("""
                SELECT COUNT(*) FROM DerechosAgrarios 
                WHERE ComunidadId = ? AND Manzana = ? AND NoParcela = ?
            """, (comu_id, manzana, lote))
            
            existe = cursor.fetchone()[0]
            if existe > 0:
                messagebox.showwarning("Terreno Duplicado", 
                                       f"El terreno con Manzana '{manzana}' y Lote/Parcela '{lote}' ya está registrado en esta comunidad.")
                return False
                
            # Si no existe, procedemos al guardado normal
            cursor.execute("{CALL sp_RegistrarDerecho (?,?,?,?,?,?,?,?,?)}", datos)
            conn.commit()
            return True
        except Exception as e:
            print(f"Error al registrar derecho agrario: {e}")
            return False
        finally: 
            conn.close()

    def procesar_traspaso_v2(self, id_derecho, id_nuevo_dueno, anterior_nom, nuevo_nom, tipo_tramite, costo, admin):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            # 1. Actualizar dueño en el derecho
            cursor.execute("UPDATE DerechosAgrarios SET IdSujeto = ? WHERE IdDerecho = ?", (id_nuevo_dueno, id_derecho))
            
            # 2. Insertar en HistorialTraspasos (Como el diagrama)
            cursor.execute("""
                INSERT INTO HistorialTraspasos (DerechoId, PropietarioAnterior, PropietarioNuevo, TipoTramite, UsuarioRegistro)
                VALUES (?, ?, ?, ?, ?)
            """, (id_derecho, anterior_nom, nuevo_nom, tipo_tramite, admin))

            cursor.execute("""
                UPDATE DerechosAgrarios 
                SET EstatusVenta = 'En Proceso de Cesión' 
                WHERE IdDerecho = ?
                """, id_derecho)
            
            # 3. Si hay un costo, generar cargo al nuevo dueño
            if costo > 0:
                self.registrar_movimiento_v2(id_nuevo_dueno, 'Cargo', 'Traspaso Terreno', costo, f"Tramite: {tipo_tramite}", admin)
            
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally: conn.close()

    # --- REEMPLAZO EN model.py ---
    # --- REEMPLAZO EN model.py ---
    def buscar_terrenos_avanzado(self, comunidad, lote, estado, certificado="", orden_por="Id"):
        """ Asegúrate de reemplazar esta versión en tu model.py para alinearlo con la vista """
        conn = self.get_connection()
        if not conn: return pd.DataFrame()
        try:
            # --- CORRECCIÓN: Agregamos d.Manzana de vuelta al SELECT ---
            query = """
                SELECT d.IdDerecho as Id, c.Nombre as Comunidad, d.NoCertificado, 
                       d.Manzana, -- <-- RESTAURADO EN LA CONSULTA
                       d.NoParcela AS Lote,
                       d.MedidaCantidad, d.MedidaUnidad, 0.0 as PrecioBase, 
                       d.EstatusVenta, s.NombreCompleto, d.ActoJuridico
                FROM DerechosAgrarios d
                LEFT JOIN CatComunidades c ON d.ComunidadId = c.Id
                LEFT JOIN Sujetos s ON d.IdSujeto = s.IdSujeto
                WHERE 1=1
            """
            params = []
            
            if comunidad and comunidad != "Todas":
                query += " AND c.Nombre = ?"; params.append(comunidad)
            
            if lote and lote != "0" and lote != "":
                query += " AND d.NoParcela LIKE ?"; params.append(f"%{lote}%")
                
            if estado != "Todos":
                query += " AND d.EstatusVenta = ?"; params.append(estado)

            if certificado and certificado != "":
                query += " AND d.NoCertificado LIKE ?"; params.append(f"%{certificado}%")

            if orden_por == "Comunidad":
                query += " ORDER BY c.Nombre, d.NoParcela"
            else:
                query += " ORDER BY d.IdDerecho"
                
            df = pd.read_sql(query, conn, params=params)
            return df
        except Exception as e:
            print(f"Error en buscar_terrenos_avanzado: {e}")
            return pd.DataFrame()
        finally:
            conn.close()

    def procesar_venta_terreno(self, id_t, id_u, costo, ant, tit, admin, no_certificado):
        """ Invoca el procedimiento sp_ProcesarVentaDerecho en SQL Server incluyendo el Certificado """
        conn = self.get_connection()
        if not conn: return False
        try:
            cursor = conn.cursor()
            # Se añade el séptimo parámetro para el número de certificado
            cursor.execute("{CALL sp_ProcesarVentaDerecho (?, ?, ?, ?, ?, ?, ?)}", 
                           (id_t, id_u, costo, ant, tit, admin, no_certificado))
            conn.commit()
            return True
        except Exception as e:
            print(f"Error en model.procesar_venta_terreno: {e}")
            return False
        finally:
            conn.close()
    

    # ==========================================
    # 3. CONTABILIDAD (Movimientos)
    # ==========================================
    def obtener_balance_v2(self, id_sujeto):
        conn = self.get_connection()
        cursor = conn.cursor()
        # Llamamos al procedimiento que suma todo
        row = cursor.execute("{CALL sp_ObtenerBalanceSujeto (?)}", (id_sujeto,)).fetchone()
        conn.close()
        return {
            "saldo_final": float(row[0] or 0),
            "terreno": float(row[1] or 0),
            "aportaciones": float(row[2] or 0)
        }

    def registrar_movimiento_v2(self, id_s, tipo, concepto, monto, detalles, usuario):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("{CALL sp_RegistrarMovimiento (?, ?, ?, ?, ?, ?)}", 
                           (id_s, tipo, concepto, monto, detalles, usuario))
            conn.commit()
            return True
        except: return False
        finally: conn.close()

    def obtener_historial_v2(self, id_p):
        conn = self.get_connection()
        query = "SELECT FechaMovimiento, ConceptoCategoria, Detalles, TipoMovimiento, Monto FROM Movimientos WHERE IdSujeto=? ORDER BY FechaMovimiento DESC"
        df = pd.read_sql(query, conn, params=[id_p])
        conn.close()
        return df
    
    def obtener_desglose_deuda(self, id_sujeto):
        conn = self.get_connection()
        # Traemos el nombre completo del concepto para que coincida con el abono
        query = """
            SELECT ConceptoCategoria as Concepto, 
                   ROUND(SUM(CASE WHEN TipoMovimiento = 'Cargo' THEN Monto ELSE -Monto END), 2) as Saldo
            FROM Movimientos 
            WHERE IdSujeto = ?
            GROUP BY ConceptoCategoria
            HAVING ROUND(SUM(CASE WHEN TipoMovimiento = 'Cargo' THEN Monto ELSE -Monto END), 2) > 0.01
        """
        df = pd.read_sql(query, conn, params=[id_sujeto])
        conn.close()
        return df

    # ==========================================
    # 4. GASTOS Y DONATIVOS (No estaban en la anterior)
    # ==========================================
    def registrar_gasto_v2(self, datos):
        # (Concepto, PagadoA, Monto, AutorizadoPor, Detalles)
        conn = self.get_connection()
        if not conn: return False
        try:
            cursor = conn.cursor()
            query = "INSERT INTO Gastos (Concepto, PagadoA, Monto, AutorizadoPor, Detalles) VALUES (?,?,?,?,?)"
            cursor.execute(query, datos)
            conn.commit()
            return True # <-- INDISPENSABLE: Retornar True si todo salió bien
        except Exception as e:
            print(f"Error en registrar_gasto_v2: {e}")
            return False
        finally:
            conn.close()

    def registrar_donativo_v2(self, datos):
        # (Benefactor, Beneficiario, Monto, Detalles)
        conn = self.get_connection()
        if not conn: return False
        try:
            cursor = conn.cursor()
            query = "INSERT INTO Donativos (Benefactor, Beneficiario, Monto, Detalles) VALUES (?,?,?,?)"
            cursor.execute(query, datos)
            conn.commit()
            return True # <-- INDISPENSABLE: Retornar True si todo salió bien
        except Exception as e:
            print(f"Error en registrar_donativo_v2: {e}")
            return False
        finally:
            conn.close()

    def get_donativos(self, term=""):
        """ Obtiene el listado de donativos de la base de datos con filtro de búsqueda """
        conn = self.get_connection()
        if not conn: return pd.DataFrame()
        try:
            # Consulta segura que busca coincidencias en Benefactor o en Beneficiario
            query = """
                SELECT * FROM Donativos 
                WHERE Benefactor LIKE ? OR Beneficiario LIKE ?
            """
            params = [f"%{term}%", f"%{term}%"]
            df = pd.read_sql(query, conn, params=params)
            return df
        except Exception as e:
            print(f"Error en get_donativos con filtro: {e}")
            # Fallback seguro: si falla el filtro por algún nombre de columna, intenta traer todo
            try:
                return pd.read_sql("SELECT * FROM Donativos", conn)
            except:
                return pd.DataFrame()
        finally:
            conn.close()

    def buscar_gastos(self, term=""):
        """ Obtiene el listado de egresos/gastos de la base de datos con filtro de búsqueda """
        conn = self.get_connection()
        if not conn: return pd.DataFrame()
        try:
            # Consulta segura que busca coincidencias en Concepto o en PagadoA
            query = """
                SELECT * FROM Gastos 
                WHERE Concepto LIKE ? OR PagadoA LIKE ?
            """
            params = [f"%{term}%", f"%{term}%"]
            df = pd.read_sql(query, conn, params=params)
            return df
        except Exception as e:
            print(f"Error en buscar_gastos con filtro: {e}")
            # Fallback seguro: si falla el filtro por algún nombre de columna, intenta traer todo
            try:
                return pd.read_sql("SELECT * FROM Gastos", conn)
            except:
                return pd.DataFrame()
        finally:
            conn.close()

    # ==========================================
    # 5. CATÁLOGOS Y BITÁCORA
    # ==========================================
    def get_catalogo(self, tabla):
        conn = self.get_connection()
        if not conn: return []
        cursor = conn.cursor()
        cursor.execute(f"SELECT Nombre FROM {tabla} ORDER BY Nombre")
        res = [row[0] for row in cursor.fetchall()]
        conn.close(); return res

    def obtener_bitacora(self):
        conn = self.get_connection()
        df = pd.read_sql("SELECT TOP 500 FechaHora, Usuario, Accion, Tabla, Detalle FROM Bitacora ORDER BY FechaHora DESC", conn)
        conn.close(); return df
    
    def actualizar_estatus_titulo(self, id_derecho, nuevo_estatus):
        """ Actualiza el estatus del título en la tabla DerechosAgrarios """
        conn = self.get_connection()
        if not conn: return False
        try:
            cursor = conn.cursor()
            cursor.execute("UPDATE DerechosAgrarios SET EstatusTitulo = ? WHERE IdDerecho = ?", 
                           (nuevo_estatus, id_derecho))
            conn.commit()
            return True
        except Exception as e:
            print(f"Error al actualizar título: {e}")
            return False
        finally:
            conn.close()

    def obtener_certificados_de_sujeto(self, id_sujeto):
        """ Trae la lista de números de certificado únicos que ya tiene el usuario """
        conn = self.get_connection()
        query = "SELECT DISTINCT NoCertificado FROM DerechosAgrarios WHERE IdSujeto = ? AND NoCertificado IS NOT NULL"
        df = pd.read_sql(query, conn, params=[id_sujeto])
        conn.close()
        return df['NoCertificado'].tolist()
    
    def buscar_sujetos_con_certificados(self, busqueda=""):
        """Trae a los sujetos y concatena sus certificados para la tabla principal"""
        conn = self.get_connection()
        query = """
            SELECT s.IdSujeto, s.NombreCompleto, s.CalidadAgraria,
                   ISNULL(STRING_AGG(CAST(d.NoCertificado AS VARCHAR), ', '), 'Sin Certificado') as Certificados
            FROM Sujetos s
            LEFT JOIN DerechosAgrarios d ON s.IdSujeto = d.IdSujeto
            WHERE UPPER(s.NombreCompleto) LIKE UPPER(?) OR CAST(s.IdSujeto AS VARCHAR) LIKE ?
            GROUP BY s.IdSujeto, s.NombreCompleto, s.CalidadAgraria
            ORDER BY s.NombreCompleto
        """
        df = pd.read_sql(query, conn, params=[f"%{busqueda}%", f"%{busqueda}%"])
        conn.close()
        return df

    def obtener_certificados_unicos_sujeto(self, id_sujeto):
        """Trae la lista de certificados (sin repetir) de un dueño"""
        conn = self.get_connection()
        query = "SELECT DISTINCT NoCertificado FROM DerechosAgrarios WHERE IdSujeto = ?"
        df = pd.read_sql(query, conn, params=[id_sujeto])
        conn.close()
        return df['NoCertificado'].tolist()
    

    def obtener_reporte_rango(self, tipo, fi, ff):
        """
        Realiza la consulta SQL Server y devuelve un DataFrame estructurado
        con las 5 columnas exactas del diseño de tu reporte.
        """
        import pandas as pd

        # Aseguramos el rango completo del día: desde las 00:00:00 de fi hasta las 23:59:59 de ff
        fi_dt = fi.replace(hour=0, minute=0, second=0)
        ff_dt = ff.replace(hour=23, minute=59, second=59)

        if tipo == "Movimientos":
            # Extraemos Abonos (Pagos recibidos) con la fecha en lugar del usuario
            query = """
                SELECT 
                    S.NombreCompleto AS Usuario,
                    M.ConceptoCategoria AS Concepto,
                    M.TipoMovimiento AS Tipo,
                    M.Monto AS Monto,
                    M.FechaMovimiento AS Fecha -- <--- CORRECCIÓN: Traemos la fecha en la quinta posición (posición 4)
                FROM Movimientos M
                JOIN Sujetos S ON M.IdSujeto = S.IdSujeto
                WHERE M.TipoMovimiento = 'Abono' -- <--- CORRECCIÓN CONTABLE CLAVE
                  AND M.FechaMovimiento BETWEEN ? AND ?
                ORDER BY M.FechaMovimiento DESC
            """
        elif tipo == "Gastos":
            # --- CORRECCIÓN: Traemos la fecha física real en la quinta columna ---
            query = """
                SELECT 
                    G.PagadoA AS Usuario,
                    G.Concepto AS Concepto,
                    'Gasto' AS Tipo,
                    G.Monto AS Monto,
                    G.Fecha AS Fecha -- <--- CORRECCIÓN: Traemos la fecha del egreso (antes era G.AutorizadoPor)
                FROM Gastos G
                WHERE G.Fecha BETWEEN ? AND ?
                ORDER BY G.Fecha DESC
            """
        elif tipo == "Donativos":
            # --- CORRECCIÓN: Traemos la fecha física real en la quinta columna ---
            query = """
                SELECT 
                    D.Benefactor AS Usuario,
                    ISNULL(D.Detalles, 'Donativo Recibido') AS Concepto,
                    'Donativo' AS Tipo,
                    D.Monto AS Monto,
                    D.Fecha AS Fecha -- <--- CORRECCIÓN: Traemos la fecha del donativo (antes era 'N/A')
                FROM Donativos D
                WHERE D.Fecha BETWEEN ? AND ?
                ORDER BY D.Fecha DESC
            """
        else:
            return pd.DataFrame(), None

        conexion_activa = None
        for nombre_attr in ['conn', 'conexion', 'connection', 'db', 'engine']:
            if hasattr(self, nombre_attr):
                conexion_activa = getattr(self, nombre_attr)
                break

        if conexion_activa is None:
            conexion_activa = self.get_connection()

        try:
            df = pd.read_sql(query, conexion_activa, params=[fi_dt, ff_dt])
            return df, None
        except Exception as e:
            try:
                cursor = conexion_activa.cursor()
                cursor.execute(query, (fi_dt, ff_dt))
                columnas = [col[0] for col in cursor.description]
                filas = [list(fila) for fila in cursor.fetchall()]
                df = pd.DataFrame(filas, columns=columnas)
                return df, None
            except Exception as inner_error:
                raise Exception(f"Error al ejecutar la consulta en el reporte de rango: {inner_error}")
        finally:
            if conexion_activa:
                try:
                    conexion_activa.close()
                except Exception:
                    pass

    def get_catalogo_completo(self, tabla):
        """Retorna una lista de tuplas (Id, Nombre) para mapear correctamente los IDs reales de la base de datos"""
        conn = self.get_connection()
        if not conn: return []
        cursor = conn.cursor()
        cursor.execute(f"SELECT Id, Nombre FROM {tabla} ORDER BY Nombre")
        res = [(row[0], row[1]) for row in cursor.fetchall()]
        conn.close()
        return res
    
    def obtener_id_comunidad_por_nombre(self, nombre):
        """ Busca el ID de una comunidad en base a su nombre """
        conn = self.get_connection()
        if not conn: return 1
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT Id FROM CatComunidades WHERE Nombre = ?", nombre)
            row = cursor.fetchone()
            return row[0] if row else 1
        except:
            return 1
        finally:
            conn.close()

    def actualizar_datos_terreno(self, id_derecho, comunidad_id, id_sujeto, manzana, no_parcela, medida_cantidad, medida_unidad, estatus, acto_juridico, no_certificado):
        """ Actualiza los datos físicos y el dueño de un terreno en la base de datos """
        conn = self.get_connection()
        if not conn: return False
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE DerechosAgrarios
                SET ComunidadId = ?,
                    IdSujeto = ?, -- <-- Ahora podemos cambiar el dueño desde la edición
                    Manzana = ?,
                    NoParcela = ?,
                    MedidaCantidad = ?,
                    MedidaUnidad = ?,
                    EstatusVenta = ?,
                    ActoJuridico = ?,
                    NoCertificado = ?
                WHERE IdDerecho = ?
            """, comunidad_id, id_sujeto, manzana, no_parcela, medida_cantidad, medida_unidad, estatus, acto_juridico, no_certificado, id_derecho)
            conn.commit()
            return True
        except Exception as e:
            print(f"Error al actualizar terreno: {e}")
            return False
        finally:
            conn.close()


    def actualizar_datos_sujeto(self, id_sujeto, nombre, paterno, materno, genero, calidad, curp, telefono):
        """ Guarda los cambios de información personal del ejidatario en SQL Server """
        conn = self.get_connection()
        if not conn: return False
        try:
            cursor = conn.cursor()
            # Nota: No modificamos la columna NombreCompleto porque es calculada de forma automática por SQL Server
            cursor.execute("""
                UPDATE Sujetos
                SET Nombre = ?,
                    ApePaterno = ?,
                    ApeMaterno = ?,
                    Genero = ?,
                    CalidadAgraria = ?,
                    CURP = ?,
                    Telefono = ?
                WHERE IdSujeto = ?
            """, nombre, paterno, materno, genero, calidad, curp, telefono, id_sujeto)
            conn.commit()
            return True
        except Exception as e:
            print(f"Error al actualizar sujeto: {e}")
            return False
        finally:
            conn.close()


    def existe_sujeto(self, id_sujeto):
        """ Comprueba si un ID de ejidatario ya existe en el padrón """
        conn = self.get_connection()
        if not conn: return False
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM Sujetos WHERE IdSujeto = ?", id_sujeto)
            return cursor.fetchone() is not None
        except:
            return False
        finally:
            conn.close()