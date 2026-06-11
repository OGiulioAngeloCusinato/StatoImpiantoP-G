"""
Gestione Supero Medie Misure - P&G Roma
========================================
Legge le variabili NI di allarme limite emissivo (medie orarie)
pubblicate dal nuovo EDA. Se almeno una e' attiva, attiva l'uscita
digitale fisica verso l'impianto del cliente.

Uscita:
    \\localhost\ADAM5000_DO_S5\DO_01  = Superi_Medie_Misure

Logica (identica a Superi.c originale):
    Superi_Medie_Misure = allarme_CO  OR
                          allarme_NOx OR
                          allarme_SO2 OR
                          allarme_Polveri OR
                          ... (aggiungere altri se necessario)

Per aggiungere o togliere una misura: modifica solo la sezione
INDIRIZZI ALLARMI MEDIE qui sotto.
"""

import time
from datetime import datetime
from sv_core import SV


# =============================================================================
#  USCITA DIGITALE VERSO L'IMPIANTO
# =============================================================================

ADDR_SUPERO_MEDIE = "\\\\localhost\\ADAM5000_DO_S5\\DO_01"


# =============================================================================
#  INDIRIZZI ALLARMI MEDIE (da configurare quando l'EDA li espone)
#
#  Ogni voce e':
#      ("Nome misura",  "\\\\localhost\\<libreria EDA>\\<variabile>",  tipo)
#
#  tipo = 'bool'   se l'EDA pubblica True/False quando la media supera il limite
#         'double' se l'EDA pubblica un numero > 0 quando supera il limite
#
#  ISTRUZIONE: sostituire i placeholder "DA_CONFIGURARE" con gli indirizzi
#  reali delle variabili allarme del nuovo EDA.
# =============================================================================

ALLARMI_MEDIE = [
    # Nome          Indirizzo NI Shared Variable                         Tipo
    ("CO",          "\\\\localhost\\DA_CONFIGURARE\\allarme_CO",         'bool'),
    ("NOx",         "\\\\localhost\\DA_CONFIGURARE\\allarme_NOx",        'bool'),
    ("SO2",         "\\\\localhost\\DA_CONFIGURARE\\allarme_SO2",        'bool'),
    ("Polveri",     "\\\\localhost\\DA_CONFIGURARE\\allarme_Polveri",    'bool'),
    ("NO2",         "\\\\localhost\\DA_CONFIGURARE\\allarme_NO2",        'bool'),
    ("O2",          "\\\\localhost\\DA_CONFIGURARE\\allarme_O2",         'bool'),
]

# =============================================================================
#  INTERVALLO CICLO (secondi)
# =============================================================================

INTERVALLO_CICLO = 10   # le medie orarie cambiano lentamente, 10s e' sufficiente


# =============================================================================
#  APERTURA SHARED VARIABLE
# =============================================================================

print(f"[{datetime.now():%H:%M:%S}] Apertura Shared Variable NI...")

sv_uscita = SV(ADDR_SUPERO_MEDIE, 'bool')

sv_allarmi = []
for nome, addr, tipo in ALLARMI_MEDIE:
    sv_allarmi.append((nome, SV(addr, tipo)))

print(f"[{datetime.now():%H:%M:%S}] {len(sv_allarmi)} misure configurate. Avvio ciclo...")


# =============================================================================
#  CICLO PRINCIPALE
# =============================================================================

while True:
    try:

        # ---------------------------------------------------------------------
        # PASSO 1 — Leggi tutti gli allarmi medie dall'EDA
        # ---------------------------------------------------------------------

        attivi = []
        for nome, sv in sv_allarmi:
            valore = sv.v
            # Funziona sia con bool (True/False) che con double (>0 = attivo)
            if valore:
                attivi.append(nome)

        # ---------------------------------------------------------------------
        # PASSO 2 — Calcola uscita: OR di tutti gli allarmi
        # ---------------------------------------------------------------------

        supero_attivo = len(attivi) > 0

        # ---------------------------------------------------------------------
        # PASSO 3 — Scrivi uscita digitale verso impianto
        # ---------------------------------------------------------------------

        sv_uscita.v = supero_attivo

        # ---------------------------------------------------------------------
        # PASSO 4 — Log
        # ---------------------------------------------------------------------

        ora = datetime.now().strftime('%H:%M:%S')
        if supero_attivo:
            print(f"[{ora}]  SUPERO ATTIVO  -> misure in limite: {', '.join(attivi)}")
        else:
            print(f"[{ora}]  Nessun supero medie.")

        time.sleep(INTERVALLO_CICLO)

    except KeyboardInterrupt:
        print("Stop. Uscita.")
        sv_uscita.v = False   # spegni uscita alla chiusura
        break

    except Exception as errore:
        print(f"[ERRORE] {errore}")
        time.sleep(5)
