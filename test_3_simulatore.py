"""
TEST 3 — Simulatore interattivo (senza hardware)
=================================================
Permette di inserire manualmente i valori dei segnali
e vedere in tempo reale che stato produce il calcolo.

Utile per:
  - Verificare la logica prima di andare in produzione
  - Mostrare il funzionamento a un operatore
  - Trovare casi limite (es: cosa succede se M1 è in guasto e M2 in transitorio?)

NON scrive niente sulle NI Shared Variable.
NON richiede hardware collegato.

Esegui con:  python test_3_simulatore.py
"""

import time
from datetime import datetime


# =============================================================================
# Codici stato
# =============================================================================

NORMALE      = 30
TRANSITORIO  = 31
MANUTENZIONE = 33
FERMO        = 34
GUASTO       = 35

NOMI_STATO = {
    30: "NORMALE      (30)",
    31: "TRANSITORIO  (31)",
    33: "MANUTENZIONE (33)",
    34: "FERMO        (34)",
    35: "GUASTO       (35)",
}

SOGLIA_DEFAULT  = 20.0
RITARDO_DEFAULT = 30


# =============================================================================
# Calcolo stato motore e sezione (identici all'engine)
# =============================================================================

def calcola_stato_motore(marcia, allarme, anomalia, carico, soglia, counter):
    if not marcia:
        counter = 0
        return FERMO, counter
    if allarme or anomalia:
        return GUASTO, counter
    if carico > soglia:
        counter = RITARDO_DEFAULT
    elif counter > 0:
        counter -= 1
    if counter == 0:
        return TRANSITORIO, counter
    return NORMALE, counter


def calcola_stato_sezione(s1, s2, s3):
    if s1 == GUASTO or s2 == GUASTO or s3 == GUASTO:
        return GUASTO
    if s1 == TRANSITORIO or s2 == TRANSITORIO or s3 == TRANSITORIO:
        return TRANSITORIO
    if s1 == FERMO and s2 == FERMO and s3 == FERMO:
        return FERMO
    return NORMALE


# =============================================================================
# Funzioni di input da console
# =============================================================================

def chiedi_bool(domanda):
    while True:
        r = input(f"  {domanda} [s/n]: ").strip().lower()
        if r in ('s', 'si', 'sì', 'y', 'yes', '1'):
            return True
        if r in ('n', 'no', '0'):
            return False
        print("  Digita 's' oppure 'n'.")


def chiedi_float(domanda, default):
    while True:
        r = input(f"  {domanda} [default={default}]: ").strip()
        if r == '':
            return float(default)
        try:
            return float(r)
        except ValueError:
            print("  Inserisci un numero valido.")


# =============================================================================
# Modalità 1: inserimento manuale una volta sola
# =============================================================================

def modalita_manuale():
    print()
    print("Inserisci i valori dei segnali per ogni motore.")
    print("(Per ogni domanda premi Invio per usare il valore di default)")
    print()

    dati = []
    for n in range(1, 4):
        print(f"--- MOTORE {n} ---")
        marcia   = chiedi_bool(f"M{n} in marcia?")
        allarme  = chiedi_bool(f"M{n} allarme?")
        anomalia = chiedi_bool(f"M{n} anomalia?")
        carico   = chiedi_float(f"M{n} carico (%)", 0.0)
        soglia   = chiedi_float(f"M{n} soglia minimo tecnico (%)", SOGLIA_DEFAULT)
        dati.append((marcia, allarme, anomalia, carico, soglia))
        print()

    manutenzione = chiedi_bool("Bit manutenzione attivo?")

    # Calcolo
    stati = []
    counters = [0, 0, 0]
    for i, (marcia, allarme, anomalia, carico, soglia) in enumerate(dati):
        stato, counters[i] = calcola_stato_motore(
            marcia, allarme, anomalia, carico, soglia, counters[i])
        stati.append(stato)

    sezione = calcola_stato_sezione(*stati)
    finale  = MANUTENZIONE if manutenzione else sezione

    # Risultato
    print()
    print("=" * 50)
    print("RISULTATO:")
    print("=" * 50)
    for i, s in enumerate(stati):
        print(f"  Motore {i+1}  ->  {NOMI_STATO[s]}")
    print(f"  Sezione   ->  {NOMI_STATO[sezione]}")
    print(f"  Finale    ->  {NOMI_STATO[finale]}")
    print("=" * 50)


# =============================================================================
# Modalità 2: ciclo automatico con valori fissi (simula il ciclo dell'engine)
# =============================================================================

def modalita_ciclo():
    print()
    print("Inserisci i valori iniziali. Il simulatore gira ogni secondo")
    print("e mostra come evolve il counter del ritardo.")
    print()

    dati = []
    for n in range(1, 4):
        print(f"--- MOTORE {n} ---")
        marcia   = chiedi_bool(f"M{n} in marcia?")
        allarme  = chiedi_bool(f"M{n} allarme?")
        anomalia = chiedi_bool(f"M{n} anomalia?")
        carico   = chiedi_float(f"M{n} carico (%)", 0.0)
        soglia   = chiedi_float(f"M{n} soglia (%)", SOGLIA_DEFAULT)
        dati.append((marcia, allarme, anomalia, carico, soglia))
        print()

    manutenzione = chiedi_bool("Bit manutenzione?")
    print()
    print("Ciclo in corso. Premi Ctrl+C per fermare.")
    print()

    counters = [0, 0, 0]

    try:
        while True:
            stati = []
            for i, (marcia, allarme, anomalia, carico, soglia) in enumerate(dati):
                stato, counters[i] = calcola_stato_motore(
                    marcia, allarme, anomalia, carico, soglia, counters[i])
                stati.append(stato)

            sezione = calcola_stato_sezione(*stati)
            finale  = MANUTENZIONE if manutenzione else sezione

            ora = datetime.now().strftime('%H:%M:%S')
            print(
                f"[{ora}]  "
                f"M1={stati[0]}(cnt={counters[0]:2d})  "
                f"M2={stati[1]}(cnt={counters[1]:2d})  "
                f"M3={stati[2]}(cnt={counters[2]:2d})  "
                f"->  Sez={sezione}  Fin={finale}"
            )
            time.sleep(1)

    except KeyboardInterrupt:
        print()
        print("Simulazione fermata.")


# =============================================================================
# Menu principale
# =============================================================================

print()
print("=" * 50)
print("  SIMULATORE STATO IMPIANTO - P&G Roma")
print("=" * 50)
print()
print("  1  Calcolo singolo (inserisci valori, vedi risultato)")
print("  2  Ciclo continuo  (vedi evoluzione nel tempo)")
print()

scelta = input("Scegli modalità [1/2]: ").strip()

if scelta == '1':
    modalita_manuale()
elif scelta == '2':
    modalita_ciclo()
else:
    print("Scelta non valida. Riavvia lo script.")
