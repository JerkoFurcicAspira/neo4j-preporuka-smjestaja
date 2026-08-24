r"""
================================================================================
 test_connection.py
--------------------------------------------------------------------------------
 Završni rad: "Implementacija Neo4j baze podataka za aplikaciju za preporuku
              smještaja"
 Kandidat:    Jerko Furčić
 Mentor:      prof. Vujasnović
 Faza:        0 - Postavljanje okoline i priprema
--------------------------------------------------------------------------------
 SVRHA SKRIPTE
 Ova skripta je prvi tehnički korak projekta. Njezina jedina zadaća je
 provjeriti da je razvojna okolina ispravno postavljena, tj.:
   1. da su kredencijali ispravno zapisani u .env datoteci,
   2. da je Neo4j baza pokrenuta i dostupna na zadanoj adresi (URI),
   3. da Python driver može otvoriti sesiju i izvršiti Cypher upit.

 POKRETANJE (iz korijena projekta, uz aktivirano virtualno okruženje)
   .venv\Scripts\activate
   pip install -r Kod\requirements.txt
   python Kod\test_connection.py
================================================================================
"""

# --- Standardna biblioteka ----------------------------------------------------
import os      # čitanje varijabli okoline (environment variables)
import sys     # kontrolirani izlaz iz programa s odgovarajućim kodom

# --- Vanjske biblioteke -------------------------------------------------------
from dotenv import load_dotenv          # učitavanje .env datoteke u os.environ
from neo4j import GraphDatabase         # službeni Neo4j driver za Python
from neo4j.exceptions import (
    AuthError,        # pogrešno korisničko ime ili lozinka
    ServiceUnavailable,  # baza nije pokrenuta / neispravan URI / mreža
    Neo4jError,       # općenita greška koju je vratila sama baza
)


# ==============================================================================
# 1. UČITAVANJE KONFIGURACIJE
# ==============================================================================
def ucitaj_konfiguraciju() -> dict:
    """
    Učitava kredencijale iz .env datoteke i vraća ih kao rječnik.

    Kredencijali se drže izvan izvornog koda (u .env datoteci) zbog
    sigurnosti - tako lozinka nikada ne završi u Git repozitoriju.

    Returns:
        dict: {"uri": ..., "user": ..., "password": ..., "database": ...}

    Raises:
        ValueError: ako neka od obaveznih varijabli nije postavljena.
    """
    # load_dotenv() pronalazi .env datoteku i njezine vrijednosti
    # ubacuje u os.environ. Ako datoteka ne postoji, tiho vraća False.
    load_dotenv()

    konfiguracija = {
        "uri": os.getenv("NEO4J_URI"),
        "user": os.getenv("NEO4J_USERNAME"),
        "password": os.getenv("NEO4J_PASSWORD"),
        # Naziv baze nije obavezan - ako nije zadan, koristi se "neo4j".
        "database": os.getenv("NEO4J_DATABASE", "neo4j"),
    }

    # Provjera da su sve OBAVEZNE varijable prisutne i neprazne.
    nedostaju = [
        naziv.upper()
        for naziv, vrijednost in (
            ("neo4j_uri", konfiguracija["uri"]),
            ("neo4j_username", konfiguracija["user"]),
            ("neo4j_password", konfiguracija["password"]),
        )
        if not vrijednost
    ]
    if nedostaju:
        raise ValueError(
            "U .env datoteci nedostaju varijable: " + ", ".join(nedostaju)
        )

    return konfiguracija


# ==============================================================================
# 2. TESTIRANJE VEZE
# ==============================================================================
def testiraj_vezu(konfiguracija: dict) -> bool:
    """
    Otvara vezu na Neo4j bazu i izvršava jednostavan kontrolni Cypher upit.

    Args:
        konfiguracija (dict): rezultat funkcije ucitaj_konfiguraciju().

    Returns:
        bool: True ako je veza uspješna, inače False.
    """
    driver = None  # deklaracija izvan try bloka da bude dostupna u finally

    try:
        # ----------------------------------------------------------------------
        # 2.1. Kreiranje driver objekta.
        # Driver je "teški" objekt - u pravoj aplikaciji kreira se SAMO JEDNOM
        # i ponovno koristi (connection pooling). Ovdje ga kreiramo lokalno
        # jer je ovo izolirana test skripta.
        # ----------------------------------------------------------------------
        driver = GraphDatabase.driver(
            konfiguracija["uri"],
            auth=(konfiguracija["user"], konfiguracija["password"]),
        )

        # ----------------------------------------------------------------------
        # 2.2. verify_connectivity() provjerava dostupnost servera i
        #      valjanost kredencijala bez izvršavanja korisničkog upita.
        # ----------------------------------------------------------------------
        driver.verify_connectivity()
        print("[OK] Veza s Neo4j serverom je uspješno uspostavljena.")

        # ----------------------------------------------------------------------
        # 2.3. Kontrolni Cypher upit.
        # "RETURN 1 AS test" je najlakši mogući upit - dokazuje da baza
        # prihvaća i izvršava Cypher.
        # ----------------------------------------------------------------------
        with driver.session(database=konfiguracija["database"]) as sesija:
            rezultat = sesija.run("RETURN 1 AS test")
            vrijednost = rezultat.single()["test"]
            print(f"[OK] Kontrolni Cypher upit izvršen (RETURN 1 -> {vrijednost}).")

            # ------------------------------------------------------------------
            # 2.4. Dijagnostika: verzija i izdanje baze.
            # Podatak je koristan za dokumentaciju završnog rada
            # (poglavlje "Razvojna okolina").
            # ------------------------------------------------------------------
            # Filtriranje po nazivu "Neo4j Kernel" je nužno: novije verzije
            # baze vraćaju više komponenti, pa bi bez uvjeta WHERE metoda
            # .single() prijavila upozorenje o višestrukim zapisima.
            info = sesija.run(
                """
                CALL dbms.components()
                YIELD name, versions, edition
                WHERE name = 'Neo4j Kernel'
                RETURN name, versions[0] AS verzija, edition
                """
            ).single()
            print(f"[INFO] {info['name']} {info['verzija']} ({info['edition']})")

            # ------------------------------------------------------------------
            # 2.5. Trenutno stanje grafa - očekivano 0 na početku projekta.
            # ------------------------------------------------------------------
            broj_cvorova = sesija.run(
                "MATCH (n) RETURN count(n) AS broj"
            ).single()["broj"]
            print(f"[INFO] Trenutni broj čvorova u bazi: {broj_cvorova}")

        return True

    # --------------------------------------------------------------------------
    # OBRADA POGREŠAKA - od najspecifičnije prema najopćenitijoj
    # --------------------------------------------------------------------------
    except AuthError:
        print("[GREŠKA] Autentifikacija nije uspjela.")
        print("         Provjeri NEO4J_USERNAME i NEO4J_PASSWORD u .env datoteci.")

    except ServiceUnavailable:
        print("[GREŠKA] Baza nije dostupna na adresi: " f"{konfiguracija['uri']}")
        print("         Provjeri je li Neo4j instanca pokrenuta te je li")
        print("         NEO4J_URI ispravan (bolt://localhost:7687 ili neo4j+s://...).")

    except Neo4jError as greska:
        # Npr. nepostojeća baza, nedostatna prava, neispravan Cypher.
        print(f"[GREŠKA] Baza je vratila pogrešku: {greska.code}")
        print(f"         {greska.message}")

    except Exception as greska:  # posljednja zaštitna mreža
        print(f"[GREŠKA] Neočekivana pogreška ({type(greska).__name__}): {greska}")

    finally:
        # ----------------------------------------------------------------------
        # Zatvaranje veze izvršava se u SVAKOM slučaju (i kod pogreške),
        # kako se ne bi ostavile "viseće" konekcije prema bazi.
        # ----------------------------------------------------------------------
        if driver is not None:
            driver.close()
            print("[INFO] Veza je zatvorena.")

    return False


# ==============================================================================
# 3. ULAZNA TOČKA PROGRAMA
# ==============================================================================
def main() -> int:
    """
    Glavna funkcija: učitava konfiguraciju, pokreće test i vraća izlazni kod.

    Returns:
        int: 0 ako je test uspješan, 1 ako nije (standardna Unix konvencija).
    """
    print("=" * 70)
    print(" TEST VEZE NA NEO4J BAZU - Faza 0")
    print("=" * 70)

    try:
        konfiguracija = ucitaj_konfiguraciju()
    except ValueError as greska:
        print(f"[GREŠKA] Konfiguracija nije ispravna: {greska}")
        print("         Kopiraj '.env.example' u '.env' i popuni vrijednosti.")
        return 1

    # Ispis konfiguracije BEZ lozinke (lozinka se nikad ne ispisuje u konzolu).
    print(f"URI      : {konfiguracija['uri']}")
    print(f"Korisnik : {konfiguracija['user']}")
    print(f"Baza     : {konfiguracija['database']}")
    print("-" * 70)

    uspjeh = testiraj_vezu(konfiguracija)

    print("-" * 70)
    if uspjeh:
        print("REZULTAT: Okolina je ispravno postavljena. Faza 0 je uspješna.")
        return 0

    print("REZULTAT: Test nije uspio. Pogledaj poruke o pogreškama iznad.")
    return 1


# Standardni Python idiom: kod se izvršava samo kad se datoteka pokrene
# direktno (python test_connection.py), a ne kad se uveze kao modul.
if __name__ == "__main__":
    sys.exit(main())
