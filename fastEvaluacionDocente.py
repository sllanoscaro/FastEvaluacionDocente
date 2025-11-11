from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
import hashlib

def generar_hash_licencia(token, salt="UFRO_EVAL_2025"):
    combined = f"{token}{salt}".encode('utf-8')
    return hashlib.sha256(combined).hexdigest()

def validar_licencia(token_ingresado):
    tokens_validos = [
        "e5e4c5800f458d24739d2271bb0d16b7c2783e0134790fb0dcee047b9f3486b8",
    ]
    hash_ingresado = generar_hash_licencia(token_ingresado)

    if hash_ingresado in tokens_validos:
        return True

    return False

def iniciar_sesion_ufro(usuario, contrasena):
    chrome_options = Options()
    # chrome_options.add_argument('--headless')  # Descomenta para modo sin interfaz gráfica
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--start-maximized')
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=chrome_options
    )

    try:
        driver.get("https://intranet.ufro.cl/")
        time.sleep(1)

        campo_usuario = driver.find_element(By.ID, "POPUSERNAME")
        campo_contrasena = driver.find_element(By.ID, "XYZ")

        campo_usuario.clear()
        campo_contrasena.clear()
        campo_usuario.send_keys(usuario)
        campo_contrasena.send_keys(contrasena)

        driver.execute_script("Enviar2()")
        time.sleep(3)

        current_url = driver.current_url
        if "intranet.ufro.cl" in current_url and current_url != "https://intranet.ufro.cl/index.php":
            return driver
        else:
            driver.quit()
            return None

    except Exception as e:
        driver.quit()
        print("si ves esto, se calló la cagá de intranet")
        return None

def filtrar_asignaturas_no_evaluadas(filas):
    filas_no_evaluadas = []
    for fila in filas:
        celdas = fila.find_elements(By.TAG_NAME, "td")
        estado = celdas[3].text.strip()
        if "No Evaluada" in estado:
            filas_no_evaluadas.append(fila)
    return filas_no_evaluadas

def extraer_info_asignatura(celdas):
    return {
        'codigo': celdas[0].text.strip(),
        'nombre': celdas[1].text.strip(),
        'docente': celdas[2].text.strip()
    }

def obtener_tabla_y_filtrar(driver):
    tabla = driver.find_element(By.CSS_SELECTOR, "table.Tabla")
    filas = tabla.find_elements(By.TAG_NAME, "tr")[1:]
    return filtrar_asignaturas_no_evaluadas(filas)

def imprimir_separador(texto=""):
    print("\n" + "="*70)
    if texto:
        print(texto)
        print("="*70)

def evaluar(driver, usuario, contrasena):
    try:
        driver.execute_script("DespliegaMenu('mnu_1',1,'https://intranet.ufro.cl/',1,'N',0);")
        time.sleep(0.2)
        driver.execute_script("MenuN(23,'https://intranet.ufro.cl/alumno/msg_evaluacion.php',2,'N',1)")
        time.sleep(1)
        driver.execute_script("MenuN(24,'https://intranet.ufro.cl/alumno/ev_doce.php',3,'N',1)")
        time.sleep(0.2)

        current_url = driver.current_url

        if "ver_evaluacion.php" in current_url:
            wait = WebDriverWait(driver, 10)

            while True:
                tabla = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table.Tabla")))
                filas = tabla.find_elements(By.TAG_NAME, "tr")[1:]

                filas_no_evaluadas = filtrar_asignaturas_no_evaluadas(filas)

                if not filas_no_evaluadas:
                    imprimir_separador("✓ ¡Todas las asignaturas han sido evaluadas!")
                    break

                imprimir_separador("ASIGNATURAS DISPONIBLES PARA EVALUAR")

                for i, fila in enumerate(filas_no_evaluadas, 1):
                    celdas = fila.find_elements(By.TAG_NAME, "td")
                    info = extraer_info_asignatura(celdas)

                    print(f"\n{i}. Asignatura: {info['codigo']}")
                    print(f"   Nombre: {info['nombre']}")
                    print(f"   Docente: {info['docente']}")

                imprimir_separador()

                eleccion = input("\nIngresa el número de la asignatura que quieres evaluar (0 para salir): ")

                if eleccion == "0":
                    print("Saliendo...")
                    return False

                if not eleccion.isdigit() or int(eleccion) < 1 or int(eleccion) > len(filas_no_evaluadas):
                    print("❌ Elección inválida. Intenta de nuevo.")
                    continue

                filas_no_evaluadas_refresh = obtener_tabla_y_filtrar(driver)

                indice = int(eleccion) - 1
                fila_seleccionada = filas_no_evaluadas_refresh[indice]
                celdas = fila_seleccionada.find_elements(By.TAG_NAME, "td")

                info = extraer_info_asignatura(celdas)

                print(f"\n✓ Seleccionaste: {info['codigo']} - {info['nombre']}")
                print(f"  Docente: {info['docente']}")

                try:
                    enlace = celdas[5].find_element(By.TAG_NAME, "a")
                    enlace.click()
                    time.sleep(2)

                    llenar_formulario_evaluacion(driver, usuario, contrasena)

                    print("\nVolviendo al listado de asignaturas...")
                    driver.execute_script("MenuN(24,'https://intranet.ufro.cl/alumno/ev_doce.php',3,'N',1)")
                    time.sleep(2)

                    print("✓ Listado actualizado\n")

                except Exception as e:
                    print(f"❌ Error al acceder a la evaluación: {str(e)}")
                    continue

            return True
        else:
            print(f"❌ No se pudo acceder a la página de evaluación. URL: {current_url}")
            return False

    except Exception as e:
        print(f"Error: {str(e)}")
        return False

def obtener_comentario(numero, titulo, default):
    print(f"\n{numero}. {titulo}:")
    print(f"   [Por defecto: {default}]")
    comentario_input = input("   Tu respuesta: ").strip()

    if comentario_input == "!":
        return ""
    elif comentario_input:
        return comentario_input
    else:
        return default

def marcar_radio_button(driver, form_id, pregunta_num, valor):
    driver.execute_script(f"""
        var radios = document.getElementsByName('Formulario[d{form_id}_{pregunta_num}]');
        if (radios.length > 0) {{
            radios[{valor} - 1].checked = true;
        }}
    """)

def llenar_formulario_evaluacion(driver, usuario, contrasena):
    print("\n¿Cómo deseas evaluar esta asignatura?")
    print("1. Todo bien (Muy de acuerdo)")
    print("2. Todo mal (Muy en desacuerdo)")
    print("3. Neutro/Regular")

    while True:
        opcion = input("\nSelecciona una opción (1-3): ")
        if opcion in ["1", "2", "3"]:
            break
        print("❌ Opción inválida. Intenta de nuevo.")

    if opcion == "1":
        valor_preguntas_1_23 = "5"
        valor_pregunta_24 = "5"
        valor_pregunta_25 = "5"
        print("\n✓ Evaluando con calificaciones positivas...")
    elif opcion == "2":
        valor_preguntas_1_23 = "1"
        valor_pregunta_24 = "1"
        valor_pregunta_25 = "1"
        print("\n✓ Evaluando con calificaciones negativas...")
    else:  # opcion == "3"
        valor_preguntas_1_23 = "3"
        valor_pregunta_24 = "3"
        valor_pregunta_25 = "3"
        print("\n✓ Evaluando con calificaciones neutras...")

    try:
        time.sleep(1)

        form_id = driver.execute_script("""
            var radios = document.querySelectorAll('input[type="radio"]');
            if (radios.length > 0) {
                var name = radios[0].name;
                // Extraer el ID del formato "Formulario[d469108_01]"
                var match = name.match(/\\[d(\\d+)_/);
                return match ? match[1] : null;
            }
            return null;
        """)

        if not form_id:
            print("❌ No se pudo detectar el ID del formulario")
            return False

        for i in range(1, 24):
            try:
                marcar_radio_button(driver, form_id, f"{i:02d}", valor_preguntas_1_23)
            except Exception as e:
                print(f"  ⚠ Advertencia en pregunta {i}: {str(e)}")

        marcar_radio_button(driver, form_id, "24", valor_pregunta_24)

        marcar_radio_button(driver, form_id, "27", valor_pregunta_25)

        marcar_radio_button(driver, form_id, "25", "4")

        marcar_radio_button(driver, form_id, "26", "4")
        
        imprimir_separador("COMENTARIOS DE LA EVALUACIÓN")

        comentarios_default = {
            "1": {
                "mejorar": "Ninguno en particular.",
                "cambios": "Mantener el nivel actual.",
                "mantener": "Toda la metodología, organización y trato del docente."
            },
            "2": {
                "mejorar": "Se requieren mejoras en la organización, comunicación y metodología de enseñanza.",
                "cambios": "Mejorar la metodología de enseñanza y la comunicación con los estudiantes.",
                "mantener": "Revisar completamente."
            },
            "3": {
                "mejorar": "Algunos aspectos podrían optimizarse.",
                "cambios": "Ajustar la carga de trabajo.",
                "mantener": "La estructura básica del curso."
            }
        }

        comentario_1 = obtener_comentario(
            1,
            "Comenta los aspectos que se deberían mejorar",
            comentarios_default[opcion]["mejorar"]
        )

        comentario_2 = obtener_comentario(
            2,
            "Sugiere los cambios que se podrían implementar",
            comentarios_default[opcion]["cambios"]
        )

        comentario_3 = obtener_comentario(
            3,
            "Comenta los aspectos que se deberían mantener",
            comentarios_default[opcion]["mantener"]
        )

        driver.execute_script(f"""
            document.getElementById('dp_ed05_1').value = `{comentario_1}`;
            document.getElementById('dp_ed05_2').value = `{comentario_2}`;
            document.getElementById('dp_ed05_3').value = `{comentario_3}`;
        """)

        driver.execute_script(f"""
            document.getElementById('USUARIO').value = '{usuario}';
            document.getElementById('CLAVE').value = '{contrasena}';
        """)

        imprimir_separador("REVISIÓN Y ENVÍO")

        confirmar = input("\n¿Deseas enviar la evaluación? (s/n): ").lower()

        if confirmar == 's':
            print("Enviando evaluación...")
            driver.execute_script("Grabar();")
            time.sleep(3)
            print("✓ Evaluación enviada!")
            return True
        else:
            print("Evaluación NO enviada. Puedes editarla manualmente o cancelar.")
            return False

    except Exception as e:
        print(f"❌ Error al llenar el formulario: {str(e)}")
        return False


if __name__ == "__main__":
    token = input("Token: ")
    if validar_licencia(token):
        print("Token válido.")
    else:
        print("Token inválido. Saliendo del programa.")
        exit(1)

    print("Credenciales de intranet")
    usuario = input("Ingresa tu RUT: ")
    contrasena = input("Ingresa tu contraseña: ")
    driver = iniciar_sesion_ufro(usuario, contrasena)
    if driver:
        print("Inicio de sesión exitoso.")
        resultado = evaluar(driver, usuario, contrasena)
        if resultado:
            try:
                print("\nManteniendo el navegador abierto por 10 segundos...")
                time.sleep(10)
            except KeyboardInterrupt:
                print("\nCerrando navegador...")
        else:
            print("Cerrando navegador...")
        driver.quit()
    else:
        print("No se pudo iniciar sesión.")
