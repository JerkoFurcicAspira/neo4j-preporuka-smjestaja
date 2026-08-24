r"""
================================================================================
 stranice/0_pocetna.py
--------------------------------------------------------------------------------
 Početna stranica aplikacije: zbirni pokazatelji o sadržaju baze i kratak
 opis arhitekture rješenja.

 Za završni rad ova stranica služi kao uvodni prikaz - pokazuje da aplikacija
 doista čita iz baze, a ne prikazuje unaprijed upisane vrijednosti.
================================================================================
"""

import streamlit as st

import baza


st.title("🏠 Sustav za preporuku smještaja")
st.caption("Aplikacija nad grafovskom bazom podataka Neo4j")

st.divider()

# ==============================================================================
# 1. ZBIRNI POKAZATELJI
# ==============================================================================
st.subheader("Sadržaj baze")

try:
    podaci = baza.statistika()
except baza.IZNIMKE_BAZE as greska:
    st.error(baza.poruka_o_gresci(greska))
    st.stop()

stupci = st.columns(5)
pokazatelji = [
    ("Korisnici", podaci.get("korisnika", 0), "čvorovi `User`"),
    ("Smještaj", podaci.get("smjestaja", 0), "čvorovi `Accommodation`"),
    ("Lokacije", podaci.get("lokacija", 0), "čvorovi `Location`"),
    ("Rezervacije", podaci.get("rezervacija", 0), "veze `BOOKED`"),
    ("Recenzije", podaci.get("recenzija", 0), "veze `REVIEWED`"),
]

for stupac, (naslov, vrijednost, opis) in zip(stupci, pokazatelji):
    with stupac:
        st.metric(naslov, vrijednost)
        st.caption(opis)

st.divider()

# ==============================================================================
# 2. OPIS RJEŠENJA
# ==============================================================================
lijevo, desno = st.columns(2)

with lijevo:
    st.subheader("Model podataka")
    st.markdown(
        """
        Model se sastoji od **tri tipa čvorova** i **tri tipa veza**:

        | Čvor | Značenje |
        |---|---|
        | `User` | korisnik aplikacije |
        | `Accommodation` | smještajna jedinica |
        | `Location` | grad ili mjesto |

        | Veza | Značenje |
        |---|---|
        | `BOOKED` | rezervacija, **sa svojstvima** |
        | `REVIEWED` | recenzija, sa svojstvima |
        | `LOCATED_IN` | pripadnost lokaciji |

        Ključna značajka modela: **veze nose podatke**. Rezervacija nije
        zaseban entitet nego svojstva veze između korisnika i smještaja.
        """
    )

with desno:
    st.subheader("Arhitektura aplikacije")
    st.markdown(
        """
        Aplikacija je podijeljena u tri sloja:

        ```
        Streamlit sučelje   (mapa "stranice")
                 ↓
        Sloj pristupa podacima   (baza.py)
                 ↓
        Neo4j grafovska baza
        ```

        Sučelja ne poznaju ni Cypher ni Neo4j driver — ona pozivaju funkcije
        sloja pristupa podacima. Sami Cypher upiti ne pišu se u Pythonu nego se
        učitavaju iz datoteka `cypher/03_preporuke.cypher` i
        `cypher/04_crud.cypher`, po imenu.

        Time postoji samo **jedan izvor istine**: upit priložen radu doslovno je
        onaj koji se izvršava.
        """
    )

st.divider()

# ==============================================================================
# 3. NAPOMENA O PROVJERI PODATAKA
# ==============================================================================
st.subheader("Gdje se provodi provjera podataka")

st.markdown(
    """
    Shema baze namjerno koristi **samo ograničenja jedinstvenosti** (`IS UNIQUE`),
    koja podržava i besplatno Community izdanje Neo4j-a. Ograničenja postojanja
    (`IS NOT NULL`) dostupna su isključivo u Enterprise izdanju.

    Posljedica te odluke: **obaveznost svojstava provodi se u aplikacijskom
    sloju**, u funkcijama `provjeri_smjestaj` i `provjeri_rezervaciju` unutar
    `baza.py`. Ista se logika vidi na djelu pri svakom unosu — pokušaj spremanja
    nepotpunog zapisa aplikacija odbija prije nego što upit uopće dođe do baze.
    """
)

with st.expander("Zašto je odabrano Community ograničenje, a ne Enterprise"):
    st.markdown(
        """
        Razvojna instanca radi u Enterprise izdanju, jer Neo4j Desktop uključuje
        Developer licencu. Ograničenja postojanja bila bi dakle dostupna.

        Ipak su namjerno izostavljena, radi **reproducibilnosti**: rješenje se
        ovako može pokrenuti na bilo kojoj Neo4j instalaciji, bez licencnih
        uvjeta. Enterprise varijanta ograničenja priložena je zasebno, u datoteci
        `cypher/01b_enterprise_constraints.cypher`, i služi kao usporedni
        materijal u pisanom dijelu rada.

        Cijena te odluke: ako se podaci unesu mimo aplikacije — primjerice
        izravnim upitom u Neo4j Browseru — baza neće spriječiti nepotpun zapis.
        """
    )
