r"""
================================================================================
 mjerenje_performansi.py
--------------------------------------------------------------------------------
 Završni rad: "Implementacija Neo4j baze podataka za aplikaciju za preporuku
              smještaja"
 Kandidat:    Jerko Furčić
 Mentor:      prof. Vujasnović
 Faza:        2 - Optimizacija upita
--------------------------------------------------------------------------------
 SVRHA SKRIPTE
 Mjeri učinak indeksa na izvršavanje upita i proizvodi brojke za poglavlje
 "Mjerenje performansi" završnog rada.

 METODOLOŠKA NAPOMENA - ZAŠTO SE SKUP PODATAKA PRIVREMENO UVEĆAVA
 Probni skup podataka namjerno je malen (10 smještaja) kako bi se rezultat
 algoritma preporuke mogao provjeriti ručno. Na tako malom skupu mjerenje
 indeksa nema smisla: planer upita nad deset čvorova jednako brzo pročita sve
 čvorove kao i indeks, pa bi izmjerena razlika bila slučajan šum, a ne dokaz.

 Zato se za potrebe mjerenja privremeno stvara 20 000 dodatnih čvorova
 smještaja. Ti čvorovi nose dodatnu oznaku ":Perf" po kojoj se nakon mjerenja
 precizno brišu, čime se baza vraća u provjereno stanje od 10 smještaja.

 ŠTO SE MJERI
 Broj pristupa bazi (db hits) - koliko je puta izvršni mehanizam morao dohvatiti
 podatak iz pohrane. Za razliku od vremena izvršavanja, db hits je determinističan
 i ne ovisi o opterećenju računala, pa je pouzdaniji pokazatelj za pisani rad.

 POKRETANJE (iz korijena projekta)
   .venv\Scripts\activate
   python Kod\mjerenje_performansi.py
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


MAPA_SKRIPTE = Path(__file__).resolve().parent

# Broj privremenih čvorova za mjerenje.
BROJ_PROBNIH_CVOROVA = 20_000

# Upiti koji se mjere. Svaki par (naziv indeksa, definicija) omogućuje
# uklanjanje i ponovno stvaranje indeksa između dvaju mjerenja.
MJERENJA = [
    {
        "naziv": "Filtar po cijeni",
        "upit": "MATCH (a:Accommodation) WHERE a.pricePerNight <= 100 "
                "RETURN count(a) AS broj",
        "indeks": "accommodation_price",
        "definicija": "CREATE INDEX accommodation_price IF NOT EXISTS "
                      "FOR (a:Accommodation) ON (a.pricePerNight)",
    },
    {
        "naziv": "Filtar po tipu",
        "upit": "MATCH (a:Accommodation) WHERE a.type = 'apartman' "
                "RETURN count(a) AS broj",
        "indeks": "accommodation_type",
        "definicija": "CREATE INDEX accommodation_type IF NOT EXISTS "
                      "FOR (a:Accommodation) ON (a.type)",
    },
    {
        "naziv": "Filtar po kapacitetu",
        "upit": "MATCH (a:Accommodation) WHERE a.capacity >= 4 "
                "RETURN count(a) AS broj",
        "indeks": "accommodation_capacity",
        "definicija": "CREATE INDEX accommodation_capacity IF NOT EXISTS "
                      "FOR (a:Accommodation) ON (a.capacity)",
    },
    {
        "naziv": "Složeni filtar (tip + cijena)",
        "upit": "MATCH (a:Accommodation) "
                "WHERE a.type = 'apartman' AND a.pricePerNight <= 100 "
                "RETURN count(a) AS broj",
        "indeks": "accommodation_type_price",
        "definicija": "CREATE INDEX accommodation_type_price IF NOT EXISTS "
                      "FOR (a:Accommodation) ON (a.type, a.pricePerNight)",
    },
]


# ==============================================================================
# 1. ČITANJE PLANA IZVRŠAVANJA
# ==============================================================================
def zbroji_db_hits(plan: dict) -> int:
    """
    Rekurzivno zbraja db hits kroz cijelo stablo plana izvršavanja.

    PROFILE vraća stablo operatora; ukupan trošak upita je zbroj po svim
    operatorima, a ne samo vrijednost u korijenu stabla.
    """
    ukupno = plan.get("args", {}).get("DbHits", 0) or plan.get("dbHits", 0) or 0
    for dijete in plan.get("children", []) or []:
        ukupno += zbroji_db_hits(dijete)
    return ukupno


def pronadi_operatore(plan: dict, operatori: list[str] | None = None) -> list[str]:
    """Skuplja nazive svih operatora u planu izvršavanja."""
    if operatori is None:
        operatori = []
    naziv = plan.get("operatorType") or plan.get("operator_type")
    if naziv:
        operatori.append(naziv)
    for dijete in plan.get("children", []) or []:
        pronadi_operatore(dijete, operatori)
    return operatori


def profiliraj(sesija, upit: str) -> tuple[int, list[str]]:
    """
    Pokreće upit s PROFILE i vraća (ukupan broj db hits, popis operatora).
    """
    sazetak = sesija.run("PROFILE " + upit).consume()
    plan = sazetak.profile or {}
    return (zbroji_db_hits(plan), pronadi_operatore(plan))


# ==============================================================================
# 2. PRIPREMA I ČIŠĆENJE PROBNOG SKUPA
# ==============================================================================
def stvori_probne_cvorove(sesija, broj: int) -> None:
    """
    Stvara zadani broj privremenih čvorova smještaja s oznakom :Perf.

    Vrijednosti svojstava namjerno su raspršene kako filtri ne bi pogađali
    ili sve ili nijedan čvor, što bi izobličilo mjerenje.
    """
    print(f"    Stvaranje {broj:,} privremenih čvorova...".replace(",", "."))
    sesija.run(
        """
        UNWIND range(1, $broj) AS i
        CREATE (a:Accommodation:Perf {
            accId:         'perf' + toString(i),
            name:          'Probni smjestaj ' + toString(i),
            type:          ['apartman', 'soba', 'hotel', 'kuca', 'hostel'][i % 5],
            pricePerNight: toFloat(20 + (i % 300)),
            capacity:      1 + (i % 8),
            createdAt:     date('2024-01-01')
        })
        """,
        broj=broj,
    )


def obrisi_probne_cvorove(sesija) -> int:
    """Briše sve privremene čvorove i vraća broj obrisanih."""
    zapis = sesija.run(
        "MATCH (a:Perf) DETACH DELETE a RETURN count(a) AS broj"
    ).single()
    return zapis["broj"] if zapis else 0


# ==============================================================================
# 3. MJERENJE
# ==============================================================================
def izmjeri(sesija) -> list[dict]:
    """
    Za svaki upit mjeri db hits s indeksom i bez njega.

    Postupak po upitu:
      1. mjerenje s postojećim indeksom,
      2. uklanjanje indeksa,
      3. mjerenje bez indeksa,
      4. ponovno stvaranje indeksa.
    """
    rezultati = []

    for mjerenje in MJERENJA:
        naziv = mjerenje["naziv"]
        print(f"\n    >>> {naziv}")

        # --- 1. S indeksom ----------------------------------------------------
        hits_s_indeksom, operatori_s = profiliraj(sesija, mjerenje["upit"])
        print(f"        s indeksom  : {hits_s_indeksom:>9,} db hits".replace(",", "."))

        # --- 2. Uklanjanje indeksa --------------------------------------------
        sesija.run(f"DROP INDEX {mjerenje['indeks']} IF EXISTS")

        # --- 3. Bez indeksa ---------------------------------------------------
        hits_bez_indeksa, operatori_bez = profiliraj(sesija, mjerenje["upit"])
        print(f"        bez indeksa : {hits_bez_indeksa:>9,} db hits".replace(",", "."))

        # --- 4. Vraćanje indeksa ----------------------------------------------
        sesija.run(mjerenje["definicija"])

        ubrzanje = (
            hits_bez_indeksa / hits_s_indeksom if hits_s_indeksom else float("inf")
        )

        rezultati.append({
            "naziv": naziv,
            "hits_s": hits_s_indeksom,
            "hits_bez": hits_bez_indeksa,
            "ubrzanje": ubrzanje,
            # Operator koji dohvaća čvorove iz pohrane. Bilježi se u oba slučaja
            # jer uklanjanje indeksa ne mora nužno dovesti do potpunog prolaska
            # kroz sve čvorove: kod složenog filtra planer se nakon uklanjanja
            # složenog indeksa vraća na jednostavni indeks po tipu, pa je
            # usporedba tada "složeni indeks nasuprot jednostavnom", a ne
            # "indeks nasuprot nikakvom indeksu". To je nalaz koji treba
            # prikazati, a ne sakriti.
            "operator_s": next(
                (o for o in operatori_s if "Scan" in o or "Index" in o or "Seek" in o),
                "—",
            ),
            "operator_bez": next(
                (o for o in operatori_bez if "Scan" in o or "Index" in o or "Seek" in o),
                "—",
            ),
        })

    return rezultati


def ispisi_tablicu(rezultati: list[dict], broj_cvorova: int) -> None:
    """Ispisuje završnu usporednu tablicu, spremnu za prijenos u rad."""
    print("\n" + "=" * 78)
    print(f" REZULTATI - skup od {broj_cvorova:,} čvorova".replace(",", "."))
    print("=" * 78)

    print(f"\n  {'Upit':<30} {'bez indeksa':>12} {'s indeksom':>12} {'omjer':>10}")
    print("  " + "-" * 66)
    for r in rezultati:
        omjer = f"{r['ubrzanje']:.1f}x" if r["ubrzanje"] != float("inf") else "—"
        print(
            f"  {r['naziv']:<30} "
            f"{r['hits_bez']:>12,} ".replace(",", ".")
            + f"{r['hits_s']:>12,} ".replace(",", ".")
            + f"{omjer:>10}"
        )

    print(f"\n  {'Upit':<30} {'operator bez indeksa':<26} {'operator s indeksom'}")
    print("  " + "-" * 76)
    for r in rezultati:
        print(f"  {r['naziv']:<30} {r['operator_bez']:<26} {r['operator_s']}")


# ==============================================================================
# 4. ULAZNA TOČKA PROGRAMA
# ==============================================================================
def main() -> int:
    print("=" * 78)
    print(" MJERENJE PERFORMANSI - Faza 2")
    print("=" * 78)

    load_dotenv(MAPA_SKRIPTE / ".env")
    uri = os.getenv("NEO4J_URI")
    korisnik = os.getenv("NEO4J_USERNAME")
    lozinka = os.getenv("NEO4J_PASSWORD")
    baza = os.getenv("NEO4J_DATABASE", "neo4j")

    if not all((uri, korisnik, lozinka)):
        print("[GREŠKA] Nedostaju kredencijali u Kod/.env")
        return 1

    driver = None
    try:
        driver = GraphDatabase.driver(uri, auth=(korisnik, lozinka))
        driver.verify_connectivity()

        with driver.session(database=baza) as sesija:
            # ------------------------------------------------------------------
            # A) Mjerenje na stvarnom (malom) skupu podataka
            # ------------------------------------------------------------------
            print("\n--- A) Stvarni probni skup (10 smještaja) ---")
            mali_rezultati = izmjeri(sesija)

            # ------------------------------------------------------------------
            # B) Mjerenje na privremeno uvećanom skupu
            # ------------------------------------------------------------------
            print(f"\n--- B) Uvećani skup ({BROJ_PROBNIH_CVOROVA:,} dodatnih čvorova) ---"
                  .replace(",", "."))
            stvori_probne_cvorove(sesija, BROJ_PROBNIH_CVOROVA)
            veliki_rezultati = izmjeri(sesija)

            # ------------------------------------------------------------------
            # C) Čišćenje i provjera povratka u polazno stanje
            # ------------------------------------------------------------------
            print("\n--- C) Čišćenje ---")
            obrisano = obrisi_probne_cvorove(sesija)
            print(f"    Obrisano privremenih čvorova: {obrisano:,}".replace(",", "."))

            preostalo = sesija.run(
                "MATCH (a:Accommodation) RETURN count(a) AS broj"
            ).single()["broj"]
            zaostali_perf = sesija.run(
                "MATCH (a:Perf) RETURN count(a) AS broj"
            ).single()["broj"]

            print(f"    Preostalo smještaja: {preostalo} (očekivano 10)")
            print(f"    Zaostalih :Perf čvorova: {zaostali_perf} (očekivano 0)")

            stanje_ok = (preostalo == 10 and zaostali_perf == 0)

        # ----------------------------------------------------------------------
        # Ispis rezultata
        # ----------------------------------------------------------------------
        ispisi_tablicu(mali_rezultati, 10)
        ispisi_tablicu(veliki_rezultati, BROJ_PROBNIH_CVOROVA + 10)

        print("\n" + "-" * 78)
        if stanje_ok:
            print("REZULTAT: Mjerenje dovršeno. Baza je vraćena u polazno stanje.")
            return 0

        print("REZULTAT: Mjerenje dovršeno, ALI baza nije u polaznom stanju!")
        print("          Ponovno pokreni: python Kod\\setup_baza.py")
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
