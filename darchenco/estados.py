"""Estados del perrito. El valor es también el nombre de su archivo de dibujos."""

from enum import StrEnum


class Estado(StrEnum):
    QUIETO = "quieto"
    PARPADEO = "parpadeo"
    MIRAR = "mirar"
    CAMINAR = "caminar"
    SALTAR = "saltar"
    CAER = "caer"
    ESCUCHAR = "escuchar"
    PENSAR = "pensar"
    HABLAR = "hablar"
    FELIZ = "feliz"
    CONFUNDIDO = "confundido"
    DORMIR = "dormir"
    GAFITAS = "gafitas"
    COLGADO = "colgado"
    SENTADO = "sentado"
