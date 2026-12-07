import sys
import requests
import pandas as pd
import matplotlib.pyplot as plt

BASE_URL = "http://127.0.0.1:8000"

# Creamos las funciones para cada consulta

#Descargar dataset con paginación automática
def descargar_todos_los_registros(limit: int = 200) -> list[dict]:
    """Descarga la totalidad del dataset mediante peticiones paginadas sucesivas."""
    todos_los_items = []
    skip = 0

    #Conecta con en endpoint get_elements y se descarga toda la info, cuando no hay más por descargar, cierra la conexión y muestra el resultado
    while True:
        params = {"skip": skip, "limit": limit}
        response = requests.get(f"{BASE_URL}/elements", params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        items = data.get("items", [])
        total = data.get("total", 0)

        # Aqui comprueba si hay mas items
        if not items:
            break

        todos_los_items.extend(items)
        skip += len(items)
        print(f"Descargados {len(todos_los_items)} / {total} registros...")

        if len(todos_los_items) >= total:
            break

    return todos_los_items


# Función para analizar los datos y convertirlos en datos relevantes
def analizar_datos(registros: list[dict]) -> pd.DataFrame:
    """Convierte los datos JSON en DataFrame, limpia valores nuls y realiza agregaciones."""
    df = pd.DataFrame(registros)

    print("\n--- INFORMACIÓN INICIAL DEL DATAFRAME ---")
    print(f"Dimensiones: {df.shape[0]} filas x {df.shape[1]} columnas")
    print("Valores nulos antes de limpiar:")
    print(df[["age", "fare", "embarked", "cabin"]].isna().sum())

    # Limpieza de valores nulos, llena los valores nulos con una media del resto de valores o con valores de "sin asignar" o "desconocido"
    df["age"] = df["age"].fillna(df["age"].median())
    df["fare"] = df["fare"].fillna(df["fare"].median())
    df["embarked"] = df["embarked"].fillna(df["embarked"].mode()[0])
    df["cabin"] = df["cabin"].fillna("Sin asignar")
    

    # Etiquetas descriptivas para análisis y gráficos
    df["clase_label"] = df["pclass"].map({1: "1ª Clase", 2: "2ª Clase", 3: "3ª Clase"})
    df["supervivencia_label"] = df["survived"].map({0: "No sobrevivió", 1: "Sobrevivió"})

    # Agrupación y agregación estadística relevante
    resumen_clase_sexo = (
        df.groupby(["clase_label", "sex"], as_index=False)
        .agg(
            total_pasajeros=("id", "count"),
            tasa_supervivencia=("survived", "mean"),
            edad_media=("age", "mean"),
            tarifa_media=("fare", "mean"),
        )
    )

    # Formateo de los datos para que sean legibles por la consola
    resumen_clase_sexo["tasa_supervivencia_pct"] = (resumen_clase_sexo["tasa_supervivencia"] * 100).round(2)
    resumen_clase_sexo["edad_media"] = resumen_clase_sexo["edad_media"].round(1)
    resumen_clase_sexo["tarifa_media"] = resumen_clase_sexo["tarifa_media"].round(2)

    # Convierte el valor formateado en String
    print("\n--- AGREGACIÓN ESTADÍSTICA POR CLASE Y SEXO ---")
    print(resumen_clase_sexo.to_string(index=False))

    return df


# Funcion para convertir los datos en un grafico visual
def generar_panel_visual(df: pd.DataFrame, archivo_salida: str = "analisis_titanic.png") -> None:
    """Genera un panel visual con 2 gráficos bien etiquetados y lo guarda como PNG."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle("Análisis del Dataset Titanic (Consumido vía API FastAPI)", fontsize=15, fontweight="bold")

    # Gráfico 1: Barras agrupadas de supervivencia por clase y sexo
    tasa_sup = (
        df.groupby(["clase_label", "sex"])["survived"]
        .mean()
        .unstack()
        * 100
    )
    tasa_sup.columns = ["Mujeres (female)", "Hombres (male)"]
    tasa_sup.plot(kind="bar", ax=axes[0], color=["#2a9d8f", "#264653"], edgecolor="black", width=0.7)
    axes[0].set_title("Tasa de Supervivencia por Clase y Sexo (%)", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Clase del Billete", fontsize=10)
    axes[0].set_ylabel("Supervivencia (%)", fontsize=10)
    axes[0].set_ylim(0, 105)
    axes[0].tick_params(axis="x", rotation=0)
    axes[0].grid(axis="y", linestyle="--", alpha=0.5)
    axes[0].legend(title="Sexo")

    for container in axes[0].containers:
        axes[0].bar_label(container, fmt="%.1f%%", padding=3, fontsize=8)

    # Gráfico 2: Histograma de distribución de edades según supervivencia
    edades_no = df[df["survived"] == 0]["age"]
    edades_si = df[df["survived"] == 1]["age"]

    axes[1].hist(
        [edades_no, edades_si],
        bins=20,
        label=["No sobrevivió (0)", "Sobrevivió (1)"],
        color=["#e76f51", "#2a9d8f"],
        edgecolor="black",
        alpha=0.8,
    )
    axes[1].set_title("Distribución de Edad por Supervivencia", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Edad (años)", fontsize=10)
    axes[1].set_ylabel("Frecuencia (Nº Pasajeros)", fontsize=10)
    axes[1].grid(axis="y", linestyle="--", alpha=0.5)
    axes[1].legend(title="Estado")

    plt.tight_layout(rect=[0, 0.03, 1, 0.94])
    plt.savefig(archivo_salida, dpi=300)
    plt.close(fig)
    print(f"\nPanel visual guardado correctamente en: {archivo_salida}")

# Función para ejecutar post y delete para comprobar el funcionamiento de CRUD
def probar_crud_post_y_delete() -> None:
    print("\n--- PRUEBAS DE CREACIÓN (POST) Y ELIMINACIÓN (DELETE) ---")

    # Datos a introducir
    nuevo_pasajero = {
        "pclass": 1,
        "survived": 1,
        "name": "Prueba, Sr. Pasajero Test",
        "sex": "male",
        "age": 32.5,
        "sibsp": 0,
        "parch": 0,
        "ticket": "TEST-9999",
        "fare": 75.50,
        "cabin": "A10",
        "embarked": "S",
        
    }

    # Crear mediante POST
    resp_post = requests.post(f"{BASE_URL}/elements", json=nuevo_pasajero, timeout=10)
    assert resp_post.status_code == 201, f"Error inesperado en POST: {resp_post.status_code}"
    creado = resp_post.json()
    nuevo_id = creado["id"]
    print(f"[POST 201 Created] Registro creado con id={nuevo_id}: {creado['name']}")

    # Verificar que existe mediante GET /{id}
    resp_get = requests.get(f"{BASE_URL}/elements/{nuevo_id}", timeout=10)
    assert resp_get.status_code == 200, f"Error verificando registro creado: {resp_get.status_code}"
    print(f"[GET 200 OK] Registro verificado correctamente en /elements/{nuevo_id}")

    # Eliminar el registro de prueba mediante DELETE
    resp_del = requests.delete(f"{BASE_URL}/elements/{nuevo_id}", timeout=10)
    assert resp_del.status_code == 200, f"Error inesperado en DELETE: {resp_del.status_code}"
    print(f"[DELETE 200 OK] {resp_del.json()['mensaje']}")

    # Confirmar que ya no existe (debe devolver 404)
    resp_check = requests.get(f"{BASE_URL}/elements/{nuevo_id}", timeout=10)
    assert resp_check.status_code == 404, "El registro eliminado aún sigue accesible"
    print(f"[GET 404 Not Found] Confirmado que el registro id={nuevo_id} fue eliminado.")

# Main, donde se ejecutan todas las funciones creadas
def main():
    try:
        # Verificar conexión inicial con GET /
        resp_info = requests.get(f"{BASE_URL}/", timeout=10)
        resp_info.raise_for_status()
        print("Conexión establecida con el servidor FastAPI:", resp_info.json())

        # Paginación automática
        registros = descargar_todos_los_registros(limit=250)

        # Estructuración y limpieza con Pandas
        df_limpio = analizar_datos(registros)

        # Visualización con Matplotlib y exportación a PNG
        generar_panel_visual(df_limpio, "analisis_titanic.png")

        # Pruebas de creación (POST) y eliminación (DELETE)
        probar_crud_post_y_delete()

    # Si no puede ejecutar las comandas devuelve error
    except requests.exceptions.ConnectionError:
        print(
            f"Error: No se pudo conectar con {BASE_URL}. "
            "Asegúrate de haber iniciado primero el servidor con: uvicorn main:app --reload",
            file=sys.stderr,
        )
        sys.exit(1)
    except requests.exceptions.HTTPError as err:
        print(f"Error HTTP durante la ejecución: {err}", file=sys.stderr)
        sys.exit(1)

# Para ejecutar el script, cuando llamas al archivo con la comanda python, es decir, python3 cliente.py
if __name__ == "__main__":
    main()
