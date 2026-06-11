"""
Gestione Stato Impianto - P&G Roma
===================================
Replica fedele della logica in GestioneLogicaStatoSezione.c (Orion S.r.l.)

Ingressi per ogni motore (identici al codice C originale):
    allNdxSpento  → NOT marcia   (digitale: motore spento)
    potNdx        → carico       (analogico: potenza/carico %)
    allNdxBypass  → bypass       (digitale: motore in bypass)

Logica per ogni motore (priorità identica al C):
    1. spento (NOT marcia)  → FERMO        (34)
    2. sotto minimo tecnico → TRANSITORIO  (31)  con ritardo countdown
    3. bypass               → GUASTO       (35)
    4. altrimenti           → NORMALE      (30)

Stato sezione = peggiore dei 3 motori:
    almeno uno GUASTO     → 35
    almeno uno TRANSITORIO → 31
    tutti FERMI           → 34
    altrimenti            → 30
"""

import time
from datetime import datetime
from sv_core import SV


# =============================================================================
#  CONFIGURAZIONE
#  Modifica questi valori per adattare lo script all'impianto.
# =============================================================================

# --- Ingressi MOTORE 1 ---
ADDR_MARCIA_M1  = "\\\\localhost\\ADAM5000_DI_S3\\DI_04"   # True = motore 1 in marcia
ADDR_BYPASS_M1  = "\\\\localhost\\ADAM5000_DI_S3\\DI_13"   # True = motore 1 in bypass
ADDR_CARICO_M1  = "\\\\localhost\\ADAM5000_AI_S1\\AI_02"   # carico motore 1 (%)

# --- Ingressi MOTORE 2 ---
ADDR_MARCIA_M2  = "\\\\localhost\\ADAM5000_DI_S3\\DI_07"
ADDR_BYPASS_M2  = "\\\\localhost\\ADAM5000_DI_S3\\DI_14"
ADDR_CARICO_M2  = "\\\\localhost\\ADAM5000_AI_S1\\AI_03"

# --- Ingressi MOTORE 3 ---
ADDR_MARCIA_M3  = "\\\\localhost\\ADAM5000_DI_S3\\DI_10"
ADDR_BYPASS_M3  = "\\\\localhost\\ADAM5000_DI_S3\\DI_15"
ADDR_CARICO_M3  = "\\\\localhost\\ADAM5000_AI_S1\\AI_04"

# --- Uscita ---
ADDR_STATO_SEZIONE = "\\\\localhost\\SME\\Sezione"            # stato sezione (codice EDA 117)

# --- Soglia minimo tecnico (%) ---
# Sotto questa soglia il motore è considerato in transitorio.
# Da calibrare sul valore reale dei motori dell'impianto.
SOGLIA_CARICO_M1 = 20.0
SOGLIA_CARICO_M2 = 20.0
SOGLIA_CARICO_M3 = 20.0

# --- Ritardo transitorio (secondi) ---
# Il motore deve restare sotto soglia per questo tempo prima che scatti il transitorio.
RITARDO_SECONDI = 30

# --- Intervallo ciclo ---
INTERVALLO_CICLO = 1


# =============================================================================
#  CODICI STATO EDA
# =============================================================================

NORMALE      = 30   # funzionamento regolare sopra minimo tecnico
TRANSITORIO  = 31   # in marcia ma sotto minimo tecnico
FERMO        = 34   # motore spento (marcia assente)
GUASTO       = 35   # bypass attivo


# =============================================================================
#  APERTURA NI SHARED VARIABLE
# =============================================================================

print(f"[{datetime.now():%H:%M:%S}] Apertura Shared Variable NI...")

# Ingressi motore 1
sv_marcia_m1  = SV(ADDR_MARCIA_M1,  'bool')
sv_bypass_m1  = SV(ADDR_BYPASS_M1,  'bool')
sv_carico_m1  = SV(ADDR_CARICO_M1,  'double')

# Ingressi motore 2
sv_marcia_m2  = SV(ADDR_MARCIA_M2,  'bool')
sv_bypass_m2  = SV(ADDR_BYPASS_M2,  'bool')
sv_carico_m2  = SV(ADDR_CARICO_M2,  'double')

# Ingressi motore 3
sv_marcia_m3  = SV(ADDR_MARCIA_M3,  'bool')
sv_bypass_m3  = SV(ADDR_BYPASS_M3,  'bool')
sv_carico_m3  = SV(ADDR_CARICO_M3,  'double')

# Uscita
sv_stato_sezione = SV(ADDR_STATO_SEZIONE, 'double')

print(f"[{datetime.now():%H:%M:%S}] Avvio ciclo...")


# =============================================================================
#  COUNTER RITARDO (uno per motore, persiste tra un ciclo e l'altro)
# =============================================================================

# Parte da 0: se al boot il carico è già sotto soglia → subito TRANSITORIO
# (comportamento identico al calloc() del C originale)
counter_m1 = 0
counter_m2 = 0
counter_m3 = 0


# =============================================================================
#  CICLO PRINCIPALE
# =============================================================================

while True:
    try:

        # ---------------------------------------------------------------------
        # PASSO 1 — Leggi segnali dai moduli ADAM5000 via NI Shared Variable
        # ---------------------------------------------------------------------

        marcia_m1  = bool(sv_marcia_m1.v)
        bypass_m1  = bool(sv_bypass_m1.v)
        carico_m1  = float(sv_carico_m1.v)

        marcia_m2  = bool(sv_marcia_m2.v)
        bypass_m2  = bool(sv_bypass_m2.v)
        carico_m2  = float(sv_carico_m2.v)

        marcia_m3  = bool(sv_marcia_m3.v)
        bypass_m3  = bool(sv_bypass_m3.v)
        carico_m3  = float(sv_carico_m3.v)


        # ---------------------------------------------------------------------
        # PASSO 2 — Stato MOTORE 1
        # Logica identica a LogicaStatoMotore() in GestioneLogicaStatoSezione.c
        # ---------------------------------------------------------------------

        if not marcia_m1:
            # updateMotoreSpento → spento=1 → Stato_34
            stato_m1   = FERMO
            counter_m1 = 0

        else:
            # updateSottoMinTec → aggiorna counter
            if carico_m1 > SOGLIA_CARICO_M1:
                counter_m1 = RITARDO_SECONDI   # sopra soglia: ricarica
            elif counter_m1 > 0:
                counter_m1 -= 1                # sotto soglia: countdown

            sotto_min_tec_m1 = (counter_m1 == 0)

            if sotto_min_tec_m1:
                stato_m1 = TRANSITORIO          # Stato_31
            elif bypass_m1:
                stato_m1 = GUASTO               # Stato_35
            else:
                stato_m1 = NORMALE              # Stato_30


        # ---------------------------------------------------------------------
        # PASSO 3 — Stato MOTORE 2
        # ---------------------------------------------------------------------

        if not marcia_m2:
            stato_m2   = FERMO
            counter_m2 = 0

        else:
            if carico_m2 > SOGLIA_CARICO_M2:
                counter_m2 = RITARDO_SECONDI
            elif counter_m2 > 0:
                counter_m2 -= 1

            sotto_min_tec_m2 = (counter_m2 == 0)

            if sotto_min_tec_m2:
                stato_m2 = TRANSITORIO
            elif bypass_m2:
                stato_m2 = GUASTO
            else:
                stato_m2 = NORMALE


        # ---------------------------------------------------------------------
        # PASSO 4 — Stato MOTORE 3
        # ---------------------------------------------------------------------

        if not marcia_m3:
            stato_m3   = FERMO
            counter_m3 = 0

        else:
            if carico_m3 > SOGLIA_CARICO_M3:
                counter_m3 = RITARDO_SECONDI
            elif counter_m3 > 0:
                counter_m3 -= 1

            sotto_min_tec_m3 = (counter_m3 == 0)

            if sotto_min_tec_m3:
                stato_m3 = TRANSITORIO
            elif bypass_m3:
                stato_m3 = GUASTO
            else:
                stato_m3 = NORMALE


        # ---------------------------------------------------------------------
        # PASSO 5 — Stato SEZIONE (StsSez_LogicaInC dal codice C)
        # ---------------------------------------------------------------------

        if stato_m1 == GUASTO or stato_m2 == GUASTO or stato_m3 == GUASTO:
            stato_sezione = GUASTO

        elif stato_m1 == TRANSITORIO or stato_m2 == TRANSITORIO or stato_m3 == TRANSITORIO:
            stato_sezione = TRANSITORIO

        elif stato_m1 == FERMO and stato_m2 == FERMO and stato_m3 == FERMO:
            stato_sezione = FERMO

        else:
            stato_sezione = NORMALE


        # ---------------------------------------------------------------------
        # PASSO 6 — Scrivi uscita su NI Shared Variable
        # ---------------------------------------------------------------------

        sv_stato_sezione.v = float(stato_sezione)


        # ---------------------------------------------------------------------
        # PASSO 7 — Log
        # ---------------------------------------------------------------------

        ora = datetime.now().strftime('%H:%M:%S')
        print(
            f"[{ora}]  "
            f"M1: marc={marcia_m1} byp={bypass_m1} car={carico_m1:5.1f}% cnt={counter_m1:2d} -> {stato_m1}  "
            f"M2: marc={marcia_m2} byp={bypass_m2} car={carico_m2:5.1f}% cnt={counter_m2:2d} -> {stato_m2}  "
            f"M3: marc={marcia_m3} byp={bypass_m3} car={carico_m3:5.1f}% cnt={counter_m3:2d} -> {stato_m3}  "
            f"|| Sez={stato_sezione}"
        )

        time.sleep(INTERVALLO_CICLO)

    except KeyboardInterrupt:
        print("Stop. Uscita.")
        break

    except Exception as errore:
        print(f"[ERRORE] {errore}")
        time.sleep(5)
