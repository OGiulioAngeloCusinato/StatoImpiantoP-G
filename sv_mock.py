"""
sv_mock.py — Simulazione NI Shared Variable (senza hardware, senza DLL)
========================================================================
Sostituisce sv_core.py per i test locali.
Tutte le variabili sono semplici valori in memoria.
"""

MEMORIA = {
    # Ingressi motore 1
    "\\\\localhost\\ADAM5000_DI_S3\\DI_04": False,   # marcia M1
    "\\\\localhost\\ADAM5000_DI_S3\\DI_13": False,   # bypass M1
    "\\\\localhost\\ADAM5000_AI_S1\\AI_02": 0.0,     # carico M1

    # Ingressi motore 2
    "\\\\localhost\\ADAM5000_DI_S3\\DI_07": False,
    "\\\\localhost\\ADAM5000_DI_S3\\DI_14": False,
    "\\\\localhost\\ADAM5000_AI_S1\\AI_03": 0.0,

    # Ingressi motore 3
    "\\\\localhost\\ADAM5000_DI_S3\\DI_10": False,
    "\\\\localhost\\ADAM5000_DI_S3\\DI_15": False,
    "\\\\localhost\\ADAM5000_AI_S1\\AI_04": 0.0,

    # Manutenzione
    "\\\\localhost\\engine\\maintenance": False,

    # Uscite
    "\\\\localhost\\engine\\localState":     34.0,
    "\\\\localhost\\engine\\operatingState": 34.0,
}


class SV:
    def __init__(self, addr, tipo):
        self.addr = addr
        self.tipo = tipo
        if addr not in MEMORIA:
            MEMORIA[addr] = False if tipo == 'bool' else 0.0

    @property
    def v(self):
        return MEMORIA[self.addr]

    @v.setter
    def v(self, valore):
        MEMORIA[self.addr] = valore


SVS = None
