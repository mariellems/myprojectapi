from fastapi import FastAPI, Path
from typing import Optional
from pydantic import BaseModel
import httpx

app = FastAPI()

cities = [
    {"id": 1, "name": "São Paulo",    "latitude": -23.5505, "longitude": -46.6333},
    {"id": 2, "name": "Rio de Janeiro","latitude": -22.9068, "longitude": -43.1729},
    {"id": 3, "name": "Curitiba",     "latitude": -25.4284, "longitude": -49.2733},
    {"id": 4, "name": "Florianópolis","latitude": -27.5954, "longitude": -48.5480},
]


class City(BaseModel):
    name: str
    latitude: float
    longitude: float


class UpdateCity(BaseModel):
    name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


def fetch_weather(latitude: float, longitude: float) -> dict:
    """Consulta a API Open-Meteo e retorna dados do tempo atual."""
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={latitude}&longitude={longitude}"
        "&current_weather=true"
        "&hourly=temperature_2m,relativehumidity_2m,windspeed_10m"
    )
    response = httpx.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()
    current = data.get("current_weather", {})
    return {
        "temperature_c": current.get("temperature"),
        "windspeed_kmh": current.get("windspeed"),
        "weathercode": current.get("weathercode"),
        "is_day": bool(current.get("is_day", 1)),
    }


@app.get("/")
def hello_world_root():
    return {"Hello": "World"}


@app.get("/get-city/{city_id}")
def get_city(
    city_id: int = Path(
        ...,
        description="Consulta latitude/longitude por ID da cidade cadastrada"
    )
):
    search = list(filter(lambda x: x["id"] == city_id, cities))

    if not search:
        return {"Erro": "Cidade não existe"}

    return {"Cidade": search[0]}


@app.get("/get-by-name")
def get_city_by_name(name: Optional[str] = None):
    search = list(filter(lambda x: x["name"].lower() == (name or "").lower(), cities))

    if not search:
        return {"Erro": "Cidade não existe com o nome cadastrado"}

    return {"Cidade": search[0]}


@app.get("/list-cities")
def list_cities():
    return {"Cidades": cities}


@app.get("/weather/{city_id}")
def get_weather(
    city_id: int = Path(
        ...,
        description="Busca a previsão do tempo atual para uma cidade cadastrada por ID"
    )
):
    """Retorna a previsão do tempo atual para uma cidade cadastrada."""
    search = list(filter(lambda x: x["id"] == city_id, cities))

    if not search:
        return {"Erro": "Cidade não existe"}

    city = search[0]
    try:
        weather = fetch_weather(city["latitude"], city["longitude"])
    except Exception as e:
        return {"Erro": f"Falha ao buscar dados do tempo: {str(e)}"}

    return {
        "cidade": city["name"],
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "tempo": weather,
    }


@app.get("/weather-by-coords")
def get_weather_by_coords(latitude: float, longitude: float):
    try:
        weather = fetch_weather(latitude, longitude)
    except Exception as e:
        return {"Erro": f"Falha ao buscar dados do tempo: {str(e)}"}

    return {
        "latitude": latitude,
        "longitude": longitude,
        "tempo": weather,
    }

@app.post("/create-city/{city_id}")
def create_city(city_id: int, city: City):
    search = list(filter(lambda x: x["id"] == city_id, cities))

    if search:
        return {"Erro": "Cidade já existe"}

    new_city = city.dict()
    new_city["id"] = city_id
    cities.append(new_city)
    return new_city


@app.put("/update-city/{city_id}")
def update_city(city_id: int, city: UpdateCity):
    search = list(filter(lambda x: x["id"] == city_id, cities))

    if not search:
        return {"Erro": "Cidade não existe"}

    if city.name is not None:
        search[0]["name"] = city.name
    if city.latitude is not None:
        search[0]["latitude"] = city.latitude
    if city.longitude is not None:
        search[0]["longitude"] = city.longitude

    return search[0]


@app.delete("/delete-city/{city_id}")
def delete_city(city_id: int):
    search = list(filter(lambda x: x["id"] == city_id, cities))

    if not search:
        return {"Erro": "Cidade não existe"}

    for i in range(len(cities)):
        if cities[i]["id"] == city_id:
            del cities[i]
            break

    return {"Mensagem": "Cidade deletada com sucesso"}