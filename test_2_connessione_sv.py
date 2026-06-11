"""
TEST 2 — Connessione NI Shared Variable (richiede la macchina fisica)
======================================================================
Verifica che la dsr.dll carichi e che tutte le variabili NI rispondano.

Esegui con:  python test_2_connessione_sv.py
"""

import sys
from sv_core import SV


# =============================================================================
# Variabili da testare
# =============================================================================

INGRESSI = [
    # Motore 1
    ("Marcia  M1",  "\\\\localhost\\ADAM5000_DI_S3\\DI_04", 'bool'),
    ("Bypass  M1",  "\\\\localhost\\ADAM5000_DI_S3\\DI_13", 'bool'),
    ("Carico  M1",  "\\\\localhost\\ADAM5000_AI_S1\\AI_02", 'double'),
    # Motore 2
    ("Marcia  M2",  "\\\\localhost\\ADAM5000_DI_S3\\DI_07", 'bool'),
    ("Bypass  M2",  "\\\\localhost\\ADAM5000_DI_S3\\DI_14", 'bool'),
    ("Carico  M2",  "\\\\localhost\\ADAM5000_AI_S1\\AI_03", 'double'),
    # Motore 3
    ("Marcia  M3",  "\\\\localhost\\ADAM5000_DI_S3\\DI_10", 'bool'),
    ("Bypass  M3",  "\\\\localhost\\ADAM5000_DI_S3\\DI_15", 'bool'),
    ("Carico  M3",  "\\\\localhost\\ADAM5000_AI_S1\\AI_04", 'double'),
    # Manutenzione
    ("Manutenzione","\\\\localhost\\engine\\maintenance",    'bool'),
]

USCITE = [
    ("Stato Sezione", "\\\\localhost\\engine\\localState",     'double'),
    ("Stato Finale",  "\\\\localhost\\engine\\operatingState", 'double'),
]


# =============================================================================
# Funzioni
# =============================================================================

def testa_lettura(nome, addr, tipo):
    try:
        sv = SV(addr, tipo)
        valore = sv.v
        print(f"  [OK]     {nome:<20} = {valore}   ({addr})")
        return True
    except Exception as e:
        print(f"  [ERRORE] {nome:<20} -> {e}")
        return False


def testa_scrittura(nome, addr, tipo, valore_test):
    try:
        sv = SV(addr, tipo)
        sv.v = valore_test
        riletto = sv.v
        if abs(float(riletto) - float(valore_test)) < 0.01:
            print(f"  [OK]     {nome:<20} scritto={valore_test}  riletto={riletto}")
            return True
        else:
            print(f"  [WARN]   {nome:<20} scritto={valore_test}  riletto={riletto}  (valore diverso!)")
            return False
    except Exception as e:
        print(f"  [ERRORE] {nome:<20} -> {e}")
        return False


# =============================================================================
# Esecuzione
# =============================================================================

print("=" * 65)
print("TEST 2 — Connessione NI Shared Variable")
print("=" * 65)

print()
print("Step 1: Caricamento dsr.dll...")
try:
    from sv_core import SVS
    print("  [OK]  dsr.dll caricata.")
except Exception as e:
    print(f"  [ERRORE FATALE] {e}")
    sys.exit(1)

print()
print("Step 2: Lettura variabili INGRESSO...")
err_let = sum(0 if testa_lettura(*v) else 1 for v in INGRESSI)

print()
print("Step 3: Scrittura variabili USCITA (valore test = 34)...")
err_scr = sum(0 if testa_scrittura(*v, 34.0) else 1 for v in USCITE)

print()
print("=" * 65)
if err_let == 0 and err_scr == 0:
    print("RISULTATO: Tutto OK. Puoi avviare engine_pg_roma.py.")
else:
    print(f"RISULTATO: {err_let} errori lettura, {err_scr} errori scrittura.")
    print()
    print("Se ci sono errori sugli ingressi:")
    print("  - Verificare che i moduli ADAM5000 siano accesi e in rete")
    print()
    print("Se ci sono WARN sulle uscite:")
    print("  - Aprire NI MAX -> My System -> Data Neighborhood")
    print("  - Creare libreria 'engine' con variabili:")
    print("    localState     tipo Double")
    print("    operatingState tipo Double")
    print("    maintenance    tipo Boolean")
print("=" * 65)
