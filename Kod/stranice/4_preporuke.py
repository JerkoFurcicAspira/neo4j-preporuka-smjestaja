r"""
================================================================================
 stranice/4_preporuke.py
--------------------------------------------------------------------------------
 SUČELJE ZA PREPORUKE                             (poglavlje 4.5 završnog rada)

 Srž rada. Sučelje prikazuje tri varijante kolaborativnog filtriranja i
 zamjensku strategiju za korisnika bez povijesti.

 Osnovna logika:
     "Korisnici koji su rezervirali isto što i ja, rezervirali su i X."

 Kao obrazac kroz graf:
     (ja) -BOOKED-> (zajednički) <-BOOKED- (drugi) -BOOKED-> (preporuka)

 Prednost grafovskog modela koju ovo sučelje pokazuje: put kroz graf sam je
 objašnjenje preporuke. Aplikacija zato uz svaku preporuku može prikazati
 KOJI je korisnik i PREKO KOJEG smještaja do nje doveo — što kod pristupa
 temeljenog na matricama sličnosti nije izravno dostupno.
================================================================================
"""

import streamlit as st

import baza


# Očekivani poredak za korisnika u001, izračunat ručno u Fazi 1.
# Izvor: cypher/02_test_podaci.cypher, odjeljak 9.
KONTROLNI_KORISNIK = "u001"
OCEKIVANI_POREDAK = ["a004", "a008", "a005", "a003"]


st.title("⭐ Preporuke smještaja")
st.caption("Kolaborativno filtriranje implementirano u Cypheru")


# ==============================================================================
# ODABIR KORISNIKA
# ==============================================================================
try:
    korisnici = baza.korisnici_popis()
except baza.IZNIMKE_BAZE as greska:
    st.error(baza.poruka_o_gresci(greska))
    st.stop()

if not korisnici:
    st.info("U bazi nema korisnika.")
    st.stop()

odabrani = st.selectbox(
    "Korisnik za kojeg se traži preporuka",
    options=[zapis["id"] for zapis in korisnici],
    format_func=lambda kljuc: next(
        f"{kljuc} — {z['ime']} ({z['rezervacija']} rez.)"
        for z in korisnici
        if z["id"] == kljuc
    ),
)

podaci_korisnika = next(z for z in korisnici if z["id"] == odabrani)
ima_povijest = podaci_korisnika["rezervacija"] > 0

st.divider()


# ==============================================================================
# SLUČAJ 1: KORISNIK BEZ POVIJESTI — HLADNI START
# ==============================================================================
if not ima_povijest:
    st.subheader("❄️ Problem hladnog starta")

    st.warning(
        f"Korisnik **{podaci_korisnika['ime']}** nema nijednu rezervaciju. "
        "Kolaborativno filtriranje za njega ne može dati rezultat, jer nema "
        "zajedničkih smještaja preko kojih bi se pronašli slični korisnici."
    )

    # Dokaz da upit doista vraća prazan rezultat, a ne da ga sučelje preskače.
    prazno = baza.preporuke_osnovno(odabrani)
    st.write(f"Osnovni upit za preporuke vraća **{len(prazno)}** zapisa.")

    st.markdown(
        """
        Ovo nije nedostatak implementacije nego **poznato ograničenje samog
        pristupa**: kolaborativno filtriranje računa preporuku iz ponašanja
        drugih korisnika, pa novom korisniku nema iz čega računati.

        Rješenje koje aplikacija primjenjuje je **zamjenska strategija**:
        umjesto osobne preporuke prikazuje se najbolje ocijenjeni smještaj,
        po potrebi ograničen na traženi grad.
        """
    )

    st.divider()
    st.subheader("Zamjenska strategija — najbolje ocijenjeni smještaj")

    try:
        gradovi = baza.gradovi_popis()
    except baza.IZNIMKE_BAZE:
        gradovi = []

    odabrani_grad = st.selectbox("Ograniči na grad", options=["(svi)"] + gradovi)

    zamjenski = baza.hladni_start(
        grad=None if odabrani_grad == "(svi)" else odabrani_grad
    )

    if zamjenski:
        st.dataframe(
            zamjenski,
            width="stretch",
            hide_index=True,
            column_config={
                "id": st.column_config.TextColumn("ID", width="small"),
                "naziv": st.column_config.TextColumn("Naziv", width="medium"),
                "grad": st.column_config.TextColumn("Grad", width="small"),
                "cijena": st.column_config.NumberColumn("Cijena/noć", format="%.2f €"),
                "ocjena": st.column_config.NumberColumn("Ocjena", format="%.2f"),
                "brojOcjena": st.column_config.NumberColumn("Br. ocjena"),
            },
        )
    else:
        st.info("Nema smještaja koji zadovoljava uvjet.")

    st.stop()


# ==============================================================================
# SLUČAJ 2: KORISNIK S POVIJEŠĆU
# ==============================================================================
kartica_osnovno, kartica_tezinski, kartica_slicnost = st.tabs(
    ["🎯 Osnovno filtriranje", "⚖️ Težinski po ocjenama", "📊 Sličnost korisnika"]
)


# ------------------------------------------------------------------------------
# 1. OSNOVNO KOLABORATIVNO FILTRIRANJE
# ------------------------------------------------------------------------------
with kartica_osnovno:
    st.subheader("Osnovno kolaborativno filtriranje")

    try:
        preporuke = baza.preporuke_osnovno(odabrani)
    except baza.IZNIMKE_BAZE as greska:
        st.error(baza.poruka_o_gresci(greska))
        st.stop()

    if not preporuke:
        st.info("Za ovog korisnika nema preporuka.")
    else:
        # --- Kontrolna provjera za korisnika s ručno izračunatim rezultatom ----
        if odabrani == KONTROLNI_KORISNIK:
            dobiveni = [zapis["id"] for zapis in preporuke]
            if dobiveni == OCEKIVANI_POREDAK:
                st.success(
                    f"**Kontrolna provjera prošla.** Poredak `{' → '.join(dobiveni)}` "
                    "odgovara rezultatu izračunatom ručno u fazi modeliranja, "
                    "prije nego što je baza uopće bila postavljena."
                )
            else:
                st.error(
                    f"Kontrolna provjera nije prošla. "
                    f"Očekivano: {OCEKIVANI_POREDAK}, dobiveno: {dobiveni}."
                )

        st.dataframe(
            preporuke,
            width="stretch",
            hide_index=True,
            column_config={
                "id": st.column_config.TextColumn("ID", width="small"),
                "naziv": st.column_config.TextColumn("Naziv", width="medium"),
                "tip": st.column_config.TextColumn("Tip", width="small"),
                "cijena": st.column_config.NumberColumn("Cijena/noć", format="%.2f €"),
                "ocjena": st.column_config.NumberColumn("Ocjena", format="%.2f"),
                "rezultat": st.column_config.NumberColumn(
                    "Rezultat", help="Broj sličnih korisnika koji su rezervirali ovaj smještaj"
                ),
            },
        )

        # --- Obrazloženje preporuke -------------------------------------------
        st.divider()
        st.subheader("Zašto je nešto preporučeno")

        st.markdown(
            "Odaberi preporuku da vidiš **put kroz graf** koji je do nje doveo. "
            "To je prednost koju grafovski model daje besplatno: obrazloženje "
            "nije zaseban izračun nego sam put kojim je preporuka nastala."
        )

        za_obrazlozenje = st.selectbox(
            "Preporuka",
            options=[zapis["id"] for zapis in preporuke],
            format_func=lambda kljuc: next(
                f"{kljuc} — {z['naziv']}" for z in preporuke if z["id"] == kljuc
            ),
        )

        putovi = baza.obrazlozenje(odabrani, za_obrazlozenje)

        if putovi:
            for put in putovi:
                st.markdown(
                    f"- Gost **{put['korisnik']}**, koji je kao i ti boravio u "
                    f"**{put['preko']}**, rezervirao je i **{put['preporuceno']}**."
                )
        else:
            st.info("Za ovu preporuku nema zabilježenog puta.")

    with st.expander("Kako upit radi"):
        st.markdown(
            """
            ```cypher
            MATCH (ja:User {userId: $userId})-[b1:BOOKED]->(zajednicki:Accommodation)
                  <-[b2:BOOKED]-(drugi:User)-[b3:BOOKED]->(preporuka:Accommodation)
            WHERE ja <> drugi
              AND b1.status <> 'otkazano'
              AND b2.status <> 'otkazano'
              AND b3.status <> 'otkazano'
              AND NOT (ja)-[:BOOKED]->(preporuka)
            RETURN preporuka.accId AS id, count(DISTINCT drugi) AS rezultat
            ORDER BY rezultat DESC, ocjena DESC
            ```

            Obrazac se čita kao put kroz graf, **s lijeva na desno**:
            od mene, preko smještaja koji sam rezervirao, do drugih gostiju koji
            su boravili ondje, pa do onoga što su oni još rezervirali.

            Tri uvjeta zaslužuju objašnjenje:

            - **`ja <> drugi`** — bez toga bih bio vlastiti susjed i sustav bi
              mi preporučivao ono što sam već rezervirao.
            - **`status <> 'otkazano'`** — otkazana rezervacija ne govori ništa
              o ukusu, pa bi kao signal bila šum.
            - **`NOT (ja)-[:BOOKED]->(preporuka)`** — nema smisla preporučivati
              ono što je korisnik već rezervirao.

            U relacijskoj bazi isti bi rezultat zahtijevao **trostruko
            samospajanje** tablice rezervacija.
            """
        )


# ------------------------------------------------------------------------------
# 2. TEŽINSKI PO OCJENAMA
# ------------------------------------------------------------------------------
with kartica_tezinski:
    st.subheader("Preporuka težinski po ocjenama")

    st.markdown(
        "Nedostatak osnovne varijante: **rezervacija ne znači da se smještaj "
        "svidio.** Ova varijanta uzima u obzir samo susjede koji su smještaj i "
        "ocijenili, i to ocjenom 4 ili 5, pa je signal kvalitetniji."
    )

    try:
        tezinske = baza.preporuke_tezinski(odabrani)
    except baza.IZNIMKE_BAZE as greska:
        st.error(baza.poruka_o_gresci(greska))
        tezinske = []

    if tezinske:
        st.dataframe(
            tezinske,
            width="stretch",
            hide_index=True,
            column_config={
                "id": st.column_config.TextColumn("ID", width="small"),
                "naziv": st.column_config.TextColumn("Naziv", width="medium"),
                "cijena": st.column_config.NumberColumn("Cijena/noć", format="%.2f €"),
                "brojSusjeda": st.column_config.NumberColumn("Br. susjeda"),
                "rezultat": st.column_config.NumberColumn(
                    "Rezultat", help="Zbroj ocjena koje su susjedi dali smještaju"
                ),
                "prosjekSusjeda": st.column_config.NumberColumn(
                    "Prosjek susjeda", format="%.2f"
                ),
            },
        )

        st.caption(
            "Poredak se ovdje može razlikovati od osnovne varijante — to nije "
            "greška nego posljedica drukčijeg signala. Usporedba dvaju poredaka "
            "dobar je materijal za raspravu u radu."
        )
    else:
        st.info(
            "Nema rezultata. Susjedi ovog korisnika nisu ostavili recenzije "
            "s ocjenom 4 ili 5."
        )


# ------------------------------------------------------------------------------
# 3. SLIČNOST KORISNIKA (JACCARD)
# ------------------------------------------------------------------------------
with kartica_slicnost:
    st.subheader("Sličnost korisnika — Jaccardov koeficijent")

    st.latex(r"J(A,B) = \frac{|A \cap B|}{|A \cup B|}")

    st.markdown(
        "Gdje su $A$ i $B$ skupovi smještaja koje su dva korisnika rezervirala. "
        "Vrijednost **1,0** znači istovjetan ukus, **0,0** nikakvo preklapanje."
    )

    try:
        slicnosti = baza.slicnost_jaccard(odabrani)
    except baza.IZNIMKE_BAZE as greska:
        st.error(baza.poruka_o_gresci(greska))
        slicnosti = []

    if slicnosti:
        st.dataframe(
            slicnosti,
            width="stretch",
            hide_index=True,
            column_config={
                "korisnik": st.column_config.TextColumn("ID", width="small"),
                "ime": st.column_config.TextColumn("Ime", width="medium"),
                "zajednicki": st.column_config.NumberColumn("Zajednički"),
                "ukupno": st.column_config.NumberColumn("Unija"),
                "jaccard": st.column_config.ProgressColumn(
                    "Jaccard", min_value=0.0, max_value=1.0, format="%.3f"
                ),
            },
        )

        st.caption(
            "Mjera je izračunata **čistim Cypherom**, bez biblioteke Graph Data "
            "Science. To pokazuje da za ovakav opseg problema dodatna "
            "biblioteka nije nužna."
        )
    else:
        st.info("Nema korisnika s preklapajućim rezervacijama.")
