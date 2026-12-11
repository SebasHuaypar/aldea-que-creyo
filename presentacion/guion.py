# El guion de la exposición: una sola fuente para las notas de la PPT y el PDF del guion.
GUION = [
 ("Sebastián", "Portada", "0:00 – 0:20",
  "Buenas tardes. Somos Sebastián Huaypar y Darcy Ortega, y les presentamos La Aldea Que Creyó: un videojuego en 3D hecho desde cero con PyGame y PyOpenGL. Escaneen el QR: ahí está el tráiler y pueden descargarlo para Windows o Mac mientras presentamos."),
 ("Sebastián", "Tres personas hacen un tigre", "0:20 – 1:00",
  "Nuestra frase es «Tres personas hacen un tigre», y es la regla central del juego. Un comerciante endeudado inventa una criatura que no existe: la Bestia. Si tres aldeanos creen en ella, o se ven tres tipos de pista distintos, toda la aldea cree. Es un juego sobre cómo se propaga una mentira, y lo sentimos muy actual."),
 ("Sebastián", "Dos roles, una misma mentira", "1:00 – 1:40",
  "Se juega con dos roles. El comerciante crea la mentira: de noche deja pistas falsas, y de día cuenta el chisme y vende amuletos para pagar su deuda. El detective la destapa: encuentra las pistas, interroga a los aldeanos y desmiente las falsas respondiendo un análisis. El otro rol lo juega la computadora, y la aldea está viva: diez aldeanos con su rutina y su personalidad, que se cuentan el rumor entre ellos."),
 ("Darcy", "Una ronda: noche, mañana y tarde", "1:40 – 2:20",
  "Cada ronda tiene tres momentos, con un ciclo de día y noche real: la luz del sol y de la luna cambia, y las antorchas iluminan la noche. De noche, el comerciante junta materiales y pone trampas; si un chismoso lo ve, se pone la máscara. En la mañana, los aldeanos encuentran las pistas y el chisme corre. En la tarde, quien cree compra un amuleto, y el detective analiza las pistas. Una partida completa dura unos cinco minutos."),
 ("Darcy", "Victoria y derrota", "2:20 – 3:00",
  "El comerciante gana si paga su deuda de 280 dólares antes de la noche final, y pierde si se acaba el tiempo o se queda sin credibilidad. El detective gana si desmiente tres pistas falsas, y pierde si se acaba el tiempo o falla tres análisis. Cada resultado tiene su propio final cinemático y narrado: son cuatro finales distintos. Para equilibrar el juego, hicimos bots que juegan partidas completas solos, y con decenas de partidas simuladas ajustamos precios y tiempos."),
 ("Darcy", "Pensado para que cualquiera lo entienda", "3:00 – 3:45",
  "Lo pensamos para que cualquiera lo entienda: al empezar, una tarjeta explica el rol en tres pasos, siempre hay un objetivo con flecha y distancia, y los momentos clave se notan: ¡CREE!, ¡FALSA!, ¡VENDIDO! Detrás hay mucho trabajo: setenta y cuatro commits, casi nueve mil líneas de Python, setenta y un modelos 3D generados con scripts de Blender, más de veinticuatro mil caras, ciento veintidós audios con ochenta y cinco voces narradas, y todo corre a más de trescientos cuadros por segundo. Lo pueden jugar ahora mismo desde el QR. Gracias."),
]
if __name__ == "__main__":
    import json, html, os
    aqui = os.path.dirname(os.path.abspath(__file__))
    json.dump([g[3] for g in GUION], open(os.path.join(aqui, "notas.json"), "w", encoding="utf8"), ensure_ascii=False)
    col = {"Sebastián": "#c98d1c", "Darcy": "#1f8fb8"}
    filas = []
    actual = None
    for i, (quien, titulo, t, texto) in enumerate(GUION, 1):
        if quien != actual:
            actual = quien
            filas.append(f'<h2 class="{"salto" if filas else ""}" style="color:{col[quien]}">Parte de {quien}</h2>')
        filas.append(f'<div class="d"><div class="cab"><span class="n" style="background:{col[quien]}">{i}</span>'
                     f'<b>{html.escape(titulo)}</b><span class="t">{t}</span></div><p>{html.escape(texto)}</p></div>')
    doc = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>
@page {{ size:A4; margin:18mm 18mm 16mm; }}
body {{ font-family:"Segoe UI", Calibri, sans-serif; color:#1a1d24; font-size:12.5pt; line-height:1.55; }}
.portada {{ background:#0e1016; color:#fff; border-radius:14px; padding:26px 30px; margin-bottom:18px; }}
.portada small {{ color:#f2c14e; font-weight:700; letter-spacing:.14em; font-size:9pt; }}
.portada h1 {{ margin:6px 0 2px; color:#f2c14e; font-size:26pt; }}
.portada div {{ color:#c9ccd6; font-size:11pt; }}
h2 {{ font-size:15pt; margin:22px 0 10px; break-after:avoid; }}
.salto {{ break-before:page; }}
.d {{ border:1px solid #e3e5ea; border-radius:12px; padding:14px 18px; margin-bottom:12px; page-break-inside:avoid; }}
.cab {{ display:flex; align-items:center; gap:10px; margin-bottom:6px; }}
.n {{ color:#fff; width:24px; height:24px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center; font-weight:800; font-size:10pt; }}
.t {{ margin-left:auto; color:#7a7f8c; font-size:10pt; }}
p {{ margin:0; }}
.pie {{ margin-top:18px; color:#7a7f8c; font-size:9.5pt; }}
</style></head><body>
<div class="portada"><small>GUION DE LA EXPOSICIÓN · COMPUTACIÓN GRÁFICA · PC5</small><h1>La Aldea Que Creyó</h1>
<div>Sebastián: diapositivas 1 a 3 · Darcy: diapositivas 4 a 6 · Después, la demo en vivo</div></div>
{''.join(filas)}
<div class="pie">Web y descargas: sebashuaypar.github.io/aldea-que-creyo · Código: github.com/SebasHuaypar/aldea-que-creyo</div>
</body></html>"""
    open(os.path.join(aqui, "guion.html"), "w", encoding="utf8").write(doc)
