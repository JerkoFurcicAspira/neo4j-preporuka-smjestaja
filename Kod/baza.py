r"""
================================================================================
 baza.py
--------------------------------------------------------------------------------
 Završni rad: "Implementacija Neo4j baze podataka za aplikaciju za preporuku
              smještaja"
 Kandidat:    Jerko Furčić
 Mentor:      prof. Vujasnović
 Faza:        3 - Razvoj aplikacije
--------------------------------------------------------------------------------
 SLOJ PRISTUPA PODACIMA

 Sva komunikacija aplikacije s bazom prolazi kroz ovaj modul. Sučelja
 (datoteke u mapi "stranice") ne poznaju ni Cypher ni Neo4j driver - ona pozivaju
 funkcije definirane ovdje. Time je aplikacija podijeljena u tri sloja:

     Streamlit sučelje  ->  baza.py  ->  Neo4j

 Prednost takve podjele: upit se mijenja na jednom mjestu, a promjena se odražava
 na sva sučelja koja ga koriste.

 DVA NAČELA KOJA OVAJ MODUL PROVODI

 1. UPITI SE NE PIŠU U PYTHONU.
    Cypher upiti učitavaju se iz datoteka u mapi "cypher", po imenu navedenom u
    oznaci "// @upit:". Ono što je priloženo radu doslovno je ono što se izvršava.

 2. OBAVEZNOST SVOJSTAVA PROVODI SE OVDJE.
    Prema projektnoj odluci (v. Dnevnik_rada.md, 23. 08. 2026.) shema baze
    namjerno koristi samo ograničenja jedinstvenosti, koja podržava i Community
    izdanje Neo4j-a. Obaveznost svojstava i poslovna pravila zato su odgovornost
    aplikacijskog sloja i nalaze se u funkcijama "provjeri_*".
================================================================================
"""

# --- Standardna biblioteka ----------------------------------------------------
import os
import re
from datetime import date
from pathlib import Path

# --- Vanjske biblioteke -------------------------------------------------------
import streamlit as st
from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import ConstraintError, Neo4jError, ServiceUnavailable
from neo4j.time import Date as Neo4jDate, DateTime as Neo4jDateTime


MAPA_SKRIPTE = Path(__file__).resolve().parent
MAPA_CYPHER = MAPA_SKRIPTE / "cypher"

# Datoteke iz kojih se učitavaju imenovani upiti.
DATOTEKE_UPITA = ("03_preporuke.cypher", "04_crud.cypher")


# ==============================================================================
# ŠIFRARNICI
# Vrijednosti su preuzete iz Model_podataka.md, odjeljci 2.2, 3.1.
# ==============================================================================
TIPOVI_SMJESTAJA = ["apartman", "soba", "hotel", "kuca", "hostel"]
SADRZAJI = ["wifi", "parking", "bazen", "klima", "ljubimci"]
STATUSI_REZERVACIJE = ["potvrdeno", "otkazano", "zavrseno"]


# ==============================================================================
# 1. VEZA NA BAZU
# ==============================================================================
@st.cache_resource(show_spinner=False)
def dohvati_driver():
    """
    Vraća Neo4j driver, stvoren samo jednom za cijeli život aplikacije.

    Driver je "teški" objekt koji održava skup otvorenih veza (connection
    pooling). Stvaranje novog drivera pri svakom osvježavanju stranice bilo bi
    ozbiljna pogreška - Streamlit ponovno izvršava skriptu pri svakoj interakciji
    korisnika, pa bi se veze gomilale dok se baza ne zaguši.

    Dekorator @st.cache_resource rješava upravo to: objekt se stvara jednom i
    dijeli između svih ponovnih izvršavanja.
    """
    load_dotenv(MAPA_SKRIPTE / ".env")

    uri = os.getenv("NEO4J_URI")
    korisnik = os.getenv("NEO4J_USERNAME")
    lozinka = os.getenv("NEO4J_PASSWORD")

    if not all((uri, korisnik, lozinka)):
        raise RuntimeError(
            "Nedostaju kredencijali. Provjeri datoteku Kod/.env "
            "(NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD)."
        )

    driver = GraphDatabase.driver(uri, auth=(korisnik, lozinka))
    driver.verify_connectivity()
    return driver


def naziv_baze() -> str:
    """Vraća naziv baze iz konfiguracije."""
    load_dotenv(MAPA_SKRIPTE / ".env")
    return os.getenv("NEO4J_DATABASE", "neo4j")


# ==============================================================================
# 2. UČITAVANJE IMENOVANIH UPITA
# ==============================================================================
def _ukloni_komentare(tekst: str) -> str:
    """
    Uklanja Cypher komentare (// do kraja retka), ne dirajući znakove "//"
    unutar tekstualnih literala.
    """
    rezultat = []
    u_navodnicima = None
    i = 0
    duljina = len(tekst)

    while i < duljina:
        znak = tekst[i]

        if u_navodnicima:
            rezultat.append(znak)
            if znak == "\\" and i + 1 < duljina:
                rezultat.append(tekst[i + 1])
                i += 2
                continue
            if znak == u_navodnicima:
                u_navodnicima = None
            i += 1
            continue

        if znak in ("'", '"'):
            u_navodnicima = znak
            rezultat.append(znak)
            i += 1
            continue

        if znak == "/" and i + 1 < duljina and tekst[i + 1] == "/":
            while i < duljina and tekst[i] != "\n":
                i += 1
            continue

        rezultat.append(znak)
        i += 1

    return "".join(rezultat)


@st.cache_data(show_spinner=False)
def ucitaj_upite() -> dict[str, str]:
    """
    Učitava sve imenovane upite iz .cypher datoteka.

    Upit počinje retkom oblika "// @upit: naziv" i traje do znaka ';'.

    Returns:
        dict[str, str]: {naziv_upita: tekst_upita}
    """
    upiti: dict[str, str] = {}

    for naziv_datoteke in DATOTEKE_UPITA:
        putanja = MAPA_CYPHER / naziv_datoteke
        if not putanja.exists():
            raise FileNotFoundError(f"Nedostaje datoteka s upitima: {putanja}")

        tekst = putanja.read_text(encoding="utf-8")

        # Oznaka se prepoznaje samo na POČETKU retka. Bez tog uvjeta razlomio bi
        # se i sam tekst zaglavlja, u kojem se oznaka spominje unutar navodnika.
        odsjecci = re.split(r"(?m)^[ \t]*//[ \t]*@upit:", tekst)

        # Prvi odsječak je zaglavlje datoteke, prije prve oznake - preskače se.
        for odsjecak in odsjecci[1:]:
            prijelom = odsjecak.find("\n")
            naziv = odsjecak[:prijelom].strip()
            tijelo = _ukloni_komentare(odsjecak[prijelom + 1:])

            # Upit traje do prvog znaka ';'.
            kraj = tijelo.find(";")
            if kraj != -1:
                tijelo = tijelo[:kraj]

            upiti[naziv] = tijelo.strip()

    return upiti


def dohvati_upit(naziv: str) -> str:
    """Vraća tekst upita po imenu."""
    upiti = ucitaj_upite()
    if naziv not in upiti:
        raise KeyError(
            f"Upit '{naziv}' ne postoji. Dostupni: {', '.join(sorted(upiti))}"
        )
    return upiti[naziv]


# ==============================================================================
# 3. IZVRŠAVANJE UPITA
# ==============================================================================
def _pretvori(vrijednost):
    """
    Pretvara Neo4j vremenske tipove u Python tipove.

    Driver vraća vlastite tipove (neo4j.time.Date), koje Streamlit i pandas ne
    prikazuju čitljivo, pa se pretvaraju u standardne Python tipove.
    """
    if isinstance(vrijednost, (Neo4jDate, Neo4jDateTime)):
        return vrijednost.to_native()
    if isinstance(vrijednost, list):
        return [_pretvori(stavka) for stavka in vrijednost]
    return vrijednost


def citaj(naziv_upita: str, **parametri) -> list[dict]:
    """
    Izvršava upit koji čita podatke i vraća rezultat kao popis rječnika.

    Args:
        naziv_upita (str): naziv iz oznake "// @upit:".
        **parametri: parametri upita.

    Returns:
        list[dict]: redci rezultata.
    """
    driver = dohvati_driver()
    with driver.session(database=naziv_baze()) as sesija:
        rezultat = sesija.run(dohvati_upit(naziv_upita), **parametri)
        return [
            {kljuc: _pretvori(vrijednost) for kljuc, vrijednost in zapis.data().items()}
            for zapis in rezultat
        ]


def pisi(naziv_upita: str, **parametri) -> dict:
    """
    Izvršava upit koji mijenja podatke i vraća sažetak promjena.

    Returns:
        dict: broj stvorenih/obrisanih čvorova i veza te postavljenih svojstava.
    """
    driver = dohvati_driver()
    with driver.session(database=naziv_baze()) as sesija:
        sazetak = sesija.run(dohvati_upit(naziv_upita), **parametri).consume()
        brojac = sazetak.counters
        return {
            "cvorovi_stvoreni": brojac.nodes_created,
            "cvorovi_obrisani": brojac.nodes_deleted,
            "veze_stvorene": brojac.relationships_created,
            "veze_obrisane": brojac.relationships_deleted,
            "svojstva": brojac.properties_set,
        }


# ==============================================================================
# 4. PROVJERA PODATAKA (obaveznost svojstava i poslovna pravila)
#
#    Ove funkcije nadomještaju ograničenja postojanja (IS NOT NULL), koja su
#    dostupna samo u Enterprise izdanju. Prema projektnoj odluci shema se drži
#    Community podskupa, pa provjera pripada aplikaciji.
# ==============================================================================
def provjeri_smjestaj(naziv, tip, cijena, kapacitet, lokacija_id) -> list[str]:
    """Provjerava obavezna svojstva smještaja. Vraća popis poruka o pogreškama."""
    greske = []

    if not naziv or not naziv.strip():
        greske.append("Naziv smještaja je obavezan.")
    if not tip:
        greske.append("Tip smještaja je obavezan.")
    elif tip not in TIPOVI_SMJESTAJA:
        greske.append(f"Tip mora biti jedan od: {', '.join(TIPOVI_SMJESTAJA)}.")
    if cijena is None or cijena <= 0:
        greske.append("Cijena po noćenju mora biti veća od nule.")
    if kapacitet is None or kapacitet < 1:
        greske.append("Kapacitet mora biti najmanje 1 osoba.")
    if not lokacija_id:
        greske.append("Lokacija je obavezna.")

    return greske


def provjeri_rezervaciju(
    korisnik_id, smjestaj_id, dolazak, odlazak, gosti, status, kapacitet=None
) -> list[str]:
    """
    Provjerava obavezna svojstva rezervacije i poslovna pravila.

    Uz obaveznost, ovdje se provodi i pravilo koje baza uopće ne bi mogla
    izraziti ni u Enterprise izdanju: broj gostiju ne smije prijeći kapacitet
    smještaja. To je primjer pravila koje nužno pripada aplikacijskom sloju.
    """
    greske = []

    if not korisnik_id:
        greske.append("Korisnik je obavezan.")
    if not smjestaj_id:
        greske.append("Smještaj je obavezan.")
    if dolazak is None or odlazak is None:
        greske.append("Datumi prijave i odjave su obavezni.")
    elif odlazak <= dolazak:
        greske.append("Datum odjave mora biti nakon datuma prijave.")
    if gosti is None or gosti < 1:
        greske.append("Broj gostiju mora biti najmanje 1.")
    elif kapacitet is not None and gosti > kapacitet:
        greske.append(
            f"Broj gostiju ({gosti}) premašuje kapacitet smještaja ({kapacitet})."
        )
    if status not in STATUSI_REZERVACIJE:
        greske.append(f"Status mora biti jedan od: {', '.join(STATUSI_REZERVACIJE)}.")

    return greske


def broj_noci(dolazak: date, odlazak: date) -> int:
    """Računa broj noćenja između dvaju datuma."""
    if not dolazak or not odlazak or odlazak <= dolazak:
        return 0
    return (odlazak - dolazak).days


# ==============================================================================
# 5. SMJEŠTAJ - CRUD SUČELJE 1
# ==============================================================================
def smjestaj_popis() -> list[dict]:
    return citaj("smjestaj_popis")


def smjestaj_jedan(acc_id: str) -> dict | None:
    zapisi = citaj("smjestaj_jedan", accId=acc_id)
    return zapisi[0] if zapisi else None


def smjestaj_sljedeci_id() -> str:
    zapisi = citaj("smjestaj_sljedeci_id")
    return zapisi[0]["prijedlog"] if zapisi else "a001"


def smjestaj_stvori(acc_id, naziv, tip, cijena, kapacitet, sadrzaj, opis, lokacija_id):
    return pisi(
        "smjestaj_stvori",
        accId=acc_id,
        naziv=naziv.strip(),
        tip=tip,
        cijena=float(cijena),
        kapacitet=int(kapacitet),
        sadrzaj=sadrzaj or [],
        opis=(opis or "").strip(),
        lokacijaId=lokacija_id,
    )


def smjestaj_azuriraj(acc_id, naziv, tip, cijena, kapacitet, sadrzaj, opis, lokacija_id):
    return pisi(
        "smjestaj_azuriraj",
        accId=acc_id,
        naziv=naziv.strip(),
        tip=tip,
        cijena=float(cijena),
        kapacitet=int(kapacitet),
        sadrzaj=sadrzaj or [],
        opis=(opis or "").strip(),
        lokacijaId=lokacija_id,
    )


def smjestaj_ovisnosti(acc_id: str) -> dict:
    """Vraća broj rezervacija i recenzija koje vise o smještaju."""
    zapisi = citaj("smjestaj_ovisnosti", accId=acc_id)
    return zapisi[0] if zapisi else {"rezervacija": 0, "recenzija": 0}


def smjestaj_obrisi(acc_id: str) -> dict:
    return pisi("smjestaj_obrisi", accId=acc_id)


# ==============================================================================
# 6. KORISNICI I REZERVACIJE - CRUD SUČELJE 2
# ==============================================================================
def korisnici_popis() -> list[dict]:
    return citaj("korisnici_popis")


def rezervacije_korisnika(user_id: str) -> list[dict]:
    return citaj("rezervacije_korisnika", userId=user_id)


def rezervacija_jedna(booking_id: str) -> dict | None:
    zapisi = citaj("rezervacija_jedna", bookingId=booking_id)
    return zapisi[0] if zapisi else None


def rezervacija_sljedeci_id() -> str:
    zapisi = citaj("rezervacija_sljedeci_id")
    return zapisi[0]["prijedlog"] if zapisi else "b001"


def rezervacija_stvori(
    booking_id, user_id, acc_id, dolazak, odlazak, gosti, cijena, status
):
    return pisi(
        "rezervacija_stvori",
        bookingId=booking_id,
        userId=user_id,
        accId=acc_id,
        dolazak=dolazak.isoformat(),
        odlazak=odlazak.isoformat(),
        noci=broj_noci(dolazak, odlazak),
        gosti=int(gosti),
        cijena=float(cijena),
        status=status,
    )


def rezervacija_azuriraj(booking_id, dolazak, odlazak, gosti, cijena, status):
    return pisi(
        "rezervacija_azuriraj",
        bookingId=booking_id,
        dolazak=dolazak.isoformat(),
        odlazak=odlazak.isoformat(),
        noci=broj_noci(dolazak, odlazak),
        gosti=int(gosti),
        cijena=float(cijena),
        status=status,
    )


def rezervacija_obrisi(booking_id: str) -> dict:
    return pisi("rezervacija_obrisi", bookingId=booking_id)


# ==============================================================================
# 7. PRETRAGA
# ==============================================================================
def pretraga_filtri(grad=None, max_cijena=None, min_kapacitet=None, tip=None):
    """Pretraga po strukturiranim filtrima (Upit 6 iz 03_preporuke.cypher)."""
    return citaj(
        "pretraga_filtri",
        grad=grad,
        maxCijena=float(max_cijena) if max_cijena is not None else None,
        minKapacitet=int(min_kapacitet) if min_kapacitet is not None else None,
        tip=tip,
    )


def pripremi_pojam(pojam: str) -> str | None:
    """
    Priprema korisnikov unos za full-text pretragu.

    ZAŠTO JE OVO POTREBNO
    Full-text indeks koristi Luceneov zadani analizator, koji nema podršku za
    hrvatsku morfologiju. Zbog toga upit "bazen" NE pronalazi opis u kojem piše
    "bazenom", jer su to za analizator dva različita pojma. U jeziku s bogatom
    sklonidbom to bi pretragu učinilo gotovo neupotrebljivom.

    Rješenje: svakoj se riječi dodaje znak '*', čime upit postaje pretraga po
    prefiksu — "bazen*" pronalazi i "bazen" i "bazenom" i "bazenima".

    Usput se ulaz i čisti: zadržavaju se samo slova i brojke, pa posebni znakovi
    Luceneove sintakse (npr. nezatvorena zagrada) ne mogu srušiti upit.

    Returns:
        str | None: pripremljen upit ili None ako unos nema nijedne riječi.
    """
    rijeci = re.findall(r"\w+", pojam or "", flags=re.UNICODE)
    if not rijeci:
        return None
    return " ".join(f"{rijec}*" for rijec in rijeci)


def pretraga_fulltext(pojam: str) -> list[dict]:
    """Pretraga slobodnog teksta kroz full-text indeks."""
    pripremljen = pripremi_pojam(pojam)
    if pripremljen is None:
        return []
    return citaj("pretraga_fulltext", pojam=pripremljen)


# ==============================================================================
# 8. PREPORUKE
# ==============================================================================
def preporuke_osnovno(user_id: str) -> list[dict]:
    return citaj("preporuke_osnovno", userId=user_id)


def preporuke_tezinski(user_id: str) -> list[dict]:
    return citaj("preporuke_tezinski", userId=user_id)


def slicnost_jaccard(user_id: str) -> list[dict]:
    return citaj("slicnost_jaccard", userId=user_id)


def hladni_start(grad=None) -> list[dict]:
    return citaj("hladni_start", grad=grad)


def obrazlozenje(user_id: str, preporuka_id: str) -> list[dict]:
    return citaj("obrazlozenje", userId=user_id, preporukaId=preporuka_id)


# ==============================================================================
# 9. POMOĆNI UPITI
# ==============================================================================
def lokacije_popis() -> list[dict]:
    return citaj("lokacije_popis")


def gradovi_popis() -> list[str]:
    return [zapis["grad"] for zapis in citaj("gradovi_popis")]


def statistika() -> dict:
    zapisi = citaj("statistika")
    return zapisi[0] if zapisi else {}


def osvjezi_avg_rating() -> dict:
    return pisi("osvjezi_avg_rating")


# ==============================================================================
# 10. IZNIMKE ZA SUČELJE
# ==============================================================================
# Sučelja hvataju ove iznimke i prevode ih u razumljive poruke korisniku,
# umjesto da Streamlit prikaže tehnički ispis pogreške.
IZNIMKE_BAZE = (ConstraintError, Neo4jError, ServiceUnavailable)


def poruka_o_gresci(greska: Exception) -> str:
    """Prevodi iznimku driver-a u poruku razumljivu korisniku."""
    if isinstance(greska, ConstraintError):
        return (
            "Zapis s tim identifikatorom već postoji. "
            "Ograničenje jedinstvenosti u bazi spriječilo je dvostruki unos."
        )
    if isinstance(greska, ServiceUnavailable):
        return (
            "Baza nije dostupna. Provjeri je li instanca pokrenuta "
            "u Neo4j Desktopu."
        )
    if isinstance(greska, Neo4jError):
        return f"Baza je vratila pogrešku ({greska.code})."
    return f"Neočekivana pogreška: {greska}"
