"""
test_locale.py — Engine completo con pannello di controllo (senza hardware)
============================================================================
Usa sv_mock invece di sv_core: niente DLL, niente NI, niente hardware.
Premi INVIO per aprire il pannello e cambiare i valori dei motori.
"""

import time
import threading
from datetime import datetime
from sv_mock import SV, MEMORIA


# =============================================================================
# Indirizzi (identici all'engine principale)
# =============================================================================

ADDR_MARCIA_M1  = "\\\\localhost\\ADAM5000_DI_S3\\DI_04"
ADDR_BYPASS_M1  = "\\\\localhost\\ADAM5000_DI_S3\\DI_13"
ADDR_CARICO_M1  = "\\\\localhost\\ADAM5000_AI_S1\\AI_02"

ADDR_MARCIA_M2  = "\\\\localhost\\ADAM5000_DI_S3\\DI_07"
ADDR_BYPASS_M2  = "\\\\localhost\\ADAM5000_DI_S3\\DI_14"
ADDR_CARICO_M2  = "\\\\localhost\\ADAM5000_AI_S1\\AI_03"

ADDR_MARCIA_M3  = "\\\\localhost\\ADAM5000_DI_S3\\DI_10"
ADDR_BYPASS_M3  = "\\\\localhost\\ADAM5000_DI_S3\\DI_15"
ADDR_CARICO_M3  = "\\\\localhost\\ADAM5000_AI_S1\\AI_04"

ADDR_MANUTENZIONE  = "\\\\localhost\\engine\\maintenance"
ADDR_STATO_SEZIONE = "\\\\localhost\\engine\\localState"
ADDR_STATO_FINALE  = "\\\\localhost\\engine\\operatingState"

SOGLIA_M1 = 20.0
SOGLIA_M2 = 20.0
SOGLIA_M3 = 20.0
RITARDO   = 30

NORMALE = 30; TRANSITORIO = 31; MANUTENZIONE = 33; FERMO = 34; GUASTO = 35
NOMI = {30: "NORMALE", 31: "TRANSIT.", 33: "MANUT.", 34: "FERMO", 35: "GUASTO"}

# Shared Variable simulate
sv_marcia_m1  = SV(ADDR_MARCIA_M1,  'bool')
sv_bypass_m1  = SV(ADDR_BYPASS_M1,  'bool')
sv_carico_m1  = SV(ADDR_CARICO_M1,  'double')

sv_marcia_m2  = SV(ADDR_MARCIA_M2,  'bool')
sv_bypass_m2  = SV(ADDR_BYPASS_M2,  'bool')
sv_carico_m2  = SV(ADDR_CARICO_M2,  'double')

sv_marcia_m3  = SV(ADDR_MARCIA_M3,  'bool')
sv_bypass_m3  = SV(ADDR_BYPASS_M3,  'bool')
sv_carico_m3  = SV(ADDR_CARICO_M3,  'double')

sv_manutenzione  = SV(ADDR_MANUTENZIONE,  'bool')
sv_stato_sezione = SV(ADDR_STATO_SEZIONE, 'double')
sv_stato_finale  = SV(ADDR_STATO_FINALE,  'double')


# =============================================================================
# Pannello di controllo
# =============================================================================

def sn(b): return "SI " if b else "NO "

def chiedi_sn(dom, att):
    r = input(f"    {dom} (ora: {'SI' if att else 'NO'}) [s/n/Invio=lascia]: ").strip().lower()
    if r in ('s','si','sì','y','1'): return True
    if r in ('n','no','0'): return False
    return att

def chiedi_num(dom, att):
    r = input(f"    {dom} (ora: {att}) [numero/Invio=lascia]: ").strip()
    if r == '': return att
    try: return float(r)
    except: return att

def pannello():
    print()
    print("╔══════════════════════════════════════╗")
    print("║      PANNELLO DI CONTROLLO           ║")
    print("║  Invio = lascia il valore attuale    ║")
    print("╚══════════════════════════════════════╝")
    for n, sv_m, sv_b, sv_c in [
        (1, sv_marcia_m1, sv_bypass_m1, sv_carico_m1),
        (2, sv_marcia_m2, sv_bypass_m2, sv_carico_m2),
        (3, sv_marcia_m3, sv_bypass_m3, sv_carico_m3),
    ]:
        print(f"\n  ── Motore {n} ──")
        sv_m.v = chiedi_sn(f"M{n} Marcia",  sv_m.v)
        sv_b.v = chiedi_sn(f"M{n} Bypass",  sv_b.v)
        sv_c.v = chiedi_num(f"M{n} Carico %", sv_c.v)
    print(f"\n  ── Generale ──")
    sv_manutenzione.v = chiedi_sn("Manutenzione", sv_manutenzione.v)
    print("\n  Valori aggiornati. Ciclo ripreso.\n")


# =============================================================================
# Thread ascolto Invio
# =============================================================================

apri = threading.Event()
def ascolta():
    while True:
        input()
        apri.set()
threading.Thread(target=ascolta, daemon=True).start()


# =============================================================================
# Ciclo principale
# =============================================================================

print()
print("╔══════════════════════════════════════════════════╗")
print("║  TEST LOCALE — Engine P&G Roma (simulato)       ║")
print("║  Premi INVIO per aprire il pannello             ║")
print("╚══════════════════════════════════════════════════╝")
print()

counter_m1 = counter_m2 = counter_m3 = 0

while True:
    try:
        if apri.is_set():
            apri.clear()
            pannello()
            counter_m1 = counter_m2 = counter_m3 = 0

        # Leggi
        marcia_m1 = bool(sv_marcia_m1.v);  bypass_m1 = bool(sv_bypass_m1.v);  carico_m1 = float(sv_carico_m1.v)
        marcia_m2 = bool(sv_marcia_m2.v);  bypass_m2 = bool(sv_bypass_m2.v);  carico_m2 = float(sv_carico_m2.v)
        marcia_m3 = bool(sv_marcia_m3.v);  bypass_m3 = bool(sv_bypass_m3.v);  carico_m3 = float(sv_carico_m3.v)
        manutenzione = bool(sv_manutenzione.v)

        # Stato M1
        if not marcia_m1:
            stato_m1 = FERMO; counter_m1 = 0
        else:
            if carico_m1 > SOGLIA_M1: counter_m1 = RITARDO
            elif counter_m1 > 0:      counter_m1 -= 1
            if counter_m1 == 0:       stato_m1 = TRANSITORIO
            elif bypass_m1:           stato_m1 = GUASTO
            else:                     stato_m1 = NORMALE

        # Stato M2
        if not marcia_m2:
            stato_m2 = FERMO; counter_m2 = 0
        else:
            if carico_m2 > SOGLIA_M2: counter_m2 = RITARDO
            elif counter_m2 > 0:      counter_m2 -= 1
            if counter_m2 == 0:       stato_m2 = TRANSITORIO
            elif bypass_m2:           stato_m2 = GUASTO
            else:                     stato_m2 = NORMALE

        # Stato M3
        if not marcia_m3:
            stato_m3 = FERMO; counter_m3 = 0
        else:
            if carico_m3 > SOGLIA_M3: counter_m3 = RITARDO
            elif counter_m3 > 0:      counter_m3 -= 1
            if counter_m3 == 0:       stato_m3 = TRANSITORIO
            elif bypass_m3:           stato_m3 = GUASTO
            else:                     stato_m3 = NORMALE

        # Sezione
        if   stato_m1 == GUASTO or stato_m2 == GUASTO or stato_m3 == GUASTO:
            stato_sezione = GUASTO
        elif stato_m1 == TRANSITORIO or stato_m2 == TRANSITORIO or stato_m3 == TRANSITORIO:
            stato_sezione = TRANSITORIO
        elif stato_m1 == FERMO and stato_m2 == FERMO and stato_m3 == FERMO:
            stato_sezione = FERMO
        else:
            stato_sezione = NORMALE

        stato_finale = MANUTENZIONE if manutenzione else stato_sezione

        sv_stato_sezione.v = float(stato_sezione)
        sv_stato_finale.v  = float(stato_finale)

        ora = datetime.now().strftime('%H:%M:%S')
        print(
            f"[{ora}]  "
            f"M1: marc={sn(marcia_m1)} byp={sn(bypass_m1)} car={carico_m1:5.1f}% cnt={counter_m1:2d} -> {NOMI[stato_m1]:8s}  "
            f"M2: marc={sn(marcia_m2)} byp={sn(bypass_m2)} car={carico_m2:5.1f}% cnt={counter_m2:2d} -> {NOMI[stato_m2]:8s}  "
            f"M3: marc={sn(marcia_m3)} byp={sn(bypass_m3)} car={carico_m3:5.1f}% cnt={counter_m3:2d} -> {NOMI[stato_m3]:8s}  "
            f"|| SEZ={NOMI[stato_sezione]}  FIN={NOMI[stato_finale]}"
        )

        time.sleep(1)

    except KeyboardInterrupt:
        print("\nStop.")
        break
