// ============================================================================
//  01b_enterprise_constraints.cypher
//  Ograničenja postojanja — ENTERPRISE VARIJANTA (nije dio rješenja)
// ----------------------------------------------------------------------------
//  Završni rad: Implementacija Neo4j baze podataka za aplikaciju
//               za preporuku smještaja
//  Kandidat: Jerko Furčić | Faza 2
// ----------------------------------------------------------------------------
//  SVRHA
//  Ova skripta NIJE dio osnovnog rješenja i ne pokreće se u sklopu redovnog
//  postavljanja baze. Služi isključivo kao usporedni materijal za pisani dio
//  rada: pokazuje što bi baza mogla preuzeti na sebe kada se ne bi primjenjivalo
//  ograničenje na podskup podržan u Community izdanju.
//
//  Osnovno rješenje (01_shema_constraints.cypher) namjerno koristi samo
//  ograničenja jedinstvenosti (IS UNIQUE), radi reproducibilnosti na bilo kojoj
//  Neo4j instalaciji. Obaveznost svojstava ondje se provodi u aplikacijskom
//  sloju (Python), pri unosu podataka kroz CRUD sučelja.
//
//  IZDANJE
//  Naredbe u ovoj skripti rade ISKLJUČIVO na Enterprise izdanju. Na Community
//  izdanju pokretanje završava greškom oblika:
//    "Property existence constraint requires Neo4j Enterprise Edition"
//
//  Razvojna instanca ovog rada (Neo4j Desktop, Developer licenca) radi u
//  Enterprise izdanju, pa se skripta može pokrenuti radi demonstracije.
//
//  UPOZORENJE
//  Ako se skripta pokrene nad bazom koja već sadrži nepotpune podatke,
//  kreiranje ograničenja NEĆE uspjeti dok se ti podaci ne isprave.
//  Skripta je idempotentna (IF NOT EXISTS).
// ============================================================================


// ============================================================================
//  1. OGRANIČENJA POSTOJANJA NAD ČVOROVIMA
//  Obavezna svojstva prema modelu podataka (Model_podataka.md, odjeljak 2).
//  Jamče da svojstvo postoji i da nije null, neovisno o tome kojim je putem
//  podatak unesen — kroz aplikaciju ili izravnim upitom u Neo4j Browseru.
// ============================================================================

// --- User -------------------------------------------------------------------
CREATE CONSTRAINT user_name_exists IF NOT EXISTS
FOR (u:User) REQUIRE u.name IS NOT NULL;

CREATE CONSTRAINT user_email_exists IF NOT EXISTS
FOR (u:User) REQUIRE u.email IS NOT NULL;

CREATE CONSTRAINT user_registered_exists IF NOT EXISTS
FOR (u:User) REQUIRE u.registeredAt IS NOT NULL;

// --- Accommodation ----------------------------------------------------------
CREATE CONSTRAINT accommodation_name_exists IF NOT EXISTS
FOR (a:Accommodation) REQUIRE a.name IS NOT NULL;

CREATE CONSTRAINT accommodation_type_exists IF NOT EXISTS
FOR (a:Accommodation) REQUIRE a.type IS NOT NULL;

CREATE CONSTRAINT accommodation_price_exists IF NOT EXISTS
FOR (a:Accommodation) REQUIRE a.pricePerNight IS NOT NULL;

CREATE CONSTRAINT accommodation_capacity_exists IF NOT EXISTS
FOR (a:Accommodation) REQUIRE a.capacity IS NOT NULL;

CREATE CONSTRAINT accommodation_created_exists IF NOT EXISTS
FOR (a:Accommodation) REQUIRE a.createdAt IS NOT NULL;

// --- Location ---------------------------------------------------------------
CREATE CONSTRAINT location_city_exists IF NOT EXISTS
FOR (l:Location) REQUIRE l.city IS NOT NULL;

CREATE CONSTRAINT location_country_exists IF NOT EXISTS
FOR (l:Location) REQUIRE l.country IS NOT NULL;


// ============================================================================
//  2. OGRANIČENJA POSTOJANJA NAD SVOJSTVIMA VEZA
//  Enterprise izdanje dopušta ograničenja i nad vezama, ne samo nad čvorovima.
//  To je mogućnost koju relacijski model nema u istom obliku: ondje bi
//  rezervacija bila zaseban redak tablice, pa bi se pravilo odnosilo na tablicu,
//  a ne na sam odnos.
// ============================================================================

CREATE CONSTRAINT booked_id_exists IF NOT EXISTS
FOR ()-[b:BOOKED]-() REQUIRE b.bookingId IS NOT NULL;

CREATE CONSTRAINT booked_checkin_exists IF NOT EXISTS
FOR ()-[b:BOOKED]-() REQUIRE b.checkIn IS NOT NULL;

CREATE CONSTRAINT booked_checkout_exists IF NOT EXISTS
FOR ()-[b:BOOKED]-() REQUIRE b.checkOut IS NOT NULL;

CREATE CONSTRAINT reviewed_rating_exists IF NOT EXISTS
FOR ()-[r:REVIEWED]-() REQUIRE r.rating IS NOT NULL;


// ============================================================================
//  3. ČVORNI KLJUČ (NODE KEY) — primjer
//  Objedinjuje postojanje i jedinstvenost nad kombinacijom svojstava.
//  Ovdje: par (grad, država) mora biti jedinstven, čime se sprječava
//  dvostruki unos iste lokacije pod različitim identifikatorom.
// ============================================================================

CREATE CONSTRAINT location_city_country_key IF NOT EXISTS
FOR (l:Location) REQUIRE (l.city, l.country) IS NODE KEY;


// ============================================================================
//  4. PROVJERA I UKLANJANJE
//  Pregled svih ograničenja:
//    SHOW CONSTRAINTS;
//
//  Uklanjanje pojedinog ograničenja (npr. radi povratka na Community podskup):
//    DROP CONSTRAINT user_name_exists IF EXISTS;
// ============================================================================
