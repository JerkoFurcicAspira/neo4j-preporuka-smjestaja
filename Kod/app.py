r"""
================================================================================
 app.py
--------------------------------------------------------------------------------
 Završni rad: "Implementacija Neo4j baze podataka za aplikaciju za preporuku
              smještaja"
 Kandidat:    Jerko Furčić
 Mentor:      prof. Vujasnović
 Faza:        3 - Razvoj aplikacije
--------------------------------------------------------------------------------
 ULAZNA TOČKA APLIKACIJE

 Ova datoteka ne sadrži poslovnu logiku. Njezina je jedina zadaća postaviti
 zajedničke postavke stranice i složiti navigaciju između četiriju sučelja,
 od kojih je svako u vlastitoj datoteci u mapi "stranice".

 Podjela na četiri datoteke nije slučajna - svako sučelje odgovara jednom
 potpoglavlju završnog rada:

     stranice/1_smjestaj.py     -> poglavlje 4.2  CRUD sučelje 1
     stranice/2_rezervacije.py  -> poglavlje 4.3  CRUD sučelje 2
     stranice/3_pretraga.py     -> poglavlje 4.4  sučelje za pretraživanje
     stranice/4_preporuke.py    -> poglavlje 4.5  sučelje za preporuke

 POKRETANJE (iz korijena projekta)
   .venv\Scripts\activate
   streamlit run Kod\app.py

 Aplikacija se otvara u pregledniku na adresi http://localhost:8501
 Zaustavlja se s Ctrl+C u terminalu.
================================================================================
"""

import streamlit as st

import baza


# ==============================================================================
# 1. ZAJEDNIČKE POSTAVKE STRANICE
#    Moraju se izvršiti prije bilo kakvog ispisa na ekran.
# ==============================================================================
st.set_page_config(
    page_title="Preporuka smještaja — Neo4j",
    page_icon="🏠",
    layout="wide",
)


# ==============================================================================
# 2. PROVJERA VEZE NA BAZU
#    Ako baza nije dostupna, aplikacija odmah javlja jasnu poruku umjesto da
#    korisnik naiđe na tehničku pogrešku tek pri prvoj interakciji.
# ==============================================================================
def provjeri_vezu() -> bool:
    try:
        baza.dohvati_driver()
        return True
    except Exception as greska:
        st.error("### Baza nije dostupna")
        st.write(baza.poruka_o_gresci(greska))
        st.info(
            "**Što učiniti:**\n\n"
            "1. Otvori Neo4j Desktop\n"
            "2. Pokreni instancu `ZavrsniRad` (gumb **Start**)\n"
            "3. Pričekaj status **RUNNING**\n"
            "4. Osvježi ovu stranicu"
        )
        return False


# ==============================================================================
# 3. NAVIGACIJA
# ==============================================================================
if provjeri_vezu():
    navigacija = st.navigation(
        {
            "Pregled": [
                st.Page("stranice/0_pocetna.py", title="Početna", icon="🏠"),
            ],
            "Administracija": [
                st.Page("stranice/1_smjestaj.py", title="Smještaj", icon="🏨"),
                st.Page("stranice/2_rezervacije.py", title="Rezervacije", icon="📅"),
            ],
            "Korisničko sučelje": [
                st.Page("stranice/3_pretraga.py", title="Pretraga", icon="🔍"),
                st.Page("stranice/4_preporuke.py", title="Preporuke", icon="⭐"),
            ],
        }
    )

    # Zajedničko podnožje bočne trake, vidljivo na svakoj stranici.
    with st.sidebar:
        st.divider()
        st.caption(
            "**Završni rad**  \n"
            "Implementacija Neo4j baze podataka  \n"
            "za aplikaciju za preporuku smještaja  \n\n"
            "Jerko Furčić"
        )

    navigacija.run()
