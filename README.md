# PracticaFastApi

Main.py : Programación para ejecutar y crear un servidor API con varios Endpoints:

- Endpoint (Información General)
- Endpoint GET /elements (Lectura con Filtres i Paginació)
- Endpoint GET /elements/{id} (devuelve info por id)
- Endpoint POST /elements (Creación)
- Endpoint DELETE /elements/{id} (Eliminación)

Cliente.py: Script de python para ejecutarse sobre main.py:

Lee los valores introducidos mediante los endpoints del servidor API y ejecuta las siguientes funciones:

- Introduce una entrada nueva mediante POST
- Verifica que existe mediante GET
- Elimina la entrada introducida mediante DELETE
- Confirma que ya no existe mediante código 404
