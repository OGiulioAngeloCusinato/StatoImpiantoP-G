"""
TEST 1 — Verifica completa della logica di stato impianto
==========================================================
Replica fedele di GestioneLogicaStatoSezione.c (Orion S.r.l.)

Ingressi per motore:
    marcia  -> allNdxSpento  (NOT marcia = spento)
    carico  -> potNdx        (soglia + ritardo countdown)
    bypass  -> allNdxBypass  (bypass attivo = guasto)

Priorita' stati (identica al C):
    1. NOT marcia            -> FERMO        (34)
    2. sotto minimo tecnico  -> TRANSITORIO  (31)  [counter == 0]
    3. bypass attivo         -> GUASTO       (35)
    4. altrimenti            -> NORMALE      (30)

Esegui con:   python test_1_logica.py
"""

# =============================================================================
# Codici stato e parametri
# =============================================================================

NORMALE      = 30
TRANSITORIO  = 31
MANUTENZIONE = 33
FERMO        = 34
GUASTO       = 35

SOGLIA  = 20.0
RITARDO = 30

# =============================================================================
# Funzioni di calcolo (identiche all'engine principale)
# =============================================================================

def calcola_stato_motore(marcia, bypass, carico, soglia, counter):
    """
    Replica di LogicaStatoMotore() dal codice C.
    Restituisce (stato, counter_aggiornato).
    """
    if not marcia:
        return FERMO, 0

    if carico > soglia:
        counter = RITARDO
    elif counter > 0:
        counter -= 1

    sotto_min_tec = (counter == 0)

    if sotto_min_tec:
        return TRANSITORIO, counter
    elif bypass:
        return GUASTO, counter
    else:
        return NORMALE, counter


def calcola_stato_sezione(s1, s2, s3):
    """
    Replica di StsSez_LogicaInC() dal codice C.
    """
    if s1 == GUASTO or s2 == GUASTO or s3 == GUASTO:
        return GUASTO
    if s1 == TRANSITORIO or s2 == TRANSITORIO or s3 == TRANSITORIO:
        return TRANSITORIO
    if s1 == FERMO and s2 == FERMO and s3 == FERMO:
        return FERMO
    return NORMALE


# =============================================================================
# Infrastruttura test
# =============================================================================

ok_tot = 0
ko_tot = 0

def controlla(desc, risultato, atteso, spiegazione):
    global ok_tot, ko_tot
    esito = "  OK  " if risultato == atteso else "ERRORE"
    if risultato == atteso:
        ok_tot += 1
    else:
        ko_tot += 1
    print(f"  [{esito}]  {desc}")
    print(f"           Atteso={atteso}  Ottenuto={risultato}")
    print(f"           {spiegazione}")
    if risultato != atteso:
        print(f"           *** RISULTATO NON CORRETTO ***")
    print()

def titolo(t):
    print()
    print("=" * 70)
    print(f"  {t}")
    print("=" * 70)
    print()


# =============================================================================
# BLOCCO A — Stato singolo motore
# =============================================================================

titolo("A — Regola 1: FERMO (34) — motore spento")

r, _ = calcola_stato_motore(False, False, 0.0,  SOGLIA, 0)
controlla("A1 — Motore spento, tutto a zero", r, FERMO,
    "marcia=NO -> FERMO. Prima regola, vince su tutto.")

r, _ = calcola_stato_motore(False, False, 80.0, SOGLIA, 30)
controlla("A2 — Motore spento, carico ancora alto (residuo sensore)", r, FERMO,
    "marcia=NO -> FERMO. Il carico non viene nemmeno guardato.")

r, _ = calcola_stato_motore(False, True,  80.0, SOGLIA, 30)
controlla("A3 — Motore spento con bypass attivo", r, FERMO,
    "marcia=NO -> FERMO. Anche il bypass viene ignorato se il motore è spento.")


titolo("A — Regola 2: TRANSITORIO (31) — sotto minimo tecnico (counter = 0)")

r, _ = calcola_stato_motore(True, False, 5.0,  SOGLIA, 0)
controlla("A4 — In marcia, carico basso (5%), counter già a zero", r, TRANSITORIO,
    "counter=0, carico<soglia -> rimane 0 -> sotto_min_tec=True -> TRANSITORIO."
    " (Al boot counter parte da 0: subito transitorio se carico è basso.)")

r, c = calcola_stato_motore(True, False, 5.0,  SOGLIA, 1)
controlla("A5 — In marcia, carico basso, counter=1 (ultimo secondo)", r, TRANSITORIO,
    f"counter=1 -> scende a 0 -> sotto_min_tec=True -> TRANSITORIO. Counter ora: {c}.")

r, c = calcola_stato_motore(True, False, 5.0,  SOGLIA, 2)
controlla("A6 — In marcia, carico basso, counter=2 (penultimo secondo)", r, NORMALE,
    f"counter=2 -> scende a 1 -> sotto_min_tec=False -> bypass=NO -> NORMALE. Counter ora: {c}.")

r, c = calcola_stato_motore(True, False, 5.0,  SOGLIA, 15)
controlla("A7 — In marcia, carico basso, counter=15 (a metà countdown)", r, NORMALE,
    f"counter=15 -> scende a 14 -> non ancora transitorio -> NORMALE. Counter ora: {c}.")


titolo("A — Transitorio ha PRIORITÀ su bypass (come nel C originale)")

r, c = calcola_stato_motore(True, True, 5.0, SOGLIA, 0)
controlla("A8 — In marcia, bypass=SI, carico basso, counter=0", r, TRANSITORIO,
    "counter=0 -> sotto_min_tec=True -> TRANSITORIO prima che venga guardato il bypass."
    " Priorità C: sottoMinTec PRIMA di bypass.")

r, c = calcola_stato_motore(True, True, 5.0, SOGLIA, 1)
controlla("A9 — In marcia, bypass=SI, carico basso, counter=1", r, TRANSITORIO,
    f"counter=1 -> scende a 0 -> sotto_min_tec=True -> TRANSITORIO. Bypass ignorato. Counter: {c}.")


titolo("A — Regola 3: GUASTO (35) — bypass attivo (solo se counter > 0)")

r, c = calcola_stato_motore(True, True,  5.0,  SOGLIA, 15)
controlla("A10 — In marcia, bypass=SI, carico basso, counter=15", r, GUASTO,
    f"counter=15 -> scende a 14 -> sotto_min_tec=False -> bypass=SI -> GUASTO. Counter: {c}.")

r, c = calcola_stato_motore(True, True,  80.0, SOGLIA, 30)
controlla("A11 — In marcia, bypass=SI, carico pieno (80%)", r, GUASTO,
    "carico=80%>soglia -> counter ricaricato a 30 -> sotto_min_tec=False -> bypass=SI -> GUASTO.")

r, c = calcola_stato_motore(True, True,  80.0, SOGLIA, 5)
controlla("A12 — In marcia, bypass=SI, carico alto, counter basso (5)", r, GUASTO,
    "carico=80%>soglia -> counter ricaricato a 30 -> sotto_min_tec=False -> bypass=SI -> GUASTO.")


titolo("A — Regola 4: NORMALE (30) — tutto ok")

r, c = calcola_stato_motore(True, False, 80.0, SOGLIA, 30)
controlla("A13 — In marcia, carico alto (80%), nessun bypass", r, NORMALE,
    f"carico=80%>soglia -> counter ricaricato a {c}. Tutto ok -> NORMALE.")

r, c = calcola_stato_motore(True, False, 21.0, SOGLIA, 30)
controlla("A14 — Carico appena sopra soglia (21%)", r, NORMALE,
    "carico=21%>soglia=20% -> sopra di 1 punto -> NORMALE.")

r, c = calcola_stato_motore(True, False, 80.0, SOGLIA, 5)
controlla("A15 — Carico torna alto dopo un calo (counter era a 5)", r, NORMALE,
    f"carico=80%>soglia -> counter ricaricato a {c}. Torna NORMALE.")

r, c = calcola_stato_motore(True, False, 5.0,  SOGLIA, 15)
controlla("A16 — Carico basso ma counter ancora in corso (15)", r, NORMALE,
    f"counter=15>0 -> scende a {c} -> sotto_min_tec=False -> bypass=NO -> NORMALE.")


# =============================================================================
# BLOCCO B — Stato sezione
# =============================================================================

titolo("B — Stato sezione: casi base")

r = calcola_stato_sezione(NORMALE, NORMALE, NORMALE)
controlla("B1 — Tutti e 3 normali", r, NORMALE,
    "M1=30 M2=30 M3=30 -> nessuna condizione critica -> NORMALE.")

r = calcola_stato_sezione(FERMO, FERMO, FERMO)
controlla("B2 — Tutti e 3 fermi (impianto spento)", r, FERMO,
    "M1=34 M2=34 M3=34 -> tutti fermi -> FERMO.")

r = calcola_stato_sezione(NORMALE, FERMO, FERMO)
controlla("B3 — M1 normale, M2 e M3 fermi", r, NORMALE,
    "Un motore normale basta -> NORMALE.")

r = calcola_stato_sezione(FERMO, FERMO, NORMALE)
controlla("B4 — Solo M3 normale, M1 e M2 fermi", r, NORMALE,
    "Anche solo M3 normale -> NORMALE.")


titolo("B — Stato sezione: TRANSITORIO")

r = calcola_stato_sezione(NORMALE, TRANSITORIO, FERMO)
controlla("B5 — M1 normale, M2 transitorio, M3 fermo", r, TRANSITORIO,
    "Un transitorio basta -> sezione TRANSITORIO.")

r = calcola_stato_sezione(TRANSITORIO, FERMO, FERMO)
controlla("B6 — Solo M1 in transitorio", r, TRANSITORIO,
    "Un transitorio basta -> TRANSITORIO.")

r = calcola_stato_sezione(TRANSITORIO, TRANSITORIO, TRANSITORIO)
controlla("B7 — Tutti in transitorio", r, TRANSITORIO,
    "Tutti in avvio/spegnimento -> TRANSITORIO.")


titolo("B — Stato sezione: GUASTO ha sempre la priorità massima")

r = calcola_stato_sezione(GUASTO, NORMALE, NORMALE)
controlla("B8 — Solo M1 in bypass/guasto", r, GUASTO,
    "Un guasto basta -> GUASTO.")

r = calcola_stato_sezione(NORMALE, GUASTO, TRANSITORIO)
controlla("B9 — M1 normale, M2 guasto, M3 transitorio", r, GUASTO,
    "GUASTO > TRANSITORIO: il bypass vince sul transitorio.")

r = calcola_stato_sezione(GUASTO, TRANSITORIO, FERMO)
controlla("B10 — M1 guasto, M2 transitorio, M3 fermo", r, GUASTO,
    "GUASTO presente -> sezione GUASTO.")

r = calcola_stato_sezione(FERMO, FERMO, GUASTO)
controlla("B11 — M1 e M2 fermi, solo M3 in bypass", r, GUASTO,
    "Un solo bypass -> sezione GUASTO.")


titolo("B — Casi reali dagli archivi storici P&G Roma")

r = calcola_stato_sezione(NORMALE, FERMO, NORMALE)
controlla("B12 — [11/07/2017 14:00] M1=1333KW, M2=0, M3=1266KW", r, NORMALE,
    "Archivio: CAMINO=30. Corrisponde.")

r = calcola_stato_sezione(GUASTO, FERMO, GUASTO)
controlla("B13 — [11/07/2017 23:00] M1=1057KW bypass, M2=0, M3=1077KW bypass", r, GUASTO,
    "Archivio: CAMINO=35. Corrisponde.")

r = calcola_stato_sezione(NORMALE, FERMO, TRANSITORIO)
controlla("B14 — [02/11/2016 08:00] M1=921KW, M2=0, M3=385KW transitorio", r, TRANSITORIO,
    "Archivio: sezione=31. Corrisponde.")

r = calcola_stato_sezione(GUASTO, FERMO, FERMO)
controlla("B15 — [02/11/2016 09:00] M1=1417KW bypass, M2=0, M3=23KW fermo", r, GUASTO,
    "Archivio: sezione=35. Corrisponde.")


# =============================================================================
# BLOCCO C — Assenza dati da ADAM5000 (nessun segnale dalla morsettiera)
#
# Quando i moduli ADAM5000 non sono collegati o non inviano dati,
# le NI Shared Variable restituiscono i valori di default:
#   bool   -> False (0)
#   double -> 0.0
#
# Comportamento atteso: tutti i motori vanno in FERMO (34)
# perche' marcia=False -> NOT marcia = True -> FERMO.
# Stato sezione = FERMO (34). Comportamento CORRETTO e SICURO:
# dati emissivi esclusi quando non si conosce lo stato reale.
# =============================================================================

titolo("C — Assenza dati ADAM5000: tutti i segnali a default (0 / False)")

r, _ = calcola_stato_motore(False, False, 0.0, SOGLIA, 0)
controlla("C1 — Motore con tutti i segnali a zero (default NI SV)",
    r, FERMO,
    "marcia=False (default bool) -> FERMO. "
    "bypass=False e carico=0.0 non vengono nemmeno guardati.")

r = calcola_stato_sezione(FERMO, FERMO, FERMO)
controlla("C2 — Tutti e 3 i motori senza dati -> sezione",
    r, FERMO,
    "Tutti FERMO -> sezione = FERMO (34). "
    "Comportamento sicuro: EDA esclude i dati emissivi.")

titolo("C — Dati parziali: alcuni motori senza segnale, altri operativi")

r_m1, _ = calcola_stato_motore(True,  False, 80.0, SOGLIA, 30)  # M1 operativo
r_m2, _ = calcola_stato_motore(False, False,  0.0, SOGLIA,  0)  # M2 senza dati
r_m3, _ = calcola_stato_motore(False, False,  0.0, SOGLIA,  0)  # M3 senza dati
r = calcola_stato_sezione(r_m1, r_m2, r_m3)
controlla("C3 — M1 operativo (80%), M2 e M3 senza dati (default 0)",
    r, NORMALE,
    "M1=NORMALE, M2=FERMO, M3=FERMO -> sezione NORMALE. "
    "Un motore in marcia e' sufficiente per la sezione normale.")

r_m1, _ = calcola_stato_motore(False, False, 0.0, SOGLIA, 0)   # M1 senza dati
r_m2, _ = calcola_stato_motore(True,  False, 5.0, SOGLIA, 0)   # M2 in avvio (carico basso)
r_m3, _ = calcola_stato_motore(False, False, 0.0, SOGLIA, 0)   # M3 senza dati
r = calcola_stato_sezione(r_m1, r_m2, r_m3)
controlla("C4 — M1 senza dati, M2 in avvio (carico basso), M3 senza dati",
    r, TRANSITORIO,
    "M1=FERMO, M2=TRANSITORIO (carico basso), M3=FERMO -> sezione TRANSITORIO. "
    "Il transitorio di M2 fa scattare la sezione.")


# =============================================================================
# RIEPILOGO
# =============================================================================

print()
print("=" * 70)
print(f"  RIEPILOGO:  {ok_tot} test OK  —  {ko_tot} test con ERRORI")
print("=" * 70)
if ko_tot == 0:
    print()
    print("  Logica corretta. Procedi con test_2_connessione_sv.py.")
else:
    print()
    print("  CI SONO ERRORI. Non procedere in produzione.")
print()
