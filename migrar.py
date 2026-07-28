import os
import sys
import configparser
import pandas as pd
import pyodbc

# =====================================================================
#  SECCIÓN 1: LEER CONFIGURACIÓN DESDE CONFIG.INI
# =====================================================================
CONFIG_FILE = "config.ini"
EXCEL_RUTA = "Padron_Ejidatarios.xlsx"

def obtener_conexion_desde_ini():
    if not os.path.exists(CONFIG_FILE):
        print(f"\n[ERROR] No se encontró el archivo de configuración '{CONFIG_FILE}'.")
        print("Asegúrate de que exista en la misma carpeta que este programa.")
        input("\nPresiona Enter para salir...")
        sys.exit(1)

    try:
        config = configparser.ConfigParser()
        config.read(CONFIG_FILE)
        
        server = config.get('DATABASE', 'server')
        database = config.get('DATABASE', 'database')
        user = config.get('DATABASE', 'user')
        password = config.get('DATABASE', 'password')
        
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={server};"
            f"DATABASE={database};"
            f"UID={user};"
            f"PWD={password};"
        )
        return conn_str
    except Exception as e:
        print(f"\n[ERROR] Al leer el archivo '{CONFIG_FILE}': {e}")
        print("Verifica que las secciones y claves estén bien escritas.")
        input("\nPresiona Enter para salir...")
        sys.exit(1)

# =====================================================================
#  SECCIÓN 2: PROCESAMIENTO Y MIGRACIÓN EXACTA
# =====================================================================
def ejecutar_migracion():
    conn_str = obtener_conexion_desde_ini()

    if not os.path.exists(EXCEL_RUTA):
        print(f"\n[ERROR] No se pudo encontrar el archivo Excel en la ruta: '{EXCEL_RUTA}'")
        print("Asegúrate de que el archivo esté en la misma carpeta que este programa.")
        input("\nPresiona Enter para salir...")
        return

    print("====================================================")
    print(" INICIANDO PROCESAMIENTO DEL EXCEL")
    print("====================================================")
    
    try:
        df = pd.read_excel(EXCEL_RUTA)
        df.columns = [
            'cve_sujeto', 'apellido_paterno', 'apellido_materno', 'nombre', 'genero', 'calidad_agraria',
            'cant_parcelarios', 'no_cert_parcelario', 'no_parcela',
            'cant_uso_comun', 'no_cert_uso_comun', 'acto_juridico', 'estatus'
        ]

        columnas_titular = ['cve_sujeto', 'apellido_paterno', 'apellido_materno', 'nombre', 'genero', 'calidad_agraria']
        df[columnas_titular] = df[columnas_titular].ffill()
        df = df.fillna("")

    except Exception as e:
        print(f"\n[ERROR] Ocurrió un fallo al leer o estructurar el Excel: {e}")
        input("\nPresiona Enter para salir...")
        return

    try:
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
    except Exception as e:
        print(f"\n[ERROR] No se pudo conectar a SQL Server:")
        print(f"Detalle: {e}")
        input("\nPresiona Enter para salir...")
        return

    sujetos_migrados = 0
    derechos_migrados = 0

    # Función ayudante para mapear de forma inteligente los datos de celdas agrupadas
    def obtener_valor_lista(lista, index, default=""):
        if not lista:
            return default
        if len(lista) == 1:
            return lista[0] # Si solo hay una línea, se repite para todos los certificados
        if index < len(lista):
            return lista[index] # Si hay varias, se asocia con su índice correspondiente
        return default

    print("\nInsertando Titulares de forma única (Padrón)...")
    titulares_unicos = df.drop_duplicates(subset=['cve_sujeto'])
    
    for _, row in titulares_unicos.iterrows():
        val_sujeto = str(row['cve_sujeto']).strip()
        if not val_sujeto or val_sujeto == "" or val_sujeto.upper() == "S/N":
            continue
        
        id_sujeto = int(float(val_sujeto))
        paterno = str(row['apellido_paterno']).strip().upper()
        materno = str(row['apellido_materno']).strip().upper()
        nombre = str(row['nombre']).strip().upper()
        nombre_completo = f"{nombre} {paterno} {materno}".strip()
        genero = str(row['genero']).strip().upper() or "M"
        calidad = str(row['calidad_agraria']).strip().upper()

        try:
            # Comprobar si ya existe en la base de datos
            cursor.execute("SELECT 1 FROM Sujetos WHERE IdSujeto = ?", id_sujeto)
            if not cursor.fetchone():
                cursor.execute("""
                    INSERT INTO Sujetos (IdSujeto, Nombre, ApePaterno, ApeMaterno, CalidadAgraria, TipoSujeto, CURP, Telefono, Genero)
                    VALUES (?, ?, ?, ?, ?, 'FÍSICA', '', '', ?)
                """, id_sujeto, nombre, paterno, materno, calidad, genero)
                sujetos_migrados += 1
        except Exception as e:
            print("\n[!] ERROR CRÍTICO AL INSERTAR TITULAR:")
            print(f"Titular: {nombre} {paterno} (ID: {id_sujeto})")
            print(f"Detalle de SQL Server: {e}")
            conn.rollback()
            conn.close()
            input("\nPresiona Enter para salir...")
            sys.exit(1)

    # Guardar cambios de los titulares para asegurar que existan los IDs
    conn.commit()

    print("\nInsertando Certificados y Derechos Agrarios...")
    for _, row in df.iterrows():
        try:
            val_sujeto = str(row['cve_sujeto']).strip()
            if not val_sujeto or val_sujeto == "" or val_sujeto.upper() == "S/N":
                continue

            id_sujeto = int(float(val_sujeto))
            
            # Separamos todas las celdas que puedan contener múltiples líneas por saltos de línea (\n)
            certificados_p = [c.strip() for c in str(row['no_cert_parcelario']).split('\n') if c.strip()]
            parcelas_p = [p.strip() for p in str(row['no_parcela']).split('\n') if p.strip()]
            actos_p = [a.strip() for a in str(row['acto_juridico']).split('\n') if a.strip()]
            estatus_p = [e.strip() for e in str(row['estatus']).split('\n') if e.strip()]

            # --- 1. PROCESAR CERTIFICADOS PARCELARIOS APILADOS ---
            for idx, cert in enumerate(certificados_p):
                if cert and cert != "0" and cert != "0.0":
                    if cert.endswith(".0"):
                        cert = cert[:-2]
                    
                    # Obtenemos los valores correspondientes para esta posición usando nuestro helper
                    parc = obtener_valor_lista(parcelas_p, idx, 'S/N')
                    acto = obtener_valor_lista(actos_p, idx, '')
                    estatus_excel = obtener_valor_lista(estatus_p, idx, '')

                    if "CESIÓN" in estatus_excel.upper() or "CESION" in estatus_excel.upper():
                        estatus_db = "En Proceso de Cesión"
                    else:
                        estatus_db = "Vendido"

                    try:
                        cursor.execute("SELECT 1 FROM DerechosAgrarios WHERE NoCertificado = ?", cert)
                        if not cursor.fetchone():
                            cursor.execute("""
                                INSERT INTO DerechosAgrarios (IdSujeto, NoCertificado, TipoCertificado, Manzana, NoParcela, MedidaCantidad, MedidaUnidad, EstatusVenta, ActoJuridico, ComunidadId, EstatusTitulo)
                                VALUES (?, ?, 'PARCELARIO', '0', ?, 0.0, 'M2', ?, ?, 1, 'Entregado')
                            """, id_sujeto, cert, parc, estatus_db, acto)
                            derechos_migrados += 1
                    except Exception as e:
                        print("\n[!] ERROR CRÍTICO AL INSERTAR CERTIFICADO PARCELARIO:")
                        print(f"Titular ID: {id_sujeto} | Certificado: {cert}")
                        print(f"Detalle de SQL Server: {e}")
                        conn.rollback()
                        conn.close()
                        input("\nPresiona Enter para salir...")
                        sys.exit(1)

            # --- 2. PROCESAR CERTIFICADOS DE USO COMÚN APILADOS ---
            certificados_uc = [c.strip() for c in str(row['no_cert_uso_comun']).split('\n') if c.strip()]
            
            for idx, cert in enumerate(certificados_uc):
                if cert and cert != "0" and cert != "0.0":
                    if cert.endswith(".0"):
                        cert = cert[:-2]

                    # Obtenemos los valores correspondientes
                    acto = obtener_valor_lista(actos_p, idx, '')
                    estatus_excel = obtener_valor_lista(estatus_p, idx, '')

                    if "CESIÓN" in estatus_excel.upper() or "CESION" in estatus_excel.upper():
                        estatus_db = "En Proceso de Cesión"
                    else:
                        estatus_db = "Vendido"

                    try:
                        cursor.execute("SELECT 1 FROM DerechosAgrarios WHERE NoCertificado = ?", cert)
                        if not cursor.fetchone():
                            cursor.execute("""
                                INSERT INTO DerechosAgrarios (IdSujeto, NoCertificado, TipoCertificado, Manzana, NoParcela, MedidaCantidad, MedidaUnidad, EstatusVenta, ActoJuridico, ComunidadId, EstatusTitulo)
                                VALUES (?, ?, 'USO COMÚN', 'Uso Común', 'Uso Común', 0.0, 'M2', ?, ?, 1, 'Entregado')
                            """, id_sujeto, cert, estatus_db, acto)
                            derechos_migrados += 1
                    except Exception as e:
                        print("\n[!] ERROR CRÍTICO AL INSERTAR CERTIFICADO DE USO COMÚN:")
                        print(f"Titular ID: {id_sujeto} | Certificado: {cert}")
                        print(f"Detalle: {e}")
                        conn.rollback()
                        conn.close()
                        input("\nPresiona Enter para salir...")
                        sys.exit(1)

        except Exception as e:
            print(f"[!] Error general en fila del titular ID {row['cve_sujeto']}: {e}")

    conn.commit()
    conn.close()

    print("\n====================================================")
    print(" MIGRACIÓN COMPLETADA EXITOSAMENTE")
    print("====================================================")
    print(f" [+] Titulares registrados en Padrón: {sujetos_migrados}")
    print(f" [+] Certificados de derechos registrados: {derechos_migrados}")
    print("====================================================")
    
    input("\nPresiona Enter para cerrar el programa...")

if __name__ == "__main__":
    ejecutar_migracion()