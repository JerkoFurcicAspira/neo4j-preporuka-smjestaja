# Sustav za preporuku smještaja — Neo4j i Streamlit

Web-aplikacija za preporuku smještaja izgrađena nad grafovskom bazom podataka
**Neo4j**. Preporuke se računaju algoritmom kolaborativnog filtriranja
implementiranim u jeziku **Cypher**, a sučelje je izrađeno u **Streamlitu**.

Projekt je praktični dio završnog rada na stručnom prijediplomskom studiju
Računarstvo, Veleučilište Aspira.

---

## Ključna ideja

Preporuka se ne izvodi iz svojstava pojedinog smještaja nego iz obrasca koji
povezuje korisnike i jedinice koje su rezervirali:

> *Korisnici koji su rezervirali isto što i ja rezervirali su i nešto što ja
> još nisam.*

U grafovskom modelu ta se rečenica zapisuje kao jedan uzorak s dva skoka:

```cypher
MATCH (ja:User {userId: $userId})-[:BOOKED]->(:Accommodation)
      <-[:BOOKED]-(drugi:User)-[:BOOKED]->(preporuka:Accommodation)
WHERE ja <> drugi AND NOT (ja)-[:BOOKED]->(preporuka)
RETURN preporuka.name, count(DISTINCT drugi) AS rezultat
ORDER BY rezultat DESC;
```

Isti rezultat u relacijskom modelu zahtijeva trostruko samospajanje tablice
rezervacija.

---

## Prikaz aplikacije

**Preporuke s obrazloženjem** — uz svaku preporuku prikazuje se put kroz graf
koji je do nje doveo:

![Sučelje za preporuke](Slike_i_dijagrami/faza3_preporuke.png)

**Put kroz graf** za preporuku `a004` korisniku `u001`:

![Put kroz graf](Slike_i_dijagrami/faza2_put_preporuke.png)

**Provjera unosa u aplikacijskom sloju** — shema baze namjerno koristi samo
ograničenja jedinstvenosti, pa obaveznost svojstava provodi aplikacija:

![Provjera unosa](Slike_i_dijagrami/faza3_validacija.png)

Ostale snimke zaslona nalaze se u mapi [`Slike_i_dijagrami/`](Slike_i_dijagrami/).

---

## Model podataka

![Model podataka](Slike_i_dijagrami/model_podataka.png)

Tri tipa čvorova i tri tipa veza. Rezervacija je modelirana **kao veza sa
svojstvima**, a ne kao zaseban čvor — time upit za preporuku prelazi dva skoka
umjesto četiri.

---

## Arhitektura

![Arhitektura aplikacije](Slike_i_dijagrami/arhitektura_aplikacije.png)

Sučelja ne sadrže Cypher ni Neo4j driver; sva komunikacija s bazom prolazi kroz
sloj `baza.py`. Sami upiti ne pišu se u Pythonu nego se učitavaju iz `.cypher`
datoteka po imenu, čime postoji samo jedan izvor istine.

---

## Tehnologije

| Sastavnica | Verzija |
|---|---|
| Neo4j | 2026.07.0 |
| Python | 3.14 |
| `neo4j` (driver) | 6.2 |
| Streamlit | 1.62 |
| pandas | 3.0 |

---

## Struktura repozitorija

```
├── Kod/
│   ├── app.py                     ulazna točka aplikacije i navigacija
│   ├── baza.py                    sloj pristupa podacima
│   ├── setup_baza.py              postavljanje sheme i probnih podataka
│   ├── verifikacija_preporuka.py  provjera ispravnosti algoritma
│   ├── mjerenje_performansi.py    mjerenje učinka indeksa
│   ├── test_connection.py         provjera veze s bazom
│   ├── cypher/
│   │   ├── 01_shema_constraints.cypher       ograničenja i indeksi
│   │   ├── 01b_enterprise_constraints.cypher Enterprise varijanta (neobavezno)
│   │   ├── 02_test_podaci.cypher             probni skup podataka
│   │   ├── 03_preporuke.cypher               upiti za preporuke
│   │   └── 04_crud.cypher                    upiti sučelja
│   └── stranice/                  četiri sučelja aplikacije
└── Slike_i_dijagrami/             snimke zaslona i dijagrami
```

---

## Pokretanje

### 1. Baza podataka

Instalirati **Neo4j Desktop** i stvoriti lokalnu instancu. Zabilježiti lozinku
koja se zadaje pri stvaranju instance i pokrenuti instancu (**Start**).

### 2. Python okruženje

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r Kod\requirements.txt
```

Na Linuxu i macOS-u okruženje se aktivira naredbom `source .venv/bin/activate`.

### 3. Pristupni podaci

Kopirati predložak i upisati stvarnu lozinku:

```powershell
copy Kod\.env.example Kod\.env
```

```ini
NEO4J_URI=neo4j://127.0.0.1:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=<lozinka instance>
NEO4J_DATABASE=neo4j
```

Datoteka `.env` **ne ulazi u repozitorij**.

### 4. Provjera veze

```powershell
python Kod\test_connection.py
```

### 5. Postavljanje baze

```powershell
python Kod\setup_baza.py
```

Skripta pokreće shemu i probne podatke te provjerava ishod. Očekivano stanje:
5 lokacija, 10 smještaja, 8 korisnika, 16 rezervacija, 10 recenzija.

Skripte su idempotentne (`IF NOT EXISTS`, `MERGE`), pa se smiju pokrenuti više
puta. Ista naredba vraća bazu u polazno stanje ako se podaci izmijene kroz
aplikaciju.

### 6. Aplikacija

```powershell
streamlit run Kod\app.py
```

Aplikacija se otvara na `http://localhost:8501`.

---

## Provjera ispravnosti algoritma

```powershell
python Kod\verifikacija_preporuka.py
```

Probni skup podataka namjerno je malen kako bi se rezultat algoritma mogao
izračunati ručno. Očekivani poredak preporuka za korisnika `u001` izračunat je
u fazi modeliranja, **prije nego što je baza postavljena**, i zapisan u
`cypher/02_test_podaci.cypher`:

```
a004 → a008 → a005 → a003
```

Skripta uspoređuje izlaz upita s tim poretkom i provjerava dva rubna slučaja:
korisnika bez rezervacija (problem hladnog starta) i izostavljanje otkazanih
rezervacija.

## Mjerenje performansi

```powershell
python Kod\mjerenje_performansi.py
```

Mjeri broj pristupa pohrani (*db hits*) sa i bez indeksa. Za potrebe mjerenja
privremeno stvara 20 000 dodatnih čvorova i briše ih nakon mjerenja, jer na
skupu od deset zapisa razlika nema dokaznu vrijednost.

Izmjereni omjeri na uvećanom skupu kreću se od 3,2 do 10,0 puta manje pristupa
pohrani.

---

## Napomene

- Shema baze koristi **samo ograničenja jedinstvenosti**, koja podržava i
  Community izdanje Neo4j-a. Obaveznost svojstava provodi se u aplikacijskom
  sloju (`baza.py`), radi prenosivosti rješenja na bilo koju instalaciju.
  Enterprise varijanta ograničenja priložena je zasebno i nije dio rješenja.
- Pretraga slobodnog teksta dodaje znak `*` svakoj upisanoj riječi, jer zadani
  Luceneov analizator nema podršku za hrvatsku morfologiju — bez toga upit
  „bazen” ne pronalazi opis u kojem piše „bazenom”.

---

## Autor

**Jerko Furčić** · Veleučilište Aspira, stručni prijediplomski studij
Računarstvo
Mentor: prof. Marko Vujasinović
