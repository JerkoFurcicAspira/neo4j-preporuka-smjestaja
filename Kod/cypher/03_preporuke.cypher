// ============================================================================
//  03_preporuke.cypher
//  Upiti za sustav preporuka — kolaborativno filtriranje
// ----------------------------------------------------------------------------
//  Završni rad: Implementacija Neo4j baze podataka za aplikaciju
//               za preporuku smještaja
//  Kandidat: Jerko Furčić | priprema za Fazu 2
// ----------------------------------------------------------------------------
//  Ova datoteka nastala je u Fazi 1 kako bi se MODEL VERIFICIRAO nasuprot
//  upitima koje mora podržati. Upiti se detaljno testiraju i optimiziraju
//  u Fazi 2.
//
//  Parametri se u Neo4j Browseru postavljaju naredbom:
//    :param userId => 'u001'
//
//  OZNAKE "@upit:" ISPRED SVAKOG UPITA
//  Aplikacija (Kod/baza.py) učitava upite iz ove datoteke po imenu, umjesto da
//  ih prepisuje u Python kod. Time postoji samo jedan izvor istine: upit koji
//  je dokumentiran u radu doslovno je onaj koji aplikacija izvršava.
//  Oznake su obični Cypher komentari i ne utječu na izvršavanje.
// ============================================================================


// ============================================================================
//  UPIT 1 — OSNOVNO KOLABORATIVNO FILTRIRANJE
// ----------------------------------------------------------------------------
//  Logika: "Korisnici koji su rezervirali isto što i ja, rezervirali su i X."
//
//  Obrazac se čita zdesna nalijevo kao put kroz graf:
//    (ja) -BOOKED-> (smjestaj) <-BOOKED- (drugi) -BOOKED-> (preporuka)
//
//  Ovo je jezgra rada. U relacijskoj bazi isti rezultat zahtijeva
//  trostruko samospajanje tablice rezervacija.
// ============================================================================

// @upit: preporuke_osnovno
MATCH (ja:User {userId: $userId})-[b1:BOOKED]->(zajednicki:Accommodation)
      <-[b2:BOOKED]-(drugi:User)-[b3:BOOKED]->(preporuka:Accommodation)
WHERE ja <> drugi
  AND b1.status <> 'otkazano'          // moje otkazane rezervacije ne govore o ukusu
  AND b2.status <> 'otkazano'
  AND b3.status <> 'otkazano'
  AND NOT (ja)-[:BOOKED]->(preporuka)  // ne preporučuj ono što sam već rezervirao
RETURN preporuka.accId          AS id,
       preporuka.name           AS naziv,
       preporuka.type           AS tip,
       preporuka.pricePerNight  AS cijena,
       preporuka.avgRating      AS ocjena,
       count(DISTINCT drugi)    AS rezultat
ORDER BY rezultat DESC, ocjena DESC
LIMIT 10;


// ============================================================================
//  UPIT 2 — PREPORUKA TEŽINSKI PO OCJENAMA
// ----------------------------------------------------------------------------
//  Nedostatak Upita 1: rezervacija ne znači da se smještaj svidio.
//  Ovaj upit uzima u obzir samo susjede koji su smještaj OCIJENILI
//  s 4 ili 5, pa je signal kvalitetniji.
//
//  Rezultat = suma ocjena koje su susjedi dali preporučenom smještaju.
// ============================================================================

// @upit: preporuke_tezinski
MATCH (ja:User {userId: $userId})-[:BOOKED]->(zajednicki:Accommodation)
      <-[:BOOKED]-(drugi:User)-[r:REVIEWED]->(preporuka:Accommodation)
WHERE ja <> drugi
  AND r.rating >= 4
  AND NOT (ja)-[:BOOKED]->(preporuka)
RETURN preporuka.accId         AS id,
       preporuka.name          AS naziv,
       preporuka.pricePerNight AS cijena,
       count(DISTINCT drugi)   AS brojSusjeda,
       sum(r.rating)           AS rezultat,
       round(avg(r.rating), 2) AS prosjekSusjeda
ORDER BY rezultat DESC
LIMIT 10;


// ============================================================================
//  UPIT 3 — SLIČNOST KORISNIKA (JACCARDOV KOEFICIJENT)
// ----------------------------------------------------------------------------
//  Mjeri koliko su ukusi dvaju korisnika slični:
//
//               |A ∩ B|
//      J(A,B) = ─────────
//               |A ∪ B|
//
//  Gdje su A i B skupovi smještaja koje su korisnici rezervirali.
//  Vrijednost 1.0 znači identičan ukus, 0.0 nikakvo preklapanje.
//
//  Ovaj upit pokazuje da se mjera sličnosti može izračunati čistim
//  Cypherom, bez biblioteke Graph Data Science.
// ============================================================================

// @upit: slicnost_jaccard
MATCH (ja:User {userId: $userId})-[b1:BOOKED]->(a:Accommodation)
WHERE b1.status <> 'otkazano'
WITH ja, collect(DISTINCT a) AS mojSkup

MATCH (drugi:User)-[b2:BOOKED]->(b:Accommodation)
WHERE drugi <> ja AND b2.status <> 'otkazano'
WITH ja, mojSkup, drugi, collect(DISTINCT b) AS njegovSkup

WITH drugi,
     size(mojSkup)   AS velicinaA,
     size(njegovSkup) AS velicinaB,
     size([x IN mojSkup WHERE x IN njegovSkup]) AS presjek
WITH drugi, presjek, (velicinaA + velicinaB - presjek) AS unija
WHERE presjek > 0
RETURN drugi.userId                        AS korisnik,
       drugi.name                          AS ime,
       presjek                             AS zajednicki,
       unija                               AS ukupno,
       round(1.0 * presjek / unija, 3)     AS jaccard
ORDER BY jaccard DESC
LIMIT 10;


// ============================================================================
//  UPIT 4 — ZAMJENSKA STRATEGIJA ZA HLADNI START
// ----------------------------------------------------------------------------
//  Novi korisnik nema rezervacija, pa Upiti 1–3 vraćaju prazan rezultat.
//  U tom slučaju aplikacija prikazuje najbolje ocijenjeni smještaj,
//  po potrebi ograničen na traženi grad.
//
//  Postavi:  :param grad => 'Split'   (ili null za sve gradove)
// ============================================================================

// @upit: hladni_start
MATCH (a:Accommodation)-[:LOCATED_IN]->(l:Location)
WHERE $grad IS NULL OR l.city = $grad
OPTIONAL MATCH (a)<-[r:REVIEWED]-()
WITH a, l, count(r) AS brojOcjena, round(avg(r.rating), 2) AS prosjek
RETURN a.accId              AS id,
       a.name               AS naziv,
       l.city               AS grad,
       a.pricePerNight      AS cijena,
       coalesce(prosjek, 0) AS ocjena,
       brojOcjena
ORDER BY ocjena DESC, brojOcjena DESC
LIMIT 10;


// ============================================================================
//  UPIT 5 — OBRAZLOŽENJE PREPORUKE
// ----------------------------------------------------------------------------
//  Prednost grafovske baze pred klasičnim pristupom: put kroz graf sam je
//  objašnjenje preporuke. Ovaj upit vraća KOJI je korisnik i preko KOJEG
//  smještaja doveo do preporuke, pa aplikacija može prikazati
//  "preporučeno jer su gosti koji su boravili u X također boravili u Y".
//
//  Postavi:  :param preporukaId => 'a004'
// ============================================================================

// @upit: obrazlozenje
MATCH put = (ja:User {userId: $userId})-[:BOOKED]->(zajednicki:Accommodation)
            <-[:BOOKED]-(drugi:User)-[:BOOKED]->(preporuka:Accommodation {accId: $preporukaId})
WHERE ja <> drugi
RETURN zajednicki.name AS preko,
       drugi.name      AS korisnik,
       preporuka.name  AS preporuceno
LIMIT 5;


// ============================================================================
//  UPIT 6 — PRETRAGA S FILTRIMA (sučelje za pretraživanje)
// ----------------------------------------------------------------------------
//  Postavi:
//    :param grad => 'Split'
//    :param maxCijena => 200.0
//    :param minKapacitet => 4
//    :param tip => null
// ============================================================================

// @upit: pretraga_filtri
MATCH (a:Accommodation)-[:LOCATED_IN]->(l:Location)
WHERE ($grad IS NULL         OR l.city = $grad)
  AND ($maxCijena IS NULL    OR a.pricePerNight <= $maxCijena)
  AND ($minKapacitet IS NULL OR a.capacity >= $minKapacitet)
  AND ($tip IS NULL          OR a.type = $tip)
RETURN a.accId              AS id,
       a.name               AS naziv,
       a.type               AS tip,
       l.city               AS grad,
       a.pricePerNight      AS cijena,
       a.capacity           AS kapacitet,
       coalesce(a.avgRating, 0) AS ocjena,
       a.amenities          AS sadrzaj
ORDER BY ocjena DESC, cijena ASC;


// ============================================================================
//  NAPOMENA ZA FAZU 2
//  Za svaki upit pokrenuti PROFILE i zabilježiti broj pristupa bazi
//  (db hits) prije i nakon uvođenja indeksa. Ti brojevi ulaze u rad kao
//  dokaz optimizacije, npr.:
//
//    PROFILE MATCH (a:Accommodation) WHERE a.pricePerNight <= 100 RETURN a;
// ============================================================================
