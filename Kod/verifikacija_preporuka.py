r"""
================================================================================
 verifikacija_preporuka.py
--------------------------------------------------------------------------------
 Završni rad: "Implementacija Neo4j baze podataka za aplikaciju za preporuku
              smještaja"
 Kandidat:    Jerko Furčić
 Mentor:      prof. Vujasnović
 Faza:        2 - Testiranje upita
--------------------------------------------------------------------------------
 SVRHA SKRIPTE
 Dokazuje da upit za preporuke daje ISPRAVAN rezultat. Dokaz se izvodi
 usporedbom izlaza upita s poretkom koji je RUČNO izračunat iz probnih podataka
 i zapisan u skripti 02_test_podaci.cypher, odjeljak 9:

     za korisnika u001 očekivano:  a004, a008, a005, a003
     za korisnika u008 očekivano:  prazan rezultat (problem hladnog starta)

 Bez unaprijed poznatog očekivanog rezultata ispravnost upita ne može se dokazati
 - može se samo primijetiti da upit "nešto vraća". Zato je probni skup podataka
 namjerno malen.

 Upiti se NE prepisuju u ovu skriptu nego se učitavaju iz datoteke
 03_preporuke.cypher. Time postoji samo jedan izvor istine: ono što je
 dokumentirano u radu doslovno je ono što se izvršava.

 POKRETANJE (iz korijena projekta)
   .venv\Scripts\activate
   python Kod\verifikacija_preporuka.py
================================================================================
"""

# --- Standardna biblioteka ----------------------------------------------------
import os
import sys
from pathlib import Path

# --- Vanjske biblioteke -------------------------------------------------------
from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable

# --- Vlastiti moduli ----------------------------------------------------------
# Razlaganje .cypher datoteke na pojedinačne naredbe već je riješeno u
# setup_baza.py, pa se funkcija ponovno koristi umjesto da se prepisuje.
from setup_baza import razlozi_na_naredbe


MAPA_SKRIPTE = Path(__file__).resolve().parent
MAPA_CYPHER = MAPA_SKRIPTE / "cypher"

# Očekivani poredak preporuka za korisnika u001, izračunat ručno.
# Izvor: 02_test_podaci.cypher, odjeljak 9.
OCEKIVANI_POREDAK_U001 = ["a004", "a008", "a005", "a003"]


# ==============================================================================
# 1. POMOĆNI ISPIS
# ==============================================================================
def ispisi_tablicu(zapisi: list[dict], naslov: str = "") -> None:
    """
    Ispisuje popis rječnika kao poravnatu tablicu.

    Args:
        zapisi (list[dict]): rezultat upita pretvoren u popis rječnika.
        naslov (str): neobavezan naslov iznad tablice.
    """
    if naslov:
        print(f"\n  {naslov}")

    if not zapisi:
        print("      (prazan rezultat)")
        return

    stupci = list(zapisi[0].keys())
    sirine = {
        stupac: max(len(str(stupac)), max(len(str(z.get(stupac, ""))) for z in zapisi))
        for stupac in stupci
    }

    zaglavlje = "  ".join(f"{s:<{sirine[s]}}" for s in stupci)
    print("      " + zaglavlje)
    print("      " + "-" * len(zaglavlje))
    for zapis in zapisi:
        print("      " + "  ".join(f"{str(zapis.get(s, '')):<{sirine[s]}}" for s in stupci))


def izvrsi(sesija, upit: str, **parametri) -> list[dict]:
    """Izvršava upit i vraća rezultat kao popis rječnika."""
    return [zapis.data() for zapis in sesija.run(upit, **parametri)]


# ==============================================================================
# 2. VERIFIKACIJA
# ==============================================================================
def verificiraj(sesija, upiti: list[str]) -> bool:
    """
    Pokreće upite iz 03_preporuke.cypher i provjerava ključne ishode.

    Returns:
        bool: True ako su obje kontrolne provjere prošle.
    """
    upit1_osnovno = upiti[0]
    upit2_tezinski = upiti[1]
    upit3_jaccard = upiti[2]
    upit4_hladni_start = upiti[3]
    upit5_obrazlozenje = upiti[4]
    upit6_pretraga = upiti[5]

    sve_prolazi = True

    # ==========================================================================
    # PROVJERA 1 - osnovno kolaborativno filtriranje za u001
    # ==========================================================================
    print("\n" + "=" * 78)
    print(" PROVJERA 1 - Upit 1: osnovno kolaborativno filtriranje (u001)")
    print("=" * 78)

    rezultat = izvrsi(sesija, upit1_osnovno, userId="u001")
    ispisi_tablicu(rezultat, "Izlaz upita:")

    dobiveni_poredak = [zapis["id"] for zapis in rezultat]
    print(f"\n      Očekivani poredak : {OCEKIVANI_POREDAK_U001}")
    print(f"      Dobiveni poredak  : {dobiveni_poredak}")

    if dobiveni_poredak == OCEKIVANI_POREDAK_U001:
        print("      >>> PROLAZI - poredak odgovara ručnom izračunu.")
    else:
        print("      >>> PAD - poredak NE odgovara ručnom izračunu.")
        sve_prolazi = False

    # ==========================================================================
    # PROVJERA 2 - hladni start za u008
    # ==========================================================================
    print("\n" + "=" * 78)
    print(" PROVJERA 2 - Upit 1 za korisnika bez rezervacija (u008)")
    print("=" * 78)

    rezultat_u008 = izvrsi(sesija, upit1_osnovno, userId="u008")
    ispisi_tablicu(rezultat_u008, "Izlaz upita:")

    if not rezultat_u008:
        print("\n      >>> PROLAZI - prazan rezultat, kako je i očekivano.")
        print("          Ovo je problem hladnog starta; rješava ga Upit 4.")
    else:
        print("\n      >>> PAD - očekivan je prazan rezultat.")
        sve_prolazi = False

    # ==========================================================================
    # OSTALI UPITI - prikaz rezultata za dokumentaciju
    # ==========================================================================
    print("\n" + "=" * 78)
    print(" OSTALI UPITI - izlazi za dokumentaciju rada")
    print("=" * 78)

    ispisi_tablicu(
        izvrsi(sesija, upit2_tezinski, userId="u001"),
        "Upit 2 - preporuka težinski po ocjenama (u001):",
    )

    ispisi_tablicu(
        izvrsi(sesija, upit3_jaccard, userId="u001"),
        "Upit 3 - Jaccardov koeficijent sličnosti (u001):",
    )

    ispisi_tablicu(
        izvrsi(sesija, upit4_hladni_start, grad=None),
        "Upit 4 - zamjenska strategija za hladni start (svi gradovi):",
    )

    ispisi_tablicu(
        izvrsi(sesija, upit5_obrazlozenje, userId="u001", preporukaId="a004"),
        "Upit 5 - obrazloženje preporuke a004 za u001:",
    )

    ispisi_tablicu(
        izvrsi(
            sesija,
            upit6_pretraga,
            grad="Split",
            maxCijena=200.0,
            minKapacitet=4,
            tip=None,
        ),
        "Upit 6 - pretraga: Split, do 200 EUR, najmanje 4 osobe:",
    )

    return sve_prolazi


# ==============================================================================
# 3. ULAZNA TOČKA PROGRAMA
# ==============================================================================
def main() -> int:
    print("=" * 78)
    print(" VERIFIKACIJA UPITA ZA PREPORUKE - Faza 2")
    print("=" * 78)

    load_dotenv(MAPA_SKRIPTE / ".env")
    uri = os.getenv("NEO4J_URI")
    korisnik = os.getenv("NEO4J_USERNAME")
    lozinka = os.getenv("NEO4J_PASSWORD")
    baza = os.getenv("NEO4J_DATABASE", "neo4j")

    if not all((uri, korisnik, lozinka)):
        print("[GREŠKA] Nedostaju kredencijali u Kod/.env")
        return 1

    putanja_upita = MAPA_CYPHER / "03_preporuke.cypher"
    upiti = razlozi_na_naredbe(putanja_upita.read_text(encoding="utf-8"))
    print(f"Učitano upita iz {putanja_upita.name}: {len(upiti)}")

    if len(upiti) < 6:
        print(f"[GREŠKA] Očekivano je 6 upita, pronađeno {len(upiti)}.")
        return 1

    driver = None
    try:
        driver = GraphDatabase.driver(uri, auth=(korisnik, lozinka))
        driver.verify_connectivity()

        with driver.session(database=baza) as sesija:
            sve_prolazi = verificiraj(sesija, upiti)

        print("\n" + "-" * 78)
        if sve_prolazi:
            print("REZULTAT: Sve kontrolne provjere su prošle.")
            print("          Algoritam preporuke daje ručno provjeren ispravan poredak.")
            return 0

        print("REZULTAT: Barem jedna kontrolna provjera nije prošla.")
        return 1

    except ServiceUnavailable:
        print(f"[GREŠKA] Baza nije dostupna na adresi {uri}.")
        print("         Pokreni instancu u Neo4j Desktopu (Start).")
        return 1

    except Exception as greska:
        print(f"[GREŠKA] {type(greska).__name__}: {greska}")
        return 1

    finally:
        if driver is not None:
            driver.close()


if __name__ == "__main__":
    sys.exit(main())
