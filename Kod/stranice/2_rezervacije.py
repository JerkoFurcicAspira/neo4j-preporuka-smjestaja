r"""
================================================================================
 stranice/2_rezervacije.py
--------------------------------------------------------------------------------
 CRUD SUČELJE 2 — KORISNIK I REZERVACIJE          (poglavlje 4.3 završnog rada)

 Za razliku od prvog CRUD sučelja, koje radi nad ČVOROM, ovo sučelje radi nad
 VEZOM :BOOKED i njezinim svojstvima.

 To je bitna razlika koju rad mora pokazati: u relacijskom modelu rezervacija
 bi bila zaseban redak tablice s dva strana ključa, pa bi rad s njom bio
 istovrstan radu sa smještajem. U grafovskom modelu rezervacija JE veza -
 nema vlastiti identitet čvora, dohvaća se obrascem ()-[b:BOOKED]->() i briše
 se bez utjecaja na čvorove koje povezuje.
================================================================================
"""

from datetime import date, timedelta

import streamlit as st

import baza


st.title("📅 Korisnici i rezervacije")
st.caption("CRUD sučelje nad vezom `:BOOKED` i njezinim svojstvima")


# ==============================================================================
# UČITAVANJE ZAJEDNIČKIH PODATAKA
# ==============================================================================
try:
    korisnici = baza.korisnici_popis()
    smjestaji = baza.smjestaj_popis()
except baza.IZNIMKE_BAZE as greska:
    st.error(baza.poruka_o_gresci(greska))
    st.stop()

if not korisnici:
    st.info("U bazi nema korisnika.")
    st.stop()

# Pomoćne mape za brzo dohvaćanje podataka o smještaju.
smjestaj_po_id = {zapis["id"]: zapis for zapis in smjestaji}
id_smjestaja = list(smjestaj_po_id.keys())


# ==============================================================================
# ODABIR KORISNIKA
# ==============================================================================
st.subheader("Odabir korisnika")

odabrani_korisnik = st.selectbox(
    "Korisnik",
    options=[zapis["id"] for zapis in korisnici],
    format_func=lambda kljuc: next(
        f"{kljuc} — {z['ime']} ({z['rezervacija']} rez.)"
        for z in korisnici
        if z["id"] == kljuc
    ),
)

podaci_korisnika = next(z for z in korisnici if z["id"] == odabrani_korisnik)

stupac1, stupac2, stupac3, stupac4 = st.columns(4)
stupac1.metric("Ime", podaci_korisnika["ime"])
stupac2.metric("Grad", podaci_korisnika["grad"])
stupac3.metric("Rezervacija", podaci_korisnika["rezervacija"])
stupac4.metric("E-pošta", "—")
stupac4.caption(podaci_korisnika["email"])

if podaci_korisnika["rezervacija"] == 0:
    st.warning(
        "Ovaj korisnik nema nijednu rezervaciju. Za njega algoritam preporuke "
        "ne može pronaći slične korisnike — riječ je o **problemu hladnog "
        "starta**, koji se demonstrira na stranici *Preporuke*."
    )

st.divider()


# ==============================================================================
# KARTICE
# ==============================================================================
kartica_pregled, kartica_nova, kartica_izmjena, kartica_brisanje = st.tabs(
    ["📋 Pregled (Read)", "➕ Nova (Create)", "✏️ Izmjena (Update)", "🗑️ Brisanje (Delete)"]
)

rezervacije = baza.rezervacije_korisnika(odabrani_korisnik)
id_rezervacija = [zapis["rezervacija"] for zapis in rezervacije]


# ------------------------------------------------------------------------------
# READ
# ------------------------------------------------------------------------------
with kartica_pregled:
    st.subheader(f"Rezervacije korisnika {podaci_korisnika['ime']}")

    if rezervacije:
        st.dataframe(
            rezervacije,
            width="stretch",
            hide_index=True,
            column_config={
                "rezervacija": st.column_config.TextColumn("ID", width="small"),
                "smjestajId": st.column_config.TextColumn("Smj. ID", width="small"),
                "smjestaj": st.column_config.TextColumn("Smještaj", width="medium"),
                "grad": st.column_config.TextColumn("Grad", width="small"),
                "dolazak": st.column_config.DateColumn("Prijava", format="DD.MM.YYYY."),
                "odlazak": st.column_config.DateColumn("Odjava", format="DD.MM.YYYY."),
                "noci": st.column_config.NumberColumn("Noći", width="small"),
                "gosti": st.column_config.NumberColumn("Gosti", width="small"),
                "cijena": st.column_config.NumberColumn("Ukupno", format="%.2f €"),
                "status": st.column_config.TextColumn("Status", width="small"),
            },
        )

        st.caption(
            "Sva prikazana svojstva (`checkIn`, `checkOut`, `nights`, `guests`, "
            "`totalPrice`, `status`) pohranjena su **na samoj vezi** `BOOKED`, "
            "a ne na čvorovima koje ona povezuje."
        )
    else:
        st.info("Korisnik nema nijednu rezervaciju.")


# ------------------------------------------------------------------------------
# CREATE
# ------------------------------------------------------------------------------
with kartica_nova:
    st.subheader("Nova rezervacija")

    if not id_smjestaja:
        st.info("U bazi nema smještaja koji bi se mogao rezervirati.")
    else:
        try:
            prijedlog_id = baza.rezervacija_sljedeci_id()
        except baza.IZNIMKE_BAZE:
            prijedlog_id = ""

        # Odabir smještaja je izvan obrasca kako bi se cijena i kapacitet
        # mogli osvježiti odmah po promjeni, prije slanja obrasca.
        novi_smjestaj = st.selectbox(
            "Smještaj *",
            options=id_smjestaja,
            format_func=lambda kljuc: (
                f"{kljuc} — {smjestaj_po_id[kljuc]['naziv']} "
                f"({smjestaj_po_id[kljuc]['cijena']:.0f} €/noć, "
                f"do {smjestaj_po_id[kljuc]['kapacitet']} os.)"
            ),
            key="nova_smjestaj",
        )
        podaci_smjestaja = smjestaj_po_id[novi_smjestaj]

        with st.form("obrazac_nova_rezervacija"):
            stupac1, stupac2 = st.columns(2)

            with stupac1:
                novi_id = st.text_input("Identifikator *", value=prijedlog_id)
                novi_dolazak = st.date_input("Datum prijave *", value=date.today())
                novi_odlazak = st.date_input(
                    "Datum odjave *", value=date.today() + timedelta(days=7)
                )

            with stupac2:
                novi_gosti = st.number_input(
                    "Broj gostiju *",
                    min_value=1,
                    max_value=50,
                    value=min(2, podaci_smjestaja["kapacitet"]),
                    step=1,
                )
                novi_status = st.selectbox(
                    "Status *", baza.STATUSI_REZERVACIJE, index=0
                )
                izracunata_cijena = (
                    baza.broj_noci(novi_dolazak, novi_odlazak)
                    * podaci_smjestaja["cijena"]
                )
                nova_cijena = st.number_input(
                    "Ukupna cijena (€) *",
                    min_value=0.0,
                    value=float(izracunata_cijena),
                    step=10.0,
                    help="Predložena vrijednost = broj noćenja × cijena po noćenju.",
                )

            st.caption(
                f"Kapacitet odabranog smještaja: **{podaci_smjestaja['kapacitet']}** "
                f"osoba. Broj noćenja: "
                f"**{baza.broj_noci(novi_dolazak, novi_odlazak)}**."
            )
            poslano = st.form_submit_button("Spremi rezervaciju", type="primary")

        if poslano:
            greske = baza.provjeri_rezervaciju(
                odabrani_korisnik,
                novi_smjestaj,
                novi_dolazak,
                novi_odlazak,
                novi_gosti,
                novi_status,
                kapacitet=podaci_smjestaja["kapacitet"],
            )
            if not novi_id or not novi_id.strip():
                greske.insert(0, "Identifikator rezervacije je obavezan.")

            if greske:
                st.error("Rezervacija nije spremljena. Provjera je prijavila:")
                for greska in greske:
                    st.write(f"- {greska}")
            else:
                try:
                    baza.rezervacija_stvori(
                        novi_id.strip(),
                        odabrani_korisnik,
                        novi_smjestaj,
                        novi_dolazak,
                        novi_odlazak,
                        novi_gosti,
                        nova_cijena,
                        novi_status,
                    )
                    st.success(f"Rezervacija **{novi_id}** je spremljena.")
                    st.rerun()
                except baza.IZNIMKE_BAZE as greska:
                    st.error(baza.poruka_o_gresci(greska))


# ------------------------------------------------------------------------------
# UPDATE
# ------------------------------------------------------------------------------
with kartica_izmjena:
    st.subheader("Izmjena rezervacije")

    if not id_rezervacija:
        st.info("Korisnik nema rezervacija koje bi se mogle izmijeniti.")
    else:
        odabrana = st.selectbox(
            "Odaberi rezervaciju",
            options=id_rezervacija,
            format_func=lambda kljuc: next(
                f"{kljuc} — {z['smjestaj']} ({z['dolazak']})"
                for z in rezervacije
                if z["rezervacija"] == kljuc
            ),
            key="izmjena_rezervacija",
        )

        zapis = baza.rezervacija_jedna(odabrana)

        if zapis is None:
            st.warning("Rezervacija više ne postoji.")
        else:
            kapacitet = smjestaj_po_id.get(zapis["smjestajId"], {}).get("kapacitet")

            with st.form("obrazac_izmjena_rezervacija"):
                stupac1, stupac2 = st.columns(2)

                with stupac1:
                    st.text_input("Identifikator", value=zapis["id"], disabled=True)
                    st.text_input(
                        "Smještaj", value=zapis["smjestajId"], disabled=True
                    )
                    izm_dolazak = st.date_input("Datum prijave *", value=zapis["dolazak"])
                    izm_odlazak = st.date_input("Datum odjave *", value=zapis["odlazak"])

                with stupac2:
                    izm_gosti = st.number_input(
                        "Broj gostiju *",
                        min_value=1,
                        max_value=50,
                        value=int(zapis["gosti"]),
                        step=1,
                    )
                    izm_status = st.selectbox(
                        "Status *",
                        baza.STATUSI_REZERVACIJE,
                        index=(
                            baza.STATUSI_REZERVACIJE.index(zapis["status"])
                            if zapis["status"] in baza.STATUSI_REZERVACIJE
                            else 0
                        ),
                    )
                    izm_cijena = st.number_input(
                        "Ukupna cijena (€) *",
                        min_value=0.0,
                        value=float(zapis["cijena"]),
                        step=10.0,
                    )

                spremljeno = st.form_submit_button("Spremi izmjene", type="primary")

            if spremljeno:
                greske = baza.provjeri_rezervaciju(
                    zapis["korisnikId"],
                    zapis["smjestajId"],
                    izm_dolazak,
                    izm_odlazak,
                    izm_gosti,
                    izm_status,
                    kapacitet=kapacitet,
                )
                if greske:
                    st.error("Izmjene nisu spremljene. Provjera je prijavila:")
                    for greska in greske:
                        st.write(f"- {greska}")
                else:
                    try:
                        baza.rezervacija_azuriraj(
                            odabrana,
                            izm_dolazak,
                            izm_odlazak,
                            izm_gosti,
                            izm_cijena,
                            izm_status,
                        )
                        st.success(f"Rezervacija **{odabrana}** je ažurirana.")
                        st.rerun()
                    except baza.IZNIMKE_BAZE as greska:
                        st.error(baza.poruka_o_gresci(greska))

        st.caption(
            "Napomena: status `otkazano` nije isto što i brisanje. Otkazane "
            "rezervacije ostaju u bazi, ali ih upiti za preporuke izostavljaju "
            "jer ne govore o ukusu korisnika."
        )


# ------------------------------------------------------------------------------
# DELETE
# ------------------------------------------------------------------------------
with kartica_brisanje:
    st.subheader("Brisanje rezervacije")

    if not id_rezervacija:
        st.info("Korisnik nema rezervacija koje bi se mogle obrisati.")
    else:
        za_brisanje = st.selectbox(
            "Odaberi rezervaciju",
            options=id_rezervacija,
            format_func=lambda kljuc: next(
                f"{kljuc} — {z['smjestaj']} ({z['dolazak']})"
                for z in rezervacije
                if z["rezervacija"] == kljuc
            ),
            key="brisanje_rezervacija",
        )

        st.info(
            "Briše se **samo veza**. Korisnik i smještaj ostaju netaknuti. "
            "Za razliku od brisanja čvora, ovdje `DETACH` nije potreban jer "
            "veza nema vlastitih veza."
        )

        potvrda = st.checkbox(
            f"Potvrđujem brisanje rezervacije {za_brisanje}",
            key="brisanje_potvrda_rez",
        )

        if st.button("Obriši rezervaciju", type="primary", disabled=not potvrda):
            try:
                sazetak = baza.rezervacija_obrisi(za_brisanje)
                st.success(
                    f"Obrisana rezervacija **{za_brisanje}** "
                    f"({sazetak['veze_obrisane']} veza)."
                )
                st.rerun()
            except baza.IZNIMKE_BAZE as greska:
                st.error(baza.poruka_o_gresci(greska))
