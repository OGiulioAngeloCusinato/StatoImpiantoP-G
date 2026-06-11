# Stato Impianto - P&G Roma

Gestione stato impianto per il sistema SME (Sistema Monitoraggio Emissioni) P&G Roma.

## Descrizione

Script Python che replica la logica di `GestioneLogicaStatoSezione.c` (Orion S.r.l.)
per il calcolo dello stato impianto basato sui segnali dei 3 motori.

Legge le NI Shared Variable dai moduli ADAM5000 e scrive lo stato sezione
sulla NI Shared Variable letta dal nuovo EDA.

## Stati EDA

| Codice | Stato |
|--------|-------|
| 30 | Normale funzionamento |
| 31 | Transitorio (sotto minimo tecnico) |
| 34 | Fermo (motore spento) |
| 35 | Guasto (bypass attivo) |

## File principali

| File | Descrizione |
|------|-------------|
| `engine_pg_roma.py` | Engine principale stato impianto |
| `supero_medie.py` | Gestione uscita digitale supero medie emissive |
| `sv_core.py` | Wrapper NI Shared Variable (richiede dsr.dll) |

## Test

```bash
python test_1_logica.py          # logica pura, nessun hardware
python test_locale.py            # simulatore interattivo, nessun hardware
python test_2_connessione_sv.py  # connessione NI reale, richiede hardware
```

## Avvio

```bash
python engine_pg_roma.py
```

Richiede Python 3.11 a 32 bit e dsr.dll nella stessa cartella.
