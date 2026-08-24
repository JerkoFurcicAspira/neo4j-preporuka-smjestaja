// ============================================================================
//  01_shema_constraints.cypher
//  Ograničenja (constraints) i indeksi
// ----------------------------------------------------------------------------
//  Završni rad: Implementacija Neo4j baze podataka za aplikaciju
//               za preporuku smještaja
//  Kandidat: Jerko Furčić | Faza 1
// ----------------------------------------------------------------------------
//  POKRETANJE: kopiraj cijeli sadržaj u Neo4j Browser i pokreni.
//  Skripta je idempotentna (IF NOT EXISTS) — može se pokrenuti više puta.
//
//  OPSEG OGRANIČENJA — PROJEKTNA ODLUKA
//  Razvojna instanca radi u Enterprise izdanju (Developer licenca uz Neo4j
//  Desktop), pa bi ograničenja postojanja (IS NOT NULL) i složeni ključevi
//  (NODE KEY) tehnički bila dostupna.
//
//  Ova se skripta ipak namjerno ograničava na ograničenja jedinstvenosti
//  (IS UNIQUE), koja podržava i Community izdanje. Razlog je reproducibilnost:
//  rješenje se time može pokrenuti na bilo kojoj Neo4j instalaciji, bez
//  licencnih uvjeta. Obaveznost svojstava provodi se u aplikacijskom sloju
//  (Python), pri unosu podataka kroz CRUD sučelja.
//
//  Enterprise varijanta ograničenja izdvojena je u skriptu
//  01b_enterprise_constraints.cypher, koja NIJE dio osnovnog rješenja
//  i služi isključivo za usporedbu u pisanom dijelu rada.
// ============================================================================


// ============================================================================
//  1. OGRANIČENJA JEDINSTVENOSTI
//  Svaki poslovni identifikator mora biti jedinstven. Uz ograničenje
//  jedinstvenosti Neo4j automatski kreira i indeks nad tim svojstvom,
//  pa ga nije potrebno posebno definirati.
// ============================================================================

CREATE CONSTRAINT user_id_unique IF NOT EXISTS
FOR (u:User) REQUIRE u.userId IS UNIQUE;

CREATE CONSTRAINT user_email_unique IF NOT EXISTS
FOR (u:User) REQUIRE u.email IS UNIQUE;

CREATE CONSTRAINT accommodation_id_unique IF NOT EXISTS
FOR (a:Accommodation) REQUIRE a.accId IS UNIQUE;

CREATE CONSTRAINT location_id_unique IF NOT EXISTS
FOR (l:Location) REQUIRE l.locationId IS UNIQUE;


// ============================================================================
//  2. INDEKSI ZA PRETRAGU
//  Sučelje za pretraživanje filtrira po cijeni, tipu, kapacitetu i gradu.
//  Bez indeksa Neo4j bi za svaki filtar prolazio sve čvorove te oznake
//  (label scan); s indeksom pristupa samo relevantnom podskupu.
// ============================================================================

// Raspon cijena — koristi se u upitima s uvjetom pricePerNight <= $max
CREATE INDEX accommodation_price IF NOT EXISTS
FOR (a:Accommodation) ON (a.pricePerNight);

// Tip smještaja — filtar "prikaži samo apartmane"
CREATE INDEX accommodation_type IF NOT EXISTS
FOR (a:Accommodation) ON (a.type);

// Kapacitet — filtar "smještaj za najmanje N osoba"
CREATE INDEX accommodation_capacity IF NOT EXISTS
FOR (a:Accommodation) ON (a.capacity);

// Grad — najčešći ulazni filtar pretrage
CREATE INDEX location_city IF NOT EXISTS
FOR (l:Location) ON (l.city);

// Složeni indeks: tip + cijena.
// Koristan kada se oba filtra primjenjuju istovremeno, što je u sučelju
// pretrage uobičajen slučaj.
CREATE INDEX accommodation_type_price IF NOT EXISTS
FOR (a:Accommodation) ON (a.type, a.pricePerNight);


// ============================================================================
//  3. INDEKS NAD SVOJSTVOM VEZE
//  Neo4j 5 podržava indekse nad svojstvima veza. Ovaj indeks ubrzava
//  upite koji traže rezervacije u zadanom vremenskom razdoblju.
// ============================================================================

CREATE INDEX booked_checkin IF NOT EXISTS
FOR ()-[b:BOOKED]-() ON (b.checkIn);


// ============================================================================
//  4. FULL-TEXT INDEKS
//  Omogućuje pretragu po ključnim riječima u nazivu i opisu smještaja.
//  Poziva se procedurom, a ne uobičajenim MATCH obrascem:
//
//    CALL db.index.fulltext.queryNodes('accommodationSearch', 'bazen more')
//    YIELD node, score
//    RETURN node.name, score ORDER BY score DESC
// ============================================================================

CREATE FULLTEXT INDEX accommodationSearch IF NOT EXISTS
FOR (a:Accommodation) ON EACH [a.name, a.description];


// ============================================================================
//  5. PROVJERA
//  Pokreni odvojeno nakon gornjih naredbi kako bi se potvrdilo
//  da su svi objekti sheme kreirani.
// ============================================================================

// SHOW CONSTRAINTS;
// SHOW INDEXES;
