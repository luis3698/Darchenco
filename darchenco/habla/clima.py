"""El tiempo que hace, de Open-Meteo (gratis y sin clave). Solo se envía la ciudad."""
import httpx

LUGARES = "https://geocoding-api.open-meteo.com/v1/search"
PRONOSTICO = "https://api.open-meteo.com/v1/forecast"
CIELOS = {0: "despejado", 1: "casi despejado", 2: "parcialmente nublado", 3: "nublado",
          45: "con niebla", 48: "con niebla", 51: "con llovizna", 53: "con llovizna",
          55: "con llovizna", 61: "con lluvia ligera", 63: "con lluvia", 65: "con lluvia fuerte",
          71: "con nieve ligera", 73: "con nieve", 75: "con nieve fuerte",
          80: "con chubascos", 81: "con chubascos", 82: "con chubascos fuertes",
          95: "con tormenta", 96: "con tormenta", 99: "con tormenta"}


def consultar(ciudad: str, manana: bool = False, pedir=httpx.get) -> str:
    """Una o dos frases listas para decir. Los fallos también se cuentan así."""
    try:
        lugares = pedir(LUGARES, params={"name": ciudad, "count": 1, "language": "es"},
                        timeout=8).raise_for_status().json().get("results")
        if not lugares:
            return f"No encuentro ninguna ciudad llamada {ciudad}."
        lugar = lugares[0]
        datos = pedir(PRONOSTICO, params={
            "latitude": lugar["latitude"], "longitude": lugar["longitude"],
            "current": "temperature_2m,apparent_temperature,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,"
                     "precipitation_probability_max,weather_code",
            "forecast_days": 2, "timezone": "auto"}, timeout=8).raise_for_status().json()
        dia = 1 if manana else 0
        diario = datos["daily"]
        maxima, minima, lluvia = (diario[c][dia] for c in (
            "temperature_2m_max", "temperature_2m_min", "precipitation_probability_max"))
        resto = f"máxima de {round(maxima)}, mínima de {round(minima)}"
        if lluvia is not None:
            resto += f" y {lluvia} por ciento de probabilidad de lluvia"
        if manana:
            cielo = CIELOS.get(diario["weather_code"][1], "variable")
            return f"Mañana en {lugar['name']}: {cielo}, {resto}."
        ahora = datos["current"]
        cielo = CIELOS.get(ahora["weather_code"], "variable")
        return (f"En {lugar['name']} hay {round(ahora['temperature_2m'])} grados y está {cielo}. "
                f"Hoy: {resto}.")
    except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError):
        return "No he podido consultar el clima. Revisa la conexión a internet."
