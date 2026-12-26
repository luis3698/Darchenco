"""Descarga los modelos del oído y de la voz (unos 750 MB) donde Darchenco los busca.

    uv run python descargar_modelos.py

Lo que ya esté descargado no se vuelve a bajar.
"""
import sys
from pathlib import Path

import httpx

DESTINO = Path(__file__).resolve().parent / "prueba-voz" / "modelos"
HF = "https://huggingface.co"
WHISPER = ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")
VOZ = "es_AR-daniela-high.onnx"

ARCHIVOS = {f"whisper-{m}/{a}": f"{HF}/Systran/faster-whisper-{m}/resolve/main/{a}"
            for m in ("base", "small") for a in WHISPER}
ARCHIVOS |= {f"voces/{a}": f"{HF}/rhasspy/piper-voices/resolve/main/es/es_AR/daniela/high/{a}"
             for a in (VOZ, f"{VOZ}.json")}


def descargar(url: str, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    # Con otro nombre hasta que acabe, para no dar por bueno un archivo a medias.
    parcial = ruta.with_name(ruta.name + ".parcial")
    with httpx.stream("GET", url, follow_redirects=True, timeout=60) as respuesta:
        respuesta.raise_for_status()
        total, bajado = int(respuesta.headers.get("content-length", 0)), 0
        with parcial.open("wb") as archivo:
            for trozo in respuesta.iter_bytes(1 << 20):
                archivo.write(trozo)
                bajado += len(trozo)
                if total:
                    print(f"\r  {ruta.name}: {min(100, bajado * 100 // total)} %", end="")
    parcial.replace(ruta)
    print(f"\r  {ruta.name}: listo ")


def main(archivos=ARCHIVOS, destino: Path = DESTINO) -> int:
    for nombre, url in archivos.items():
        ruta = destino / nombre
        if ruta.exists():
            print(f"  {nombre}: ya estaba")
            continue
        try:
            descargar(url, ruta)
        except httpx.HTTPError as error:
            print(f"\nNo se ha podido descargar {nombre}: {error}")
            return 1
    print(f"Modelos listos en {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
