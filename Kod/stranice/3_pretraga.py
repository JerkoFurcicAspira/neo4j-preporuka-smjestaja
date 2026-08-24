r"""
================================================================================
 stranice/3_pretraga.py
--------------------------------------------------------------------------------
 SUČELJE ZA PRETRAŽIVANJE                         (poglavlje 4.4 završnog rada)

 Sučelje pokazuje DVA različita načina pretraživanja iste baze:

   1. STRUKTURIRANO FILTRIRANJE - traži po točnim vrijednostima i rasponima
      (grad, cijena, kapacitet, tip). Koristi obične indekse nad svojstvima.

   2. PRETRAGA SLOBODNOG TEKSTA - traži ključne riječi u nazivu i opisu.
      Koristi full-text indeks i vraća ocjenu relevantnosti (score).

 Razlika među njima nije kozmetička: prvi način odgovara na pitanje "koji
 smještaj zadovoljava zadane uvjete", a drugi na pitanje "koji smještaj najbolje
 odgovara ovom opisu". Zato full-text rezultat ima ocjenu relevantnosti, a
 filtrirani nema.
================================================================================
"""

import streamlit as st

import baza


st.title("🔍 Pretraga smještaja")
st.caption("Strukturirano filtriranje i pretraga slobodnog teksta")


# ==============================================================================
# UČITAVANJE ZAJEDNIČKIH PODATAKA
# ==============================================================================
try:
    gradovi = baza.gradovi_popis()
except baza.IZNIMKE_BAZE as greska:
    st.error(baza.poruka_o_gresci(greska))
    st.stop()


# Zajednička konfiguracija stupaca za prikaz rezultata.
STUPCI_REZULTATA = {
    "id": st.column_config.TextColumn("ID", width="small"),
    "naziv": st.column_config.TextColumn("Naziv", width="medium"),
    "tip": st.column_config.TextColumn("Tip", width="small"),
    "grad": st.column_config.TextColumn("Grad", width="small"),
    "cijena": st.column_config.NumberColumn("Cijena/noć", format="%.2f €"),
    "kapacitet": st.column_config.NumberColumn("Osoba", width="small"),
    "ocjena": st.column_config.NumberColumn("Ocjena", format="%.2f"),
    "sadrzaj": st.column_config.ListColumn("Sadržaj"),
    "relevantnost": st.column_config.NumberColumn("Relevantnost", format="%.3f"),
    "opis": st.column_config.TextColumn("Opis", width="large"),
}


kartica_filtri, kartica_tekst = st.tabs(
    ["🎛️ Filtriranje po parametrima", "📝 Pretraga po ključnim riječima"]
)


# ------------------------------------------------------------------------------
# 1. STRUKTURIRANO FILTRIRANJE
# ------------------------------------------------------------------------------
with kartica_filtri:
    st.subheader("Filtriranje po parametrima")

    stupac1, stupac2, stupac3, stupac4 = st.columns(4)

    with stupac1:
        filtar_grad = st.selectbox("Grad", options=["(svi)"] + gradovi)
    with stupac2:
        filtar_tip = st.selectbox("Tip", options=["(svi)"] + baza.TIPOVI_SMJESTAJA)
    with stupac3:
        filtar_cijena = st.slider(
            "Najviša cijena po noćenju (€)",
            min_value=0,
            max_value=300,
            value=300,
            step=10,
        )
    with stupac4:
        filtar_kapacitet = st.number_input(
            "Najmanji kapacitet (osoba)", min_value=1, max_value=20, value=1, step=1
        )

    # Vrijednost "(svi)" pretvara se u None, što u Cypher upitu znači
    # "ne primjenjuj ovaj filtar" — v. uvjet ($grad IS NULL OR ...).
    try:
        rezultati = baza.pretraga_filtri(
            grad=None if filtar_grad == "(svi)" else filtar_grad,
            max_cijena=filtar_cijena,
            min_kapacitet=filtar_kapacitet,
            tip=None if filtar_tip == "(svi)" else filtar_tip,
        )
    except baza.IZNIMKE_BAZE as greska:
        st.error(baza.poruka_o_gresci(greska))
        rezultati = []

    st.write(f"Pronađeno: **{len(rezultati)}** smještaja")

    if rezultati:
        st.dataframe(
            rezultati,
            width="stretch",
            hide_index=True,
            column_config=STUPCI_REZULTATA,
        )
    else:
        st.info("Nijedan smještaj ne zadovoljava zadane uvjete.")

    with st.expander("Kako je upit napisan"):
        st.markdown(
            """
            Svi filtri su **neobavezni**, a u upitu su izraženi obrascem:

            ```cypher
            WHERE ($grad IS NULL OR l.city = $grad)
              AND ($maxCijena IS NULL OR a.pricePerNight <= $maxCijena)
            ```

            Kad parametar nije zadan, uvjet je automatski ispunjen i filtar se
            ne primjenjuje. Zahvaljujući tome jedan upit pokriva sve kombinacije
            filtara, umjesto da se Cypher sastavlja spajanjem tekstualnih
            nizova — što bi otvorilo mogućnost umetanja zlonamjernog koda
            (*injection*).
            """
        )


# ------------------------------------------------------------------------------
# 2. PRETRAGA SLOBODNOG TEKSTA
# ------------------------------------------------------------------------------
with kartica_tekst:
    st.subheader("Pretraga po ključnim riječima")

    st.markdown(
        "Pretražuju se **naziv i opis** smještaja kroz full-text indeks "
        "`accommodationSearch`. Rezultat je poredan po ocjeni relevantnosti."
    )

    pojam = st.text_input(
        "Pojam za pretragu",
        placeholder="npr. bazen, more, centar, balkon",
        help="Može se upisati više riječi odvojenih razmakom.",
    )

    if pojam and pojam.strip():
        try:
            rezultati_teksta = baza.pretraga_fulltext(pojam.strip())
        except baza.IZNIMKE_BAZE as greska:
            st.error(baza.poruka_o_gresci(greska))
            rezultati_teksta = []
        except Exception:
            # Full-text indeks koristi Lucene sintaksu; neispravan upit
            # (npr. samostalni znak "*" ili nezatvorena zagrada) baca iznimku.
            st.warning(
                "Pojam nije u ispravnom obliku za pretragu. "
                "Pokušaj s običnim riječima, bez posebnih znakova."
            )
            rezultati_teksta = []

        st.write(f"Pronađeno: **{len(rezultati_teksta)}** smještaja")

        if rezultati_teksta:
            st.dataframe(
                rezultati_teksta,
                width="stretch",
                hide_index=True,
                column_config=STUPCI_REZULTATA,
            )
        else:
            st.info("Nijedan smještaj ne odgovara upisanom pojmu.")
    else:
        st.info("Upiši pojam za pretragu.")

    with st.expander("Zašto se za ovo koristi poseban indeks"):
        st.markdown(
            """
            Obični indeks nad svojstvom `description` pomogao bi samo pri
            traženju **točne** vrijednosti cijelog opisa, što nikome ne koristi.
            Za traženje riječi *unutar* teksta potreban je full-text indeks, koji
            tekst rastavlja na riječi i gradi obrnuti indeks (*inverted index*).

            Zato se ne poziva uobičajenim obrascem `MATCH`, nego procedurom:

            ```cypher
            CALL db.index.fulltext.queryNodes('accommodationSearch', $pojam)
            YIELD node, score
            ```

            Vrijednost `score` govori koliko dobro zapis odgovara upitu, i po
            njoj se rezultat sortira.
            """
        )
