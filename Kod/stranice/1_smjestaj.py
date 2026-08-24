r"""
================================================================================
 stranice/1_smjestaj.py
--------------------------------------------------------------------------------
 CRUD SUČELJE 1 — ADMINISTRACIJA SMJEŠTAJA        (poglavlje 4.2 završnog rada)

 Pokriva sve četiri operacije nad čvorom :Accommodation:
   Create  - unos novog smještaja i veze LOCATED_IN prema lokaciji
   Read    - tablični pregled svih smještaja
   Update  - izmjena svojstava i eventualna promjena lokacije
   Delete  - brisanje čvora zajedno sa svim vezama (DETACH DELETE)

 Sučelje ne sadrži nijedan Cypher upit - sve ide preko sloja baza.py.
================================================================================
"""

import streamlit as st

import baza


st.title("🏨 Administracija smještaja")
st.caption("CRUD sučelje nad čvorom `:Accommodation`")


# ==============================================================================
# POMOĆNE FUNKCIJE
# ==============================================================================
def ucitaj_lokacije() -> tuple[list[str], dict[str, str]]:
    """
    Vraća popis identifikatora lokacija i mapu {id: čitljiv natpis}
    za padajući izbornik.
    """
    lokacije = baza.lokacije_popis()
    natpisi = {
        zapis["id"]: f"{zapis['grad']} ({zapis['drzava']})" for zapis in lokacije
    }
    return list(natpisi.keys()), natpisi


def prikazi_greske(greske: list[str]) -> None:
    """Ispisuje poruke o pogreškama iz provjere podataka."""
    st.error("Zapis nije spremljen. Provjera je prijavila sljedeće:")
    for greska in greske:
        st.write(f"- {greska}")


# ==============================================================================
# UČITAVANJE ZAJEDNIČKIH PODATAKA
# ==============================================================================
try:
    smjestaji = baza.smjestaj_popis()
    id_lokacija, natpisi_lokacija = ucitaj_lokacije()
except baza.IZNIMKE_BAZE as greska:
    st.error(baza.poruka_o_gresci(greska))
    st.stop()

id_smjestaja = [zapis["id"] for zapis in smjestaji]


# ==============================================================================
# KARTICE ZA ČETIRI OPERACIJE
# ==============================================================================
kartica_pregled, kartica_novi, kartica_izmjena, kartica_brisanje = st.tabs(
    ["📋 Pregled (Read)", "➕ Novi (Create)", "✏️ Izmjena (Update)", "🗑️ Brisanje (Delete)"]
)


# ------------------------------------------------------------------------------
# READ
# ------------------------------------------------------------------------------
with kartica_pregled:
    st.subheader("Popis smještaja")
    st.write(f"Ukupno zapisa: **{len(smjestaji)}**")

    if smjestaji:
        st.dataframe(
            smjestaji,
            width="stretch",
            hide_index=True,
            column_config={
                "id": st.column_config.TextColumn("ID", width="small"),
                "naziv": st.column_config.TextColumn("Naziv", width="medium"),
                "tip": st.column_config.TextColumn("Tip", width="small"),
                "grad": st.column_config.TextColumn("Grad", width="small"),
                "cijena": st.column_config.NumberColumn("Cijena/noć", format="%.2f €"),
                "kapacitet": st.column_config.NumberColumn("Osoba", width="small"),
                "ocjena": st.column_config.NumberColumn("Ocjena", format="%.2f"),
                "sadrzaj": st.column_config.ListColumn("Sadržaj"),
                "opis": st.column_config.TextColumn("Opis", width="large"),
            },
        )
    else:
        st.info("U bazi nema nijednog smještaja.")


# ------------------------------------------------------------------------------
# CREATE
# ------------------------------------------------------------------------------
with kartica_novi:
    st.subheader("Unos novog smještaja")

    try:
        prijedlog_id = baza.smjestaj_sljedeci_id()
    except baza.IZNIMKE_BAZE:
        prijedlog_id = ""

    with st.form("obrazac_novi_smjestaj"):
        stupac1, stupac2 = st.columns(2)

        with stupac1:
            novi_id = st.text_input("Identifikator *", value=prijedlog_id)
            novi_naziv = st.text_input("Naziv *")
            novi_tip = st.selectbox("Tip *", baza.TIPOVI_SMJESTAJA)
            nova_lokacija = st.selectbox(
                "Lokacija *",
                options=id_lokacija,
                format_func=lambda kljuc: natpisi_lokacija[kljuc],
            )

        with stupac2:
            nova_cijena = st.number_input(
                "Cijena po noćenju (€) *", min_value=0.0, value=80.0, step=5.0
            )
            novi_kapacitet = st.number_input(
                "Kapacitet (osoba) *", min_value=1, value=4, step=1
            )
            novi_sadrzaj = st.multiselect("Sadržaj", baza.SADRZAJI)

        novi_opis = st.text_area("Opis", height=100)

        st.caption("Polja označena zvjezdicom (*) su obavezna.")
        poslano = st.form_submit_button("Spremi smještaj", type="primary")

    if poslano:
        # Provjera se izvodi u aplikacijskom sloju - v. objašnjenje na
        # početnoj stranici i u baza.py, odjeljak 4.
        greske = baza.provjeri_smjestaj(
            novi_naziv, novi_tip, nova_cijena, novi_kapacitet, nova_lokacija
        )
        if not novi_id or not novi_id.strip():
            greske.insert(0, "Identifikator je obavezan.")

        if greske:
            prikazi_greske(greske)
        else:
            try:
                baza.smjestaj_stvori(
                    novi_id.strip(),
                    novi_naziv,
                    novi_tip,
                    nova_cijena,
                    novi_kapacitet,
                    novi_sadrzaj,
                    novi_opis,
                    nova_lokacija,
                )
                st.success(f"Smještaj **{novi_id}** je spremljen.")
                st.rerun()
            except baza.IZNIMKE_BAZE as greska:
                st.error(baza.poruka_o_gresci(greska))


# ------------------------------------------------------------------------------
# UPDATE
# ------------------------------------------------------------------------------
with kartica_izmjena:
    st.subheader("Izmjena postojećeg smještaja")

    if not id_smjestaja:
        st.info("Nema zapisa za izmjenu.")
    else:
        odabrani_id = st.selectbox(
            "Odaberi smještaj",
            options=id_smjestaja,
            format_func=lambda kljuc: next(
                f"{kljuc} — {z['naziv']}" for z in smjestaji if z["id"] == kljuc
            ),
            key="izmjena_odabir",
        )

        zapis = baza.smjestaj_jedan(odabrani_id)

        if zapis is None:
            st.warning("Zapis više ne postoji.")
        else:
            with st.form("obrazac_izmjena_smjestaj"):
                stupac1, stupac2 = st.columns(2)

                with stupac1:
                    st.text_input("Identifikator", value=zapis["id"], disabled=True)
                    izm_naziv = st.text_input("Naziv *", value=zapis["naziv"])
                    izm_tip = st.selectbox(
                        "Tip *",
                        baza.TIPOVI_SMJESTAJA,
                        index=(
                            baza.TIPOVI_SMJESTAJA.index(zapis["tip"])
                            if zapis["tip"] in baza.TIPOVI_SMJESTAJA
                            else 0
                        ),
                    )
                    izm_lokacija = st.selectbox(
                        "Lokacija *",
                        options=id_lokacija,
                        index=(
                            id_lokacija.index(zapis["lokacijaId"])
                            if zapis["lokacijaId"] in id_lokacija
                            else 0
                        ),
                        format_func=lambda kljuc: natpisi_lokacija[kljuc],
                    )

                with stupac2:
                    izm_cijena = st.number_input(
                        "Cijena po noćenju (€) *",
                        min_value=0.0,
                        value=float(zapis["cijena"]),
                        step=5.0,
                    )
                    izm_kapacitet = st.number_input(
                        "Kapacitet (osoba) *",
                        min_value=1,
                        value=int(zapis["kapacitet"]),
                        step=1,
                    )
                    izm_sadrzaj = st.multiselect(
                        "Sadržaj",
                        baza.SADRZAJI,
                        default=[s for s in zapis["sadrzaj"] if s in baza.SADRZAJI],
                    )

                izm_opis = st.text_area("Opis", value=zapis["opis"], height=100)

                spremljeno = st.form_submit_button("Spremi izmjene", type="primary")

            if spremljeno:
                greske = baza.provjeri_smjestaj(
                    izm_naziv, izm_tip, izm_cijena, izm_kapacitet, izm_lokacija
                )
                if greske:
                    prikazi_greske(greske)
                else:
                    try:
                        baza.smjestaj_azuriraj(
                            odabrani_id,
                            izm_naziv,
                            izm_tip,
                            izm_cijena,
                            izm_kapacitet,
                            izm_sadrzaj,
                            izm_opis,
                            izm_lokacija,
                        )
                        st.success(f"Smještaj **{odabrani_id}** je ažuriran.")
                        st.rerun()
                    except baza.IZNIMKE_BAZE as greska:
                        st.error(baza.poruka_o_gresci(greska))


# ------------------------------------------------------------------------------
# DELETE
# ------------------------------------------------------------------------------
with kartica_brisanje:
    st.subheader("Brisanje smještaja")

    if not id_smjestaja:
        st.info("Nema zapisa za brisanje.")
    else:
        za_brisanje = st.selectbox(
            "Odaberi smještaj",
            options=id_smjestaja,
            format_func=lambda kljuc: next(
                f"{kljuc} — {z['naziv']}" for z in smjestaji if z["id"] == kljuc
            ),
            key="brisanje_odabir",
        )

        ovisnosti = baza.smjestaj_ovisnosti(za_brisanje)
        broj_rezervacija = ovisnosti["rezervacija"]
        broj_recenzija = ovisnosti["recenzija"]

        if broj_rezervacija or broj_recenzija:
            st.warning(
                f"O ovom smještaju vise **{broj_rezervacija} rezervacija** i "
                f"**{broj_recenzija} recenzija**. Brisanjem čvora nestaju i one."
            )
            st.caption(
                "Neo4j ne dopušta brisanje čvora koji ima veze — zato se koristi "
                "`DETACH DELETE`, koji prvo uklanja veze pa tek onda čvor. "
                "To je ugrađena zaštita od „visećih\" veza."
            )
        else:
            st.info("Ovaj smještaj nema povezanih rezervacija ni recenzija.")

        potvrda = st.checkbox(
            f"Potvrđujem brisanje zapisa {za_brisanje} — radnja je nepovratna",
            key="brisanje_potvrda",
        )

        if st.button("Obriši smještaj", type="primary", disabled=not potvrda):
            try:
                sazetak = baza.smjestaj_obrisi(za_brisanje)
                st.success(
                    f"Obrisan smještaj **{za_brisanje}** "
                    f"({sazetak['cvorovi_obrisani']} čvor, "
                    f"{sazetak['veze_obrisane']} veza)."
                )
                st.rerun()
            except baza.IZNIMKE_BAZE as greska:
                st.error(baza.poruka_o_gresci(greska))

    st.divider()
    st.caption(
        "Ako pri demonstraciji obrišeš zapise iz provjerenog skupa podataka, "
        "vrati ih naredbom `python Kod\\setup_baza.py`."
    )
