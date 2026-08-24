r"""
================================================================================
 setup_baza.py
--------------------------------------------------------------------------------
 Završni rad: "Implementacija Neo4j baze podataka za aplikaciju za preporuku
              smještaja"
 Kandidat:    Jerko Furčić
 Mentor:      prof. Vujasnović
 Faza:        2 - Implementacija baze
--------------------------------------------------------------------------------
 SVRHA SKRIPTE
 Pokreće Cypher skripte iz mape "cypher" i provjerava ishod:
   1. 01_shema_constraints.cypher - ograničenja i indeksi,
   2. 02_test_podaci.cypher       - probni skup podataka,
   3. kontrolno prebrojavanje čvorova i veza.

 ZAŠTO ZASEBNA SKRIPTA, A NE RUČNO KOPIRANJE U NEO4J BROWSER
 Ručno kopiranje nije ponovljivo: nakon svake izmjene sheme trebalo bi ponoviti
 niz koraka i pouzdati se u to da nijedan nije preskočen. Ovako je postavljanje
 baze jedna naredba, a ishod se automatski provjerava.

 POKRETANJE (iz korijena projekta)
   .venv\Scripts\activate
   python Kod\setup_baza.py

 Skripte su idempotentne (IF NOT EXISTS, MERGE), pa se smiju pokrenuti više puta.
================================================================================
"""

# --- Standardna biblioteka ----------------------------------------------------
import os
import sys
from pathlib import Path

# --- Vanjske biblioteke -------------------------------------------------------
from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import Neo4jError, ServiceUnavailable


# Mapa u kojoj se nalazi ova skripta - putanje se grade u odnosu na nju,
# pa skripta radi neovisno o tome iz koje je mape pokrenuta.
MAPA_SKRIPTE = Path(__file__).resolve().parent
MAPA_CYPHER = MAPA_SKRIPTE / "cypher"


# ==============================================================================
# 1. RAZLAGANJE CYPHER DATOTEKE NA POJEDINAČNE NAREDBE
# ==============================================================================
def razlozi_na_naredbe(tekst: str) -> list[str]:
    """
    Razlaže sadržaj .cypher datoteke na popis pojedinačnih naredbi.

    Neo4j driver izvršava jednu naredbu po pozivu, dok datoteka sadrži više
    naredbi odvojenih znakom ';'. Metoda uklanja komentare (// do kraja retka)
    i razdvaja naredbe, pazeći pritom da se ';' i '//' unutar tekstualnih
    literala ne tumače kao razdjelnik odnosno komentar.

    Args:
        tekst (str): cjelovit sadržaj .cypher datoteke.

    Returns:
        list[str]: popis naredbi bez komentara i praznih redaka.
    """
    naredbe: list[str] = []
    trenutna: list[str] = []

    u_navodnicima: str | None = None  # znak navodnika unutar kojeg se nalazimo
    i = 0
    duljina = len(tekst)

    while i < duljina:
        znak = tekst[i]

        # --- Unutar tekstualnog literala: sve se prepisuje doslovno -----------
        if u_navodnicima:
            trenutna.append(znak)
            # Obrnuta kosa crta štiti sljedeći znak (npr. \' unutar niza).
            if znak == "\\" and i + 1 < duljina:
                trenutna.append(tekst[i + 1])
                i += 2
                continue
            if znak == u_navodnicima:
                u_navodnicima = None
            i += 1
            continue

        # --- Početak tekstualnog literala -------------------------------------
        if znak in ("'", '"'):
            u_navodnicima = znak
            trenutna.append(znak)
            i += 1
            continue

        # --- Komentar '//' - preskače se do kraja retka ------------------------
        if znak == "/" and i + 1 < duljina and tekst[i + 1] == "/":
            while i < duljina and tekst[i] != "\n":
                i += 1
            continue

        # --- Kraj naredbe ------------------------------------------------------
        if znak == ";":
            naredba = "".join(trenutna).strip()
            if naredba:
                naredbe.append(naredba)
            trenutna = []
            i += 1
            continue

        trenutna.append(znak)
        i += 1

    # Posljednja naredba ne mora završavati znakom ';'.
    ostatak = "".join(trenutna).strip()
    if ostatak:
        naredbe.append(ostatak)

    return naredbe


# ==============================================================================
# 2. POKRETANJE JEDNE CYPHER DATOTEKE
# ==============================================================================
def pokreni_datoteku(driver, baza: str, putanja: Path) -> tuple[int, int]:
    """
    Pokreće sve naredbe iz zadane .cypher datoteke.

    Svaka se naredba izvršava u vlastitoj transakciji. To je nužno jer Neo4j
    ne dopušta miješanje naredbi nad shemom (CREATE CONSTRAINT, CREATE INDEX)
    i naredbi nad podacima unutar iste transakcije.

    Args:
        driver: otvoreni Neo4j driver.
        baza (str): naziv baze podataka.
        putanja (Path): putanja do .cypher datoteke.

    Returns:
        tuple[int, int]: (broj uspješnih naredbi, broj neuspješnih naredbi).
    """
    if not putanja.exists():
        print(f"[GREŠKA] Datoteka ne postoji: {putanja}")
        return (0, 1)

    naredbe = razlozi_na_naredbe(putanja.read_text(encoding="utf-8"))
    print(f"\n>>> {putanja.name} - pronađeno naredbi: {len(naredbe)}")

    uspjesno = 0
    neuspjesno = 0

    with driver.session(database=baza) as sesija:
        for redni_broj, naredba in enumerate(naredbe, start=1):
            # Prvi redak naredbe služi kao kratka oznaka u ispisu.
            oznaka = naredba.splitlines()[0][:64]
            try:
                sazetak = sesija.run(naredba).consume()
                brojac = sazetak.counters
                promjene = []
                if brojac.nodes_created:
                    promjene.append(f"čvorova +{brojac.nodes_created}")
                if brojac.relationships_created:
                    promjene.append(f"veza +{brojac.relationships_created}")
                if brojac.properties_set:
                    promjene.append(f"svojstava {brojac.properties_set}")
                if brojac.constraints_added:
                    promjene.append(f"ograničenja +{brojac.constraints_added}")
                if brojac.indexes_added:
                    promjene.append(f"indeksa +{brojac.indexes_added}")

                opis = ", ".join(promjene) if promjene else "bez promjena"
                print(f"    [{redni_broj:>2}] OK   {oznaka:<64} ({opis})")
                uspjesno += 1

            except Neo4jError as greska:
                print(f"    [{redni_broj:>2}] PAD  {oznaka}")
                print(f"         {greska.code}")
                print(f"         {greska.message}")
                neuspjesno += 1

    return (uspjesno, neuspjesno)


# ==============================================================================
# 3. KONTROLNO PREBROJAVANJE
# ==============================================================================
def provjeri_stanje(driver, baza: str) -> bool:
    """
    Prebrojava čvorove i veze te uspoređuje s očekivanim vrijednostima
    navedenima u zaglavlju skripte 02_test_podaci.cypher.

    Returns:
        bool: True ako svi brojevi odgovaraju očekivanima.
    """
    # Očekivane vrijednosti prema 02_test_podaci.cypher, odjeljak 8.
    ocekivani_cvorovi = {"Location": 5, "Accommodation": 10, "User": 8}
    ocekivane_veze = {"BOOKED": 16, "REVIEWED": 10, "LOCATED_IN": 10}

    sve_odgovara = True

    with driver.session(database=baza) as sesija:
        print("\n--- Čvorovi ---")
        stvarni_cvorovi = {
            zapis["oznaka"]: zapis["broj"]
            for zapis in sesija.run(
                "MATCH (n) RETURN labels(n)[0] AS oznaka, count(*) AS broj "
                "ORDER BY oznaka"
            )
        }
        for oznaka, ocekivano in ocekivani_cvorovi.items():
            stvarno = stvarni_cvorovi.get(oznaka, 0)
            status = "OK " if stvarno == ocekivano else "PAD"
            if stvarno != ocekivano:
                sve_odgovara = False
            print(f"    [{status}] {oznaka:<16} {stvarno:>3} (očekivano {ocekivano})")

        print("\n--- Veze ---")
        stvarne_veze = {
            zapis["veza"]: zapis["broj"]
            for zapis in sesija.run(
                "MATCH ()-[r]->() RETURN type(r) AS veza, count(*) AS broj "
                "ORDER BY veza"
            )
        }
        for veza, ocekivano in ocekivane_veze.items():
            stvarno = stvarne_veze.get(veza, 0)
            status = "OK " if stvarno == ocekivano else "PAD"
            if stvarno != ocekivano:
                sve_odgovara = False
            print(f"    [{status}] {veza:<16} {stvarno:>3} (očekivano {ocekivano})")

        # --- Objekti sheme ----------------------------------------------------
        print("\n--- Objekti sheme ---")
        ogranicenja = list(sesija.run("SHOW CONSTRAINTS YIELD name RETURN name"))
        indeksi = list(
            sesija.run(
                "SHOW INDEXES YIELD name, type WHERE type <> 'LOOKUP' "
                "RETURN name, type ORDER BY name"
            )
        )
        print(f"    Ograničenja : {len(ogranicenja)}")
        for zapis in ogranicenja:
            print(f"        - {zapis['name']}")
        print(f"    Indeksi     : {len(indeksi)}")
        for zapis in indeksi:
            print(f"        - {zapis['name']} ({zapis['type']})")

    return sve_odgovara


# ==============================================================================
# 4. ULAZNA TOČKA PROGRAMA
# ==============================================================================
def main() -> int:
    print("=" * 78)
    print(" POSTAVLJANJE BAZE - Faza 2")
    print("=" * 78)

    load_dotenv(MAPA_SKRIPTE / ".env")
    uri = os.getenv("NEO4J_URI")
    korisnik = os.getenv("NEO4J_USERNAME")
    lozinka = os.getenv("NEO4J_PASSWORD")
    baza = os.getenv("NEO4J_DATABASE", "neo4j")

    if not all((uri, korisnik, lozinka)):
        print("[GREŠKA] Nedostaju kredencijali u Kod/.env")
        return 1

    print(f"URI  : {uri}")
    print(f"Baza : {baza}")

    driver = None
    try:
        driver = GraphDatabase.driver(uri, auth=(korisnik, lozinka))
        driver.verify_connectivity()

        ukupno_neuspjesnih = 0
        for naziv_datoteke in ("01_shema_constraints.cypher", "02_test_podaci.cypher"):
            _, neuspjesno = pokreni_datoteku(driver, baza, MAPA_CYPHER / naziv_datoteke)
            ukupno_neuspjesnih += neuspjesno

        stanje_ispravno = provjeri_stanje(driver, baza)

        print("\n" + "-" * 78)
        if ukupno_neuspjesnih == 0 and stanje_ispravno:
            print("REZULTAT: Baza je postavljena i stanje odgovara očekivanom.")
            return 0

        print(f"REZULTAT: Neuspjelih naredbi: {ukupno_neuspjesnih}. "
              f"Stanje odgovara očekivanom: {'da' if stanje_ispravno else 'NE'}.")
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
