import random
import math


def generar_llegada_exponencial(media):
    rnd = math.trunc(random.random() * 100) / 100.0
    return rnd, math.trunc((-media * math.log(1 - rnd)) * 100) / 100.0


def generar_atencion_uniforme(a, b):
    rnd = math.trunc(random.random() * 100) / 100.0
    # Fórmula: a + RND * (b - a)
    return rnd, math.trunc((a + rnd * (b - a)) * 100) / 100.0


def generar_reparacion_exponencial(media):
    rnd = math.trunc(random.random() * 100) / 100.0
    return rnd, math.trunc((-media * math.log(1 - rnd)) * 100) / 100.0
