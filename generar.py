import pyodbc
import random

# --- CONFIGURACIÓN ---
CANTIDAD_A_GENERAR = 200

# Listas para generar nombres aleatorios
nombres = ["Juan", "Pedro", "María", "José", "Ana", "Luis", "Guadalupe", "Francisco", "Juana", "Antonio", "Jesús", "Miguel", "Elena", "Rosa", "Carmen", "Jorge", "Verónica", "Oscar", "Silvia", "Diego"]
apellidos = ["García", "Martínez", "López", "González", "Pérez", "Rodríguez", "Sánchez", "Ramírez", "Cruz", "Flores", "Gómez", "Morales", "Vázquez", "Jiménez", "Reyes", "Díaz", "Torres", "Gutiérrez", "Ruiz"]
colonias = ["Centro", "Norte", "Sur", "La Joya", "El Pedregal", "San Miguel", "La Esperanza", "Vista Hermosa", "Agrícola"]
tipo_usuario = ["Ejidatario", "Normal"]
estatus_titulo = ["Titulado", "No Titulado", "No Aplica"]

# Conexión (La misma que en tu model.py)
conn_str = (
    "Driver={ODBC Driver 17 for SQL Server};"
    r"Server=MAMALONA\SQLSERVER1;"
    "Database=EjidoDB;"
    "UID=sa;"
    "PWD=1234;"
    "TrustServerCertificate=yes;"
)

def generar():
    try:
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        print(f"Conectado. Generando {CANTIDAD_A_GENERAR} registros...")

        for i in range(CANTIDAD_A_GENERAR):
            # Crear datos aleatorios
            nombre_completo = f"{random.choice(nombres)} {random.choice(apellidos)} {random.choice(apellidos)}"
            tipo = random.choice(tipo_usuario)
            col = random.choice(colonias)
            terreno = round(random.uniform(100.0, 5000.0), 2) # Entre 100 y 5000
            unidad = "Metros Cuadrados" if terreno < 1000 else "Hectáreas"
            titulo = random.choice(estatus_titulo)

            # Insertar en BD
            query = """INSERT INTO Personas (Nombre, TipoUsuario, Colonia, TerrenoCantidad, TerrenoUnidad, EstatusTitulo)
                       VALUES (?, ?, ?, ?, ?, ?)"""
            cursor.execute(query, (nombre_completo, tipo, col, terreno, unidad, titulo))

            # Opcional: Agregar una deuda inicial aleatoria a algunos
            if random.random() > 0.5: # 50% de probabilidad de tener deuda inicial
                id_generado = cursor.execute("SELECT @@IDENTITY").fetchval()
                monto_deuda = round(random.uniform(500, 10000), 2)
                cursor.execute("""
                    INSERT INTO Movimientos (PersonaId, TipoMovimiento, ConceptoCategoria, Detalles, Monto, FechaMovimiento, AnioCorrespondiente, UsuarioRegistro)
                    VALUES (?, 'Cargo', 'Venta Terreno', 'Deuda Inicial Generada', ?, GETDATE(), 2023, 'script_test')
                """, (id_generado, monto_deuda))

        conn.commit()
        print("¡Listo! Datos generados exitosamente.")
        conn.close()

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    generar()