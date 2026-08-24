// ============================================================================
//  04_crud.cypher
//  Upiti aplikacijskih sučelja (CRUD, pretraga, pomoćni upiti)
// ----------------------------------------------------------------------------
//  Završni rad: Implementacija Neo4j baze podataka za aplikaciju
//               za preporuku smještaja
//  Kandidat: Jerko Furčić | Faza 3
// ----------------------------------------------------------------------------
//  Ovu datoteku ne pokreće se u cijelosti. Aplikacija (Kod/baza.py) iz nje
//  učitava pojedine upite po imenu navedenom u oznaci "// @upit:".
//
//  Razlog za takav pristup: upiti su srž rada i moraju biti čitljivi i
//  dokumentirani na jednom mjestu, a ne razasuti kao tekstualni nizovi po
//  Python kodu. Ono što je priloženo radu doslovno je ono što se izvršava.
// ============================================================================


// ============================================================================
//  1. SMJEŠTAJ — CRUD SUČELJE 1
// ============================================================================

// ----------------------------------------------------------------------------
//  Dohvat svih smještaja s pripadajućim gradom.
//  OPTIONAL MATCH se koristi jer smještaj tehnički može postojati bez lokacije
//  (model to ne zabranjuje), pa ga takav zapis ne smije ispasti iz popisa.
// ----------------------------------------------------------------------------
// @upit: smjestaj_popis
MATCH (a:Accommodation)
OPTIONAL MATCH (a)-[:LOCATED_IN]->(l:Location)
RETURN a.accId                 AS id,
       a.name                  AS naziv,
       a.type                  AS tip,
       coalesce(l.city, '—')   AS grad,
       a.pricePerNight         AS cijena,
       a.capacity              AS kapacitet,
       coalesce(a.avgRating, 0) AS ocjena,
       coalesce(a.amenities, []) AS sadrzaj,
       coalesce(a.description, '') AS opis
ORDER BY a.accId;


// ----------------------------------------------------------------------------
//  Dohvat jednog smještaja za uređivanje.
// ----------------------------------------------------------------------------
// @upit: smjestaj_jedan
MATCH (a:Accommodation {accId: $accId})
OPTIONAL MATCH (a)-[:LOCATED_IN]->(l:Location)
RETURN a.accId                  AS id,
       a.name                   AS naziv,
       a.type                   AS tip,
       a.pricePerNight          AS cijena,
       a.capacity               AS kapacitet,
       coalesce(a.amenities, []) AS sadrzaj,
       coalesce(a.description, '') AS opis,
       l.locationId             AS lokacijaId;


// ----------------------------------------------------------------------------
//  CREATE — novi smještaj i veza prema lokaciji.
//  Koristi se CREATE, a ne MERGE: ako identifikator već postoji, ograničenje
//  jedinstvenosti mora javiti grešku umjesto da tiho prepiše postojeći zapis.
// ----------------------------------------------------------------------------
// @upit: smjestaj_stvori
MATCH (l:Location {locationId: $lokacijaId})
CREATE (a:Accommodation {
    accId:         $accId,
    name:          $naziv,
    type:          $tip,
    pricePerNight: $cijena,
    capacity:      $kapacitet,
    amenities:     $sadrzaj,
    description:   $opis,
    createdAt:     date()
})
CREATE (a)-[:LOCATED_IN]->(l)
RETURN a.accId AS id;


// ----------------------------------------------------------------------------
//  UPDATE — izmjena svojstava i eventualna promjena lokacije.
//  Stara veza LOCATED_IN briše se prije stvaranja nove, jer model propisuje
//  kardinalnost N:1 — smještaj pripada točno jednoj lokaciji.
// ----------------------------------------------------------------------------
// @upit: smjestaj_azuriraj
MATCH (a:Accommodation {accId: $accId})
SET a.name          = $naziv,
    a.type          = $tip,
    a.pricePerNight = $cijena,
    a.capacity      = $kapacitet,
    a.amenities     = $sadrzaj,
    a.description   = $opis
WITH a
OPTIONAL MATCH (a)-[stara:LOCATED_IN]->(:Location)
DELETE stara
WITH a
MATCH (nova:Location {locationId: $lokacijaId})
MERGE (a)-[:LOCATED_IN]->(nova)
RETURN a.accId AS id;


// ----------------------------------------------------------------------------
//  Provjera prije brisanja: koliko rezervacija i recenzija visi o smještaju.
//  Sučelje na temelju ovoga upozorava korisnika prije nepovratne radnje.
// ----------------------------------------------------------------------------
// @upit: smjestaj_ovisnosti
MATCH (a:Accommodation {accId: $accId})
OPTIONAL MATCH (a)<-[b:BOOKED]-()
OPTIONAL MATCH (a)<-[r:REVIEWED]-()
RETURN count(DISTINCT b) AS rezervacija,
       count(DISTINCT r) AS recenzija;


// ----------------------------------------------------------------------------
//  DELETE — brisanje smještaja zajedno sa svim njegovim vezama.
//  DETACH DELETE je nužan: Neo4j ne dopušta brisanje čvora koji ima veze.
//  To je ugrađena zaštita od "visećih" veza, koju relacijska baza postiže
//  tek definiranjem stranog ključa s pravilom ON DELETE.
// ----------------------------------------------------------------------------
// @upit: smjestaj_obrisi
MATCH (a:Accommodation {accId: $accId})
DETACH DELETE a;


// ----------------------------------------------------------------------------
//  Prijedlog sljedećeg slobodnog identifikatora (a001, a002, ...).
// ----------------------------------------------------------------------------
// @upit: smjestaj_sljedeci_id
MATCH (a:Accommodation)
WHERE a.accId STARTS WITH 'a'
WITH max(toInteger(substring(a.accId, 1))) AS zadnji
RETURN 'a' + right('000' + toString(coalesce(zadnji, 0) + 1), 3) AS prijedlog;


// ============================================================================
//  2. KORISNICI I REZERVACIJE — CRUD SUČELJE 2
// ============================================================================

// ----------------------------------------------------------------------------
//  Popis korisnika s brojem rezervacija.
//  Korisnik bez rezervacija (hladni start) mora ostati u popisu, pa se
//  koristi OPTIONAL MATCH.
// ----------------------------------------------------------------------------
// @upit: korisnici_popis
MATCH (u:User)
OPTIONAL MATCH (u)-[b:BOOKED]->()
RETURN u.userId          AS id,
       u.name            AS ime,
       u.email           AS email,
       coalesce(u.city, '—') AS grad,
       count(b)          AS rezervacija
ORDER BY u.userId;


// ----------------------------------------------------------------------------
//  Rezervacije jednog korisnika.
//  Podaci se čitaju SA SAME VEZE (b.checkIn, b.nights, ...), što je ključna
//  razlika prema relacijskom modelu, gdje bi rezervacija bila zaseban redak
//  tablice s dva strana ključa.
// ----------------------------------------------------------------------------
// @upit: rezervacije_korisnika
MATCH (u:User {userId: $userId})-[b:BOOKED]->(a:Accommodation)
OPTIONAL MATCH (a)-[:LOCATED_IN]->(l:Location)
RETURN b.bookingId          AS rezervacija,
       a.accId              AS smjestajId,
       a.name               AS smjestaj,
       coalesce(l.city, '—') AS grad,
       b.checkIn            AS dolazak,
       b.checkOut           AS odlazak,
       b.nights             AS noci,
       b.guests             AS gosti,
       b.totalPrice         AS cijena,
       b.status             AS status
ORDER BY b.checkIn DESC;


// ----------------------------------------------------------------------------
//  Dohvat jedne rezervacije za uređivanje.
// ----------------------------------------------------------------------------
// @upit: rezervacija_jedna
MATCH (u:User)-[b:BOOKED {bookingId: $bookingId}]->(a:Accommodation)
RETURN b.bookingId  AS id,
       u.userId     AS korisnikId,
       a.accId      AS smjestajId,
       b.checkIn    AS dolazak,
       b.checkOut   AS odlazak,
       b.nights     AS noci,
       b.guests     AS gosti,
       b.totalPrice AS cijena,
       b.status     AS status;


// ----------------------------------------------------------------------------
//  CREATE — nova rezervacija kao VEZA sa svojstvima.
//  Između istog korisnika i istog smještaja smije postojati više paralelnih
//  veza (isti apartman u više navrata), pa se koristi CREATE, a ne MERGE.
// ----------------------------------------------------------------------------
// @upit: rezervacija_stvori
MATCH (u:User {userId: $userId}), (a:Accommodation {accId: $accId})
CREATE (u)-[b:BOOKED {bookingId: $bookingId}]->(a)
SET b.checkIn    = date($dolazak),
    b.checkOut   = date($odlazak),
    b.nights     = $noci,
    b.guests     = $gosti,
    b.totalPrice = $cijena,
    b.status     = $status,
    b.bookedAt   = datetime()
RETURN b.bookingId AS id;


// ----------------------------------------------------------------------------
//  UPDATE — izmjena svojstava veze.
//  Obrazac ()-[b:BOOKED {...}]->() pokazuje da se veza može dohvatiti
//  neovisno o čvorovima koje povezuje.
// ----------------------------------------------------------------------------
// @upit: rezervacija_azuriraj
MATCH ()-[b:BOOKED {bookingId: $bookingId}]->()
SET b.checkIn    = date($dolazak),
    b.checkOut   = date($odlazak),
    b.nights     = $noci,
    b.guests     = $gosti,
    b.totalPrice = $cijena,
    b.status     = $status
RETURN b.bookingId AS id;


// ----------------------------------------------------------------------------
//  DELETE — brisanje rezervacije.
//  Briše se samo veza; oba čvora ostaju netaknuta. Za razliku od brisanja
//  čvora, ovdje DETACH nije potreban jer veza nema vlastitih veza.
// ----------------------------------------------------------------------------
// @upit: rezervacija_obrisi
MATCH ()-[b:BOOKED {bookingId: $bookingId}]->()
DELETE b;


// ----------------------------------------------------------------------------
//  Prijedlog sljedećeg identifikatora rezervacije (b001, b002, ...).
// ----------------------------------------------------------------------------
// @upit: rezervacija_sljedeci_id
MATCH ()-[b:BOOKED]->()
WHERE b.bookingId STARTS WITH 'b'
WITH max(toInteger(substring(b.bookingId, 1))) AS zadnji
RETURN 'b' + right('000' + toString(coalesce(zadnji, 0) + 1), 3) AS prijedlog;


// ============================================================================
//  3. PRETRAGA
// ============================================================================

// ----------------------------------------------------------------------------
//  Pretraga po ključnim riječima kroz full-text indeks.
//  Za razliku od filtriranja po točnoj vrijednosti, ovdje se pretražuje
//  slobodan tekst u nazivu i opisu, a rezultat nosi ocjenu relevantnosti.
// ----------------------------------------------------------------------------
// @upit: pretraga_fulltext
CALL db.index.fulltext.queryNodes('accommodationSearch', $pojam)
YIELD node, score
OPTIONAL MATCH (node)-[:LOCATED_IN]->(l:Location)
RETURN node.accId               AS id,
       node.name                AS naziv,
       node.type                AS tip,
       coalesce(l.city, '—')    AS grad,
       node.pricePerNight       AS cijena,
       coalesce(node.avgRating, 0) AS ocjena,
       round(score, 3)          AS relevantnost,
       coalesce(node.description, '') AS opis
ORDER BY score DESC
LIMIT 20;


// ============================================================================
//  4. POMOĆNI UPITI ZA SUČELJA
// ============================================================================

// ----------------------------------------------------------------------------
//  Popis lokacija za padajući izbornik.
// ----------------------------------------------------------------------------
// @upit: lokacije_popis
MATCH (l:Location)
RETURN l.locationId          AS id,
       l.city                AS grad,
       coalesce(l.region, '—') AS regija,
       l.country             AS drzava
ORDER BY l.city;


// ----------------------------------------------------------------------------
//  Popis gradova za filtar pretrage.
// ----------------------------------------------------------------------------
// @upit: gradovi_popis
MATCH (l:Location)
RETURN DISTINCT l.city AS grad
ORDER BY grad;


// ----------------------------------------------------------------------------
//  Zbirni pokazatelji za početnu stranicu aplikacije.
// ----------------------------------------------------------------------------
// @upit: statistika
MATCH (u:User)
WITH count(u) AS korisnika
MATCH (a:Accommodation)
WITH korisnika, count(a) AS smjestaja
MATCH (l:Location)
WITH korisnika, smjestaja, count(l) AS lokacija
OPTIONAL MATCH ()-[b:BOOKED]->()
WITH korisnika, smjestaja, lokacija, count(b) AS rezervacija
OPTIONAL MATCH ()-[r:REVIEWED]->()
RETURN korisnika, smjestaja, lokacija, rezervacija, count(r) AS recenzija;


// ----------------------------------------------------------------------------
//  Ponovni izračun izvedenog svojstva avgRating.
//  Poziva se nakon svake izmjene recenzija. Denormalizirano svojstvo mora se
//  održavati u aplikacijskom sloju — to je cijena koju plaćamo za brzinu
//  sortiranja po ocjeni (v. Model_podataka.md, odjeljak 5.3).
// ----------------------------------------------------------------------------
// @upit: osvjezi_avg_rating
MATCH (a:Accommodation)
OPTIONAL MATCH (a)<-[r:REVIEWED]-()
WITH a, round(avg(r.rating), 2) AS prosjek
SET a.avgRating = prosjek
RETURN count(a) AS azurirano;
