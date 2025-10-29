# build_atm

Con ese script escogen si generar el atm con desde su micro, o con un audio .wav de los que estan en 'tests/samples'

# test_player

Para que prueben el player.

Controles:

- Espacio: Play/Pausa
- 's': Stop
- '1': Zoom temporal (acercar)
- '2': Zoom temporal (alejar)
- '3': Zoom frecuencial (acercar)
- '4': Zoom frecuencial (alejar/reset)

# Módulo atm

Separé la lógica relacionada a empaquetar/desempaquetar los .atm en esa carpeta


# Correr Servidor

NOTA: usar esta version de python por temas de compatibilidad

https://www.python.org/downloads/release/python-3119

py -3.11 -m venv .venv  

.\.venv\Scripts\activate

## instalar requerimientos

pip install -r requirements.txt

## Comando para correr

python -m uvicorn server.main:app --reload    

# Docker

## Construir la imagen
docker build -t autrum-server:1.0 .

## Probar localmente
docker run -p 8000:8000 autrum-server:1.0

## Correr servicios

kubectl apply -f deployment.yaml
kubectl apply -f service.yaml

## Probar API (En el navegador)

http://localhost:31080/docs