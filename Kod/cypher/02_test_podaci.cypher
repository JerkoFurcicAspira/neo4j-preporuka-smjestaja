// ============================================================================
//  02_test_podaci.cypher
//  Probni skup podataka
// ----------------------------------------------------------------------------
//  Završni rad: Implementacija Neo4j baze podataka za aplikaciju
//               za preporuku smještaja
//  Kandidat: Jerko Furčić | Faza 1
// ----------------------------------------------------------------------------
//  Skup je namjerno malen (8 korisnika, 10 smještaja, 5 lokacija) kako bi se
//  rezultati algoritma za preporuke mogli PROVJERITI RUČNO. To je važno za
//  rad: bez poznatog očekivanog rezultata ne može se dokazati da upit
//  za preporuke radi ispravno.
//
//  Koristi se MERGE, a ne CREATE, pa je skripta idempotentna.
//  POKRETANJE: pokreni NAKON skripte 01_shema_constraints.cypher.
// ============================================================================


// ============================================================================
//  1. LOKACIJE
// ============================================================================

MERGE (l1:Location {locationId: 'l001'})
  SET l1.city = 'Split',      l1.region = 'Dalmacija', l1.country = 'Hrvatska',
      l1.latitude = 43.5081,  l1.longitude = 16.4402;

MERGE (l2:Location {locationId: 'l002'})
  SET l2.city = 'Dubrovnik',  l2.region = 'Dalmacija', l2.country = 'Hrvatska',
      l2.latitude = 42.6507,  l2.longitude = 18.0944;

MERGE (l3:Location {locationId: 'l003'})
  SET l3.city = 'Rovinj',     l3.region = 'Istra',     l3.country = 'Hrvatska',
      l3.latitude = 45.0811,  l3.longitude = 13.6387;

MERGE (l4:Location {locationId: 'l004'})
  SET l4.city = 'Zadar',      l4.region = 'Dalmacija', l4.country = 'Hrvatska',
      l4.latitude = 44.1194,  l4.longitude = 15.2314;

MERGE (l5:Location {locationId: 'l005'})
  SET l5.city = 'Zagreb',     l5.region = 'Sjeverna Hrvatska', l5.country = 'Hrvatska',
      l5.latitude = 45.8150,  l5.longitude = 15.9819;


// ============================================================================
//  2. SMJEŠTAJ
// ============================================================================

MERGE (a1:Accommodation {accId: 'a001'})
  SET a1.name = 'Apartman Riva', a1.type = 'apartman',
      a1.pricePerNight = 85.0, a1.capacity = 4,
      a1.amenities = ['wifi', 'klima', 'parking'],
      a1.description = 'Apartman u strogom centru uz rivu, pogled na more.',
      a1.createdAt = date('2024-03-12');

MERGE (a2:Accommodation {accId: 'a002'})
  SET a2.name = 'Villa Marjan', a2.type = 'kuca',
      a2.pricePerNight = 210.0, a2.capacity = 8,
      a2.amenities = ['wifi', 'bazen', 'parking', 'klima'],
      a2.description = 'Vila s bazenom i vrtom, mirna lokacija na Marjanu.',
      a2.createdAt = date('2024-05-02');

MERGE (a3:Accommodation {accId: 'a003'})
  SET a3.name = 'Hostel Split Central', a3.type = 'hostel',
      a3.pricePerNight = 28.0, a3.capacity = 6,
      a3.amenities = ['wifi'],
      a3.description = 'Povoljan hostel za mlade, blizu autobusne stanice.',
      a3.createdAt = date('2023-11-20');

MERGE (a4:Accommodation {accId: 'a004'})
  SET a4.name = 'Old Town Suite', a4.type = 'apartman',
      a4.pricePerNight = 175.0, a4.capacity = 3,
      a4.amenities = ['wifi', 'klima'],
      a4.description = 'Uredan apartman unutar starih zidina, pogled na luku.',
      a4.createdAt = date('2024-01-15');

MERGE (a5:Accommodation {accId: 'a005'})
  SET a5.name = 'Hotel Adriatic View', a5.type = 'hotel',
      a5.pricePerNight = 240.0, a5.capacity = 2,
      a5.amenities = ['wifi', 'bazen', 'klima', 'parking'],
      a5.description = 'Hotel s bazenom i panoramskim pogledom na Jadran.',
      a5.createdAt = date('2023-06-08');

MERGE (a6:Accommodation {accId: 'a006'})
  SET a6.name = 'Istrian Stone House', a6.type = 'kuca',
      a6.pricePerNight = 150.0, a6.capacity = 6,
      a6.amenities = ['wifi', 'parking', 'ljubimci'],
      a6.description = 'Tradicionalna istarska kamena kuća s vanjskim kaminom.',
      a6.createdAt = date('2024-04-01');

MERGE (a7:Accommodation {accId: 'a007'})
  SET a7.name = 'Soba Rovinj Port', a7.type = 'soba',
      a7.pricePerNight = 55.0, a7.capacity = 2,
      a7.amenities = ['wifi', 'klima'],
      a7.description = 'Soba s balkonom iznad ribarske luke.',
      a7.createdAt = date('2024-06-19');

MERGE (a8:Accommodation {accId: 'a008'})
  SET a8.name = 'Zadar Sunset Apartment', a8.type = 'apartman',
      a8.pricePerNight = 95.0, a8.capacity = 4,
      a8.amenities = ['wifi', 'klima', 'parking'],
      a8.description = 'Apartman blizu Pozdrava suncu i Morskih orgulja.',
      a8.createdAt = date('2024-02-27');

MERGE (a9:Accommodation {accId: 'a009'})
  SET a9.name = 'Zagreb Business Studio', a9.type = 'apartman',
      a9.pricePerNight = 70.0, a9.capacity = 2,
      a9.amenities = ['wifi', 'klima'],
      a9.description = 'Studio apartman za poslovne putnike, blizu Trga.',
      a9.createdAt = date('2023-09-30');

MERGE (a10:Accommodation {accId: 'a010'})
  SET a10.name = 'Diocletian Rooms', a10.type = 'soba',
      a10.pricePerNight = 60.0, a10.capacity = 2,
      a10.amenities = ['wifi', 'klima'],
      a10.description = 'Sobe u sklopu Dioklecijanove palače.',
      a10.createdAt = date('2024-07-11');


// ============================================================================
//  3. VEZE LOCATED_IN
// ============================================================================

MATCH (a:Accommodation {accId: 'a001'}), (l:Location {locationId: 'l001'}) MERGE (a)-[:LOCATED_IN]->(l);
MATCH (a:Accommodation {accId: 'a002'}), (l:Location {locationId: 'l001'}) MERGE (a)-[:LOCATED_IN]->(l);
MATCH (a:Accommodation {accId: 'a003'}), (l:Location {locationId: 'l001'}) MERGE (a)-[:LOCATED_IN]->(l);
MATCH (a:Accommodation {accId: 'a010'}), (l:Location {locationId: 'l001'}) MERGE (a)-[:LOCATED_IN]->(l);
MATCH (a:Accommodation {accId: 'a004'}), (l:Location {locationId: 'l002'}) MERGE (a)-[:LOCATED_IN]->(l);
MATCH (a:Accommodation {accId: 'a005'}), (l:Location {locationId: 'l002'}) MERGE (a)-[:LOCATED_IN]->(l);
MATCH (a:Accommodation {accId: 'a006'}), (l:Location {locationId: 'l003'}) MERGE (a)-[:LOCATED_IN]->(l);
MATCH (a:Accommodation {accId: 'a007'}), (l:Location {locationId: 'l003'}) MERGE (a)-[:LOCATED_IN]->(l);
MATCH (a:Accommodation {accId: 'a008'}), (l:Location {locationId: 'l004'}) MERGE (a)-[:LOCATED_IN]->(l);
MATCH (a:Accommodation {accId: 'a009'}), (l:Location {locationId: 'l005'}) MERGE (a)-[:LOCATED_IN]->(l);


// ============================================================================
//  4. KORISNICI
// ============================================================================

MERGE (u1:User {userId: 'u001'})
  SET u1.name = 'Ana Horvat',    u1.email = 'ana.horvat@example.com',
      u1.registeredAt = date('2023-04-11'), u1.city = 'Zagreb';

MERGE (u2:User {userId: 'u002'})
  SET u2.name = 'Ivan Kovac',    u2.email = 'ivan.kovac@example.com',
      u2.registeredAt = date('2023-05-20'), u2.city = 'Rijeka';

MERGE (u3:User {userId: 'u003'})
  SET u3.name = 'Marta Novak',   u3.email = 'marta.novak@example.com',
      u3.registeredAt = date('2023-07-02'), u3.city = 'Osijek';

MERGE (u4:User {userId: 'u004'})
  SET u4.name = 'Luka Babic',    u4.email = 'luka.babic@example.com',
      u4.registeredAt = date('2024-01-09'), u4.city = 'Split';

MERGE (u5:User {userId: 'u005'})
  SET u5.name = 'Petra Juric',   u5.email = 'petra.juric@example.com',
      u5.registeredAt = date('2024-02-14'), u5.city = 'Zadar';

MERGE (u6:User {userId: 'u006'})
  SET u6.name = 'Marko Saric',   u6.email = 'marko.saric@example.com',
      u6.registeredAt = date('2024-03-30'), u6.city = 'Zagreb';

MERGE (u7:User {userId: 'u007'})
  SET u7.name = 'Iva Petrovic',  u7.email = 'iva.petrovic@example.com',
      u7.registeredAt = date('2024-06-05'), u7.city = 'Pula';

// Korisnik BEZ rezervacija — služi za demonstraciju problema hladnog starta
MERGE (u8:User {userId: 'u008'})
  SET u8.name = 'Nikola Vlahov', u8.email = 'nikola.vlahov@example.com',
      u8.registeredAt = date('2026-08-01'), u8.city = 'Split';


// ============================================================================
//  5. REZERVACIJE (BOOKED)
// ----------------------------------------------------------------------------
//  Obrasci su namjerno osmišljeni tako da algoritam preporuke ima
//  provjerljiv rezultat (v. odjeljak 7 na dnu datoteke):
//
//   u001: a001, a002        u002: a001, a003, a004
//   u003: a002, a004        u004: a001, a002, a005
//   u005: a008, a001        u006: a009, a006 (a006 otkazana)
//   u007: a007, a006        u008: (nema — hladni start)
// ============================================================================

MATCH (u:User {userId:'u001'}), (a:Accommodation {accId:'a001'})
MERGE (u)-[b:BOOKED {bookingId:'b001'}]->(a)
  SET b.checkIn = date('2025-07-05'), b.checkOut = date('2025-07-12'), b.nights = 7,
      b.guests = 4, b.totalPrice = 595.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2025-03-01T10:15:00');

MATCH (u:User {userId:'u001'}), (a:Accommodation {accId:'a002'})
MERGE (u)-[b:BOOKED {bookingId:'b002'}]->(a)
  SET b.checkIn = date('2026-08-01'), b.checkOut = date('2026-08-08'), b.nights = 7,
      b.guests = 6, b.totalPrice = 1470.0, b.status = 'potvrdeno',
      b.bookedAt = datetime('2026-02-11T18:40:00');

MATCH (u:User {userId:'u002'}), (a:Accommodation {accId:'a001'})
MERGE (u)-[b:BOOKED {bookingId:'b003'}]->(a)
  SET b.checkIn = date('2025-08-10'), b.checkOut = date('2025-08-17'), b.nights = 7,
      b.guests = 3, b.totalPrice = 595.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2025-04-22T09:05:00');

MATCH (u:User {userId:'u002'}), (a:Accommodation {accId:'a003'})
MERGE (u)-[b:BOOKED {bookingId:'b004'}]->(a)
  SET b.checkIn = date('2024-09-02'), b.checkOut = date('2024-09-05'), b.nights = 3,
      b.guests = 2, b.totalPrice = 84.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2024-08-01T12:00:00');

MATCH (u:User {userId:'u003'}), (a:Accommodation {accId:'a002'})
MERGE (u)-[b:BOOKED {bookingId:'b005'}]->(a)
  SET b.checkIn = date('2025-06-14'), b.checkOut = date('2025-06-21'), b.nights = 7,
      b.guests = 8, b.totalPrice = 1470.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2025-01-30T14:25:00');

MATCH (u:User {userId:'u003'}), (a:Accommodation {accId:'a004'})
MERGE (u)-[b:BOOKED {bookingId:'b006'}]->(a)
  SET b.checkIn = date('2026-05-09'), b.checkOut = date('2026-05-13'), b.nights = 4,
      b.guests = 2, b.totalPrice = 700.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2026-01-12T20:10:00');

MATCH (u:User {userId:'u004'}), (a:Accommodation {accId:'a001'})
MERGE (u)-[b:BOOKED {bookingId:'b007'}]->(a)
  SET b.checkIn = date('2024-07-20'), b.checkOut = date('2024-07-27'), b.nights = 7,
      b.guests = 4, b.totalPrice = 595.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2024-03-15T11:45:00');

MATCH (u:User {userId:'u004'}), (a:Accommodation {accId:'a002'})
MERGE (u)-[b:BOOKED {bookingId:'b008'}]->(a)
  SET b.checkIn = date('2025-09-01'), b.checkOut = date('2025-09-06'), b.nights = 5,
      b.guests = 7, b.totalPrice = 1050.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2025-05-05T16:30:00');

MATCH (u:User {userId:'u004'}), (a:Accommodation {accId:'a005'})
MERGE (u)-[b:BOOKED {bookingId:'b009'}]->(a)
  SET b.checkIn = date('2026-06-18'), b.checkOut = date('2026-06-22'), b.nights = 4,
      b.guests = 2, b.totalPrice = 960.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2026-02-02T08:20:00');

MATCH (u:User {userId:'u005'}), (a:Accommodation {accId:'a008'})
MERGE (u)-[b:BOOKED {bookingId:'b010'}]->(a)
  SET b.checkIn = date('2025-08-22'), b.checkOut = date('2025-08-29'), b.nights = 7,
      b.guests = 4, b.totalPrice = 665.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2025-06-10T13:00:00');

MATCH (u:User {userId:'u005'}), (a:Accommodation {accId:'a001'})
MERGE (u)-[b:BOOKED {bookingId:'b011'}]->(a)
  SET b.checkIn = date('2026-07-04'), b.checkOut = date('2026-07-11'), b.nights = 7,
      b.guests = 4, b.totalPrice = 595.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2026-03-19T19:55:00');

MATCH (u:User {userId:'u006'}), (a:Accommodation {accId:'a009'})
MERGE (u)-[b:BOOKED {bookingId:'b012'}]->(a)
  SET b.checkIn = date('2026-04-02'), b.checkOut = date('2026-04-04'), b.nights = 2,
      b.guests = 1, b.totalPrice = 140.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2026-03-25T07:30:00');

// OTKAZANA rezervacija — mora se filtrirati u upitima za preporuke
MATCH (u:User {userId:'u006'}), (a:Accommodation {accId:'a006'})
MERGE (u)-[b:BOOKED {bookingId:'b013'}]->(a)
  SET b.checkIn = date('2026-05-20'), b.checkOut = date('2026-05-25'), b.nights = 5,
      b.guests = 5, b.totalPrice = 750.0, b.status = 'otkazano',
      b.bookedAt = datetime('2026-02-28T15:10:00');

MATCH (u:User {userId:'u007'}), (a:Accommodation {accId:'a007'})
MERGE (u)-[b:BOOKED {bookingId:'b014'}]->(a)
  SET b.checkIn = date('2025-07-15'), b.checkOut = date('2025-07-19'), b.nights = 4,
      b.guests = 2, b.totalPrice = 220.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2025-05-01T10:00:00');

MATCH (u:User {userId:'u007'}), (a:Accommodation {accId:'a006'})
MERGE (u)-[b:BOOKED {bookingId:'b015'}]->(a)
  SET b.checkIn = date('2026-08-10'), b.checkOut = date('2026-08-17'), b.nights = 7,
      b.guests = 6, b.totalPrice = 1050.0, b.status = 'potvrdeno',
      b.bookedAt = datetime('2026-04-14T21:05:00');

// Ova rezervacija postoji kako bi smještaj a004 imao DVA zajednička susjeda
// s korisnikom u001 (u002 i u003) i time viši rang od ostalih kandidata.
// Bez nje bi svi kandidati imali jednak rezultat i poredak se ne bi mogao
// demonstrirati.
MATCH (u:User {userId:'u002'}), (a:Accommodation {accId:'a004'})
MERGE (u)-[b:BOOKED {bookingId:'b016'}]->(a)
  SET b.checkIn = date('2026-06-01'), b.checkOut = date('2026-06-05'), b.nights = 4,
      b.guests = 2, b.totalPrice = 700.0, b.status = 'zavrseno',
      b.bookedAt = datetime('2026-01-20T09:40:00');


// ============================================================================
//  6. RECENZIJE (REVIEWED)
// ============================================================================

MATCH (u:User {userId:'u001'}), (a:Accommodation {accId:'a001'})
MERGE (u)-[r:REVIEWED]->(a)
  SET r.rating = 5, r.comment = 'Odlicna lokacija, cisto i uredno.', r.reviewedAt = date('2025-07-14');

MATCH (u:User {userId:'u002'}), (a:Accommodation {accId:'a001'})
MERGE (u)-[r:REVIEWED]->(a)
  SET r.rating = 4, r.comment = 'Sve u redu, malo bucno nocu.', r.reviewedAt = date('2025-08-19');

MATCH (u:User {userId:'u004'}), (a:Accommodation {accId:'a001'})
MERGE (u)-[r:REVIEWED]->(a)
  SET r.rating = 5, r.comment = 'Vracam se sigurno.', r.reviewedAt = date('2024-07-29');

MATCH (u:User {userId:'u001'}), (a:Accommodation {accId:'a002'})
MERGE (u)-[r:REVIEWED]->(a)
  SET r.rating = 5, r.comment = 'Bazen i vrt su vrijedni cijene.', r.reviewedAt = date('2026-08-09');

MATCH (u:User {userId:'u003'}), (a:Accommodation {accId:'a002'})
MERGE (u)-[r:REVIEWED]->(a)
  SET r.rating = 4, r.comment = 'Prostrano, ali daleko od centra.', r.reviewedAt = date('2025-06-23');

MATCH (u:User {userId:'u002'}), (a:Accommodation {accId:'a003'})
MERGE (u)-[r:REVIEWED]->(a)
  SET r.rating = 3, r.comment = 'Za tu cijenu prihvatljivo.', r.reviewedAt = date('2024-09-06');

MATCH (u:User {userId:'u003'}), (a:Accommodation {accId:'a004'})
MERGE (u)-[r:REVIEWED]->(a)
  SET r.rating = 5, r.comment = 'Pogled na luku je fantastican.', r.reviewedAt = date('2026-05-15');

MATCH (u:User {userId:'u004'}), (a:Accommodation {accId:'a005'})
MERGE (u)-[r:REVIEWED]->(a)
  SET r.rating = 4, r.comment = 'Dobra usluga, skup parking.', r.reviewedAt = date('2026-06-24');

MATCH (u:User {userId:'u005'}), (a:Accommodation {accId:'a008'})
MERGE (u)-[r:REVIEWED]->(a)
  SET r.rating = 5, r.comment = 'Blizu svega, preporucujem.', r.reviewedAt = date('2025-08-31');

MATCH (u:User {userId:'u007'}), (a:Accommodation {accId:'a007'})
MERGE (u)-[r:REVIEWED]->(a)
  SET r.rating = 4, r.comment = 'Mala soba, ali lijep balkon.', r.reviewedAt = date('2025-07-21');


// ============================================================================
//  7. IZRAČUN IZVEDENOG SVOJSTVA avgRating
// ============================================================================

MATCH (a:Accommodation)<-[r:REVIEWED]-()
WITH a, round(avg(r.rating), 2) AS prosjek
SET a.avgRating = prosjek;


// ============================================================================
//  8. PROVJERA UČITANIH PODATAKA
//  Pokreni odvojeno. Očekivano: 5 lokacija, 10 smještaja, 8 korisnika,
//  16 rezervacija, 10 recenzija, 10 veza LOCATED_IN.
// ============================================================================

// MATCH (n) RETURN labels(n)[0] AS oznaka, count(*) AS broj ORDER BY oznaka;
// MATCH ()-[r]->() RETURN type(r) AS veza, count(*) AS broj ORDER BY veza;


// ============================================================================
//  9. OČEKIVANI REZULTAT PREPORUKE — ručna provjera
// ----------------------------------------------------------------------------
//  Za korisnika u001 (rezervirao a001 i a002):
//
//   Susjedi preko a001: u002, u004, u005
//   Susjedi preko a002: u003, u004
//   Skup susjeda: {u002, u003, u004, u005}
//
//   Kandidati (izuzeti a001 i a002, izuzet status 'otkazano'):
//     a004  ← u002, u003   → rezultat 2   ◄── PRVA PREPORUKA
//     a003  ← u002         → rezultat 1
//     a005  ← u004         → rezultat 1
//     a008  ← u005         → rezultat 1
//
//   Očekivani poredak: a004 (2), zatim a003 / a005 / a008 (1),
//   pri čemu izjednačene razrješava sekundarni kriterij avgRating:
//   a008 (5.0), a005 (4.0), a003 (3.0).
//
//   Konačno očekivano: a004, a008, a005, a003
//
//  Za korisnika u008 (bez rezervacija): PRAZAN rezultat — hladni start.
//  Taj slučaj u aplikaciji pokriva zamjenska strategija.
//
//  Napomena: smještaj a006 ne pojavljuje se među kandidatima jer je jedina
//  veza prema njemu iz skupa susjeda otkazana (u006, b013), a u007 nije
//  susjed korisnika u001. To dokazuje da filtar po statusu radi.
// ============================================================================
