"""
Agente Conversacional: Python + SWI-Prolog + TTS (StreamElements)
Flujo: usuario da su nombre → agrega hechos (sujeto-verbo-objeto) → hace preguntas
"""

from pyswip import Prolog
import requests
import re
import pygame
from gtts import gTTS
import io

# ─────────────────────────────────────────
# CONFIGURACIÓN TTS (StreamElements)
# ─────────────────────────────────────────
TTS_VOICE = "Brian"  # Voces disponibles en SE: Brian, Amy, Joanna, etc.
TTS_URL = "https://api.streamelements.com/kappa/v2/speech"

def hablar(texto):
    print(f"[AGENTE]: {texto}")
    tts = gTTS(text=texto, lang='es')
    mp3_fp = io.BytesIO()
    tts.write_to_fp(mp3_fp)
    mp3_fp.seek(0)
    
    pygame.mixer.init()
    pygame.mixer.music.load(mp3_fp, 'mp3')
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        pygame.time.Clock().tick(10)

# ─────────────────────────────────────────
# MOTOR PROLOG
# ─────────────────────────────────────────
prolog = Prolog()
prolog.consult("kb.pl")  # Carga la base de conocimiento

def assertar_hecho(predicado: str, sujeto: str, objeto: str):
    """Agrega un hecho dinámico a Prolog."""
    hecho = f"{predicado}({sujeto.lower()}, {objeto.lower()})"
    prolog.assertz(hecho)
    print(f"[KB]: Hecho agregado → {hecho}")

def assertar_nombre(nombre: str):
    """Registra el nombre del usuario en Prolog."""
    # Primero retractar si ya existe uno
    try:
        list(prolog.query("retract(nombre_usuario(_))"))
    except:
        pass
    prolog.assertz(f"nombre_usuario({nombre.lower()})")

def consultar_prolog(query: str) -> list:
    """Ejecuta una query y devuelve resultados."""
    try:
        return list(prolog.query(query))
    except Exception as e:
        print(f"[Prolog Error]: {e}")
        return []

# ─────────────────────────────────────────
# PARSER DE LENGUAJE NATURAL
# ─────────────────────────────────────────
# Patrones simples para parsear frases del usuario
PATRONES_HECHO = [
    # "X es Y" → es(X, Y)
    (r"^(.+?)\s+es\s+(.+)$", "es"),
    # "X le gusta Y" → gusta(X, Y)  
    (r"^a\s+(.+?)\s+le gusta\s+(.+)$", "gusta"),
    # "X conoce a Y" → conoce(X, Y)
    (r"^(.+?)\s+conoce\s+(?:a\s+)?(.+)$", "conoce"),
    # "X hace Y" → hace(X, Y)
    (r"^(.+?)\s+hace\s+(.+)$", "hace"),
    # Genérico: "X verbo Y"
    (r"^(.+?)\s+(\w+)\s+(.+)$", None),  # sujeto verbo objeto
]

PATRONES_PREGUNTA = [
    # "¿qué es X?" → consulta es(X, Qué)
    (r"^(?:qué|que)\s+es\s+(.+)\?*$", lambda m: f"es({m.group(1).lower()}, X)"),
    # "¿a qué le gusta a X?" → gusta(X, Qué)
    (r"^(?:qué|que)\s+le\s+gusta\s+(?:a\s+)?(.+)\?*$", lambda m: f"gusta({m.group(1).lower()}, X)"),
    # "¿X conoce a quién?" → conoce(X, Quién)
    (r"^(?:a\s+)?(?:quién|quien)\s+conoce\s+(.+)\?*$", lambda m: f"conoce({m.group(1).lower()}, X)"),
    # "¿qué hace X?" → hace(X, Qué)
    (r"^(?:qué|que)\s+hace\s+(.+)\?*$", lambda m: f"hace({m.group(1).lower()}, X)"),
]

def parsear_entrada(texto: str):
    """
    Devuelve:
      ("hecho", predicado, sujeto, objeto) si es una afirmación
      ("pregunta", query_prolog) si es una pregunta
      ("nombre", nombre) si el usuario dice su nombre
      ("desconocido", None) si no se reconoce
    """
    texto = texto.strip().rstrip(".").lower()
    
    # ¿Es una introducción de nombre?
    m = re.match(r"(?:me llamo|soy|mi nombre es)\s+(\w+)", texto)
    if m:
        return ("nombre", m.group(1))
    
    # ¿Es una pregunta?
    es_pregunta = texto.startswith("¿") or texto.endswith("?") or \
                  any(texto.startswith(p) for p in ["qué", "que", "quién", "quien", "cuál", "cual"])
    
    if es_pregunta:
        texto_limpio = texto.strip("¿?").strip()
        for patron, construir_query in PATRONES_PREGUNTA:
            m = re.match(patron, texto_limpio)
            if m:
                return ("pregunta", construir_query(m))
        return ("pregunta_libre", texto_limpio)
    
    # ¿Es un hecho?
    for patron, predicado in PATRONES_HECHO:
        m = re.match(patron, texto)
        if m:
            if predicado:  # patrón con predicado fijo
                return ("hecho", predicado, m.group(1), m.group(2))
            else:  # patrón genérico sujeto-verbo-objeto
                sujeto, verbo, objeto = m.group(1), m.group(2), m.group(3)
                return ("hecho", verbo, sujeto, objeto)
    
    return ("desconocido", None)

# ─────────────────────────────────────────
# AGENTE PRINCIPAL
# ─────────────────────────────────────────
def formatear_respuesta(resultados: list, query: str) -> str:
    """Convierte resultados Prolog en texto natural."""
    if not resultados:
        return "No sé eso todavía. ¡Puedes enseñármelo!"
    
    valores = [str(r.get("X", "?")) for r in resultados]
    if len(valores) == 1:
        return f"Sé que es: {valores[0]}"
    else:
        return f"Encontré varias respuestas: {', '.join(valores)}"

def agente():
    print("=" * 50)
    print("  AGENTE PROLOG - Escribe 'salir' para terminar")
    print("=" * 50)
    
    hablar("Hola! Soy tu agente. Dime tu nombre para empezar.")
    nombre_usuario = None
    
    while True:
        entrada = input("\nTú: ").strip()
        if not entrada:
            continue
        if entrada.lower() in ["salir", "exit", "quit"]:
            hablar("¡Hasta luego!")
            break
        
        tipo, *datos = parsear_entrada(entrada)
        
        if tipo == "nombre":
            nombre_usuario = datos[0]
            assertar_nombre(nombre_usuario)
            hablar(f"¡Encantado, {nombre_usuario.capitalize()}! "
                   "Ahora puedes decirme frases como 'Python es un lenguaje' "
                   "o preguntarme '¿qué es Python?'")
        
        elif tipo == "hecho":
            predicado, sujeto, objeto = datos
            assertar_hecho(predicado, sujeto, objeto)
            hablar(f"Entendido. He aprendido que {sujeto} {predicado} {objeto}.")
        
        elif tipo == "pregunta":
            query = datos[0]
            resultados = consultar_prolog(query)
            respuesta = formatear_respuesta(resultados, query)
            hablar(respuesta)
        
        elif tipo == "pregunta_libre":
            hablar("Hmm, no entendí bien la pregunta. Intenta con '¿qué es X?' o '¿qué hace X?'")
        
        else:
            hablar("No entendí eso. Puedes decirme un hecho o hacerme una pregunta.")

# ─────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────
if __name__ == "__main__":
    agente()
