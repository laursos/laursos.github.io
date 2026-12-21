"""Escribe los servicios de la hoja «Web · Servicios (editar aquí)» como HTML normal
dentro de index.html (entre <!--SERVICIOS:INICIO--> y <!--SERVICIOS:FIN-->).

Así Google y los buscadores de IA (que no ejecutan JavaScript) leen todos los
servicios. En el navegador, el JavaScript de la página los vuelve a pintar con
iconos y fondos, con los mismos datos.

Uso:  python scripts/servicios_estaticos.py            (lee la hoja publicada)
      python scripts/servicios_estaticos.py --csv f.csv (lee un CSV local)
"""
import csv
import html
import io
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

HOJA = "1gUFJW0YgrTfwFFGpaT-C9bd9axpXOaojFFugbkzPaQU"
URL = f"https://docs.google.com/spreadsheets/d/{HOJA}/gviz/tq?tqx=out:csv&headers=1"
INDEX = Path(__file__).resolve().parent.parent / "index.html"
INI, FIN = "<!--SERVICIOS:INICIO-->", "<!--SERVICIOS:FIN-->"

# Mismo orden, títulos y textos que el objeto AREAS de index.html
AREAS = [
    ("asesoramiento", "Asesoramiento técnico agrícola",
     "Seguimiento técnico de tus cultivos para producir más y mejor, cumpliendo la normativa y lo que exige el mercado."),
    ("normativa", "Normativa y ayudas",
     "Tramitación de la PAC, registros, controles y subvenciones de tu explotación, en plazo y sin errores."),
    ("catastro", "Mediciones, catastro y segregaciones",
     "Superficies reales, Catastro al día y fincas divididas o agrupadas con respaldo técnico."),
    ("maquinaria", "Maquinaria agrícola",
     "Registro, inspección y documentación de tu maquinaria al día."),
    ("cinegetica", "Servicios cinegéticos",
     "Gestión técnica y documental de cotos y terrenos cinegéticos."),
    ("medioambiente", "Medio ambiente y sostenibilidad",
     "Estudios y documentación ambiental para que tu proyecto o explotación cumpla la normativa y gane en eficiencia."),
]


def clave(area: str) -> str | None:
    """Igual que claveArea() del JavaScript."""
    a = unicodedata.normalize("NFD", area.lower())
    a = "".join(c for c in a if unicodedata.category(c) != "Mn")
    if a.startswith("asesor"):
        return "asesoramiento"
    if a.startswith("normat") or "ayuda" in a:
        return "normativa"
    if a.startswith("maquin"):
        return "maquinaria"
    if a.startswith("cineg") or a.startswith("caza"):
        return "cinegetica"
    if a.startswith("medic") or "catastro" in a or "segreg" in a:
        return "catastro"
    if a.startswith("medio") or "ambient" in a:
        return "medioambiente"
    return None


def leer_filas(texto: str):
    filas = list(csv.reader(io.StringIO(texto)))[1:]
    servicios = {k: [] for k, _, _ in AREAS}
    for f in filas:
        if len(f) < 3 or not f[1].strip():
            continue
        if len(f) > 4 and f[4].strip().upper().startswith("N"):
            continue
        k = clave(f[0] or "")
        if k:
            servicios[k].append((f[1].strip(), f[2].strip()))
    return servicios


def generar(servicios) -> str:
    e = lambda x: html.escape(x, quote=False)
    bloques = []
    for k, titulo, desc in AREAS:
        items = "".join(
            f'<div class="sv-i"><div><h4>{e(t)}</h4><p>{e(d)}</p></div></div>'
            for t, d in servicios[k]
        )
        bloques.append(
            f'<div id="bloque-{k}" class="blk on" data-sub="{k}"><div class="panel t-{k}"><div class="pin">'
            f'<h3 class="ph-t">{e(titulo)}</h3><p class="ph-d">{e(desc)}</p>'
            f'<div class="sv">{items}</div>'
            f'<div class="pcta"><a href="#contacto">Solicitar presupuesto</a></div></div></div></div>'
        )
    return INI + "\n" + "\n".join(bloques) + "\n" + FIN


def main():
    if "--csv" in sys.argv:
        texto = Path(sys.argv[sys.argv.index("--csv") + 1]).read_text(encoding="utf-8")
    else:
        with urllib.request.urlopen(URL, timeout=30) as r:
            texto = r.read().decode("utf-8")
    servicios = leer_filas(texto)
    total = sum(len(v) for v in servicios.values())
    if total == 0:
        print("La hoja no devuelve servicios: no se toca index.html")
        return
    pagina = INDEX.read_text(encoding="utf-8")
    patron = re.compile(re.escape(INI) + ".*?" + re.escape(FIN), re.S)
    if not patron.search(pagina):
        sys.exit("No encuentro las marcas SERVICIOS en index.html")
    nueva = patron.sub(lambda _: generar(servicios), pagina)
    if nueva != pagina:
        INDEX.write_text(nueva, encoding="utf-8")
        print(f"Servicios actualizados en index.html ({total})")
    else:
        print("Servicios sin cambios")


if __name__ == "__main__":
    main()
