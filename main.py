from typing import Optional, Literal
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field


#Iniciar fastApi
app = FastAPI(
    title="API para datos del Titanic",
    description="Servicio web RESTful desarrollado con FastAPI para gestionar los registros de titanic3.csv",
    version="1.0",
)

# Carga inicial del dataset titanic3.csv
df = pd.read_csv("dataset/titanic3.csv")

# Añadimos 1 entrada al principio de id para que no empiezen por 0
df.insert(0, "id", range(1, len(df) + 1))

# Reemplazamos valores NaN por None para serialización JSON limpia
df = df.replace({np.nan: None})

# Creación de diccionario global
passengers_db: list[dict] = df.to_dict(orient="records")


# Validación de entradas
class PassengerCreate(BaseModel):
    pclass: int = Field(..., ge=1, le=3, description="Clase del billete (1, 2 o 3)")
    survived: int = Field(..., ge=0, le=1, description="Supervivencia (0 = No, 1 = Sí)")
    name: str = Field(..., min_length=2, max_length=150, description="Nombre completo del pasajero")
    sex: str = Field(..., pattern="^(male|female)$", description="Sexo ('male' o 'female')")
    age: Optional[float] = Field(None, ge=0, le=120, description="Edad en años")
    fare: Optional[float] = Field(None, ge=0, description="Tarifa pagada")
    cabin: Optional[str] = Field(None, max_length=50, description="Camarote asignado")
    embarked: Optional[Literal["C", "Q", "S"]] = Field(
        None, description="Puerto de embarque (C = Cherbourg, Q = Queenstown, S = Southampton)"
    )
    boat: Optional[str] = Field(None, max_length=20, description="Bote salvavidas")
    body: Optional[float] = Field(None, ge=1, description="Número de identificación del cuerpo")
    

# Marcamos ID como clave primaria
class PassengerOut(PassengerCreate):
    id: int = Field(..., description="Identificador único del registro")


#Endpoint (Información General)
@app.get("/", tags=["General"])
def read_root():
    return {
        "mensaje": "Bienvenido a la API RESTful del dataset Titanic (titanic3.csv)",
        "total_registros": len(passengers_db),
        "documentacionswagger": "/docs",
    }


# Endpoint GET /elements (Lectura con Filtres i Paginació)
@app.get("/elements", tags=["Elementos"])
def get_elements(

    search: Optional[str] = Query(None, description="Búsqueda parcial por nombre o billete"),
    pclass: Optional[int] = Query(None, ge=1, le=3, description="Filtrar por clase (1, 2 o 3)"),
    sex: Optional[Literal["male", "female"]] = Query(None, description="Filtrar por sexo"),
    survived: Optional[int] = Query(None, ge=0, le=1, description="Filtrar por supervivencia (0 o 1)"),
    embarked: Optional[Literal["C", "Q", "S"]] = Query(None, description="Filtrar por puerto de embarque"),
    skip: int = Query(0, ge=0, description="Número de registros a omitir (paginación)"),
    limit: int = Query(50, ge=1, le=500, description="Número máximo de registros a devolver"),
):
    resultados = passengers_db

    # Búsqueda textual
    if search:
        termino = search.lower()
        resultados = [
            p
            for p in resultados
            if (p.get("name") and termino in str(p["name"]).lower())
            or (p.get("ticket") and termino in str(p["ticket"]).lower())
        ]

    # Filtros por atributos
    if pclass is not None:
        resultados = [p for p in resultados if p.get("pclass") == pclass]
    if sex is not None:
        resultados = [p for p in resultados if p.get("sex") == sex]
    if survived is not None:
        resultados = [p for p in resultados if p.get("survived") == survived]
    if embarked is not None:
        resultados = [p for p in resultados if p.get("embarked") == embarked]

    total_filtrados = len(resultados)
    items_paginados = resultados[skip : skip + limit]

    return {
        "total": total_filtrados,
        "skip": skip,
        "limit": limit,
        "items": items_paginados,
    }


# Endpoint GET /elements/{id} (devuelve info por id)
@app.get("/elements/{element_id}", response_model=PassengerOut, tags=["Elementos"])
def get_element_by_id(element_id: int):
    # Busca el passagero por valor ID, si lo encuentra, lo muestra, si no, devuelve error
    for item in passengers_db:
        if item["id"] == element_id:
            return item
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"No se encontró ningún registro con id {element_id}",
    )


# Endpoint POST /elements (Creación)
@app.post(
    "/elements",
    response_model=PassengerOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Elementos"],
)
def create_element(passenger: PassengerCreate):
    nuevo_id = max((item["id"] for item in passengers_db), default=0) + 1
    nuevo_registro = {"id": nuevo_id, **passenger.model_dump()}
    passengers_db.append(nuevo_registro)
    return nuevo_registro


# Endpoint DELETE /elements/{id} (Eliminación)
@app.delete("/elements/{element_id}", status_code=status.HTTP_200_OK, tags=["Elementos"])
def delete_element(element_id: int):
    for index, item in enumerate(passengers_db):
        if item["id"] == element_id:
            eliminado = passengers_db.pop(index)
            return {
                "mensaje": f"Registro con id={element_id} eliminado correctamente",
                "registro_eliminado": eliminado,
            }
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"No se puede eliminar: no existe ningún registro con id={element_id}",
    )

