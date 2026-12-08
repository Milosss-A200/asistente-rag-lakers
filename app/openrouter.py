"""Solicitudes a OpenRouter desde el backend."""

import httpx

from . import config


class OpenRouterError(RuntimeError):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def request(endpoint: str, payload: dict) -> dict:
    key = config.openrouter_api_key()
    if not key:
        raise OpenRouterError("Falta OPENROUTER_API_KEY en el archivo .env.", 503)

    try:
        response = httpx.post(
            f"https://openrouter.ai/api/v1/{endpoint}",
            headers={"Authorization": f"Bearer {key}"},
            json=payload,
            timeout=45,
        )
    except httpx.RequestError as exc:
        raise OpenRouterError("No se pudo completar la conexión con OpenRouter.", 503) from exc

    if response.status_code == 401:
        raise OpenRouterError("OpenRouter rechazó la clave de API.", 503)
    if response.status_code == 429:
        raise OpenRouterError("OpenRouter alcanzó un límite de uso. Vuelve a intentar más tarde.", 503)
    if response.is_error:
        raise OpenRouterError(f"OpenRouter respondió con HTTP {response.status_code}.")

    try:
        data = response.json()
    except ValueError as exc:
        raise OpenRouterError("OpenRouter devolvió una respuesta que no se pudo leer.") from exc
    if not isinstance(data, dict) or data.get("error"):
        raise OpenRouterError("OpenRouter no pudo completar la solicitud.")
    return data
