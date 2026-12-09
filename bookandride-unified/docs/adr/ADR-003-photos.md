# ADR-003: Storing the photos of books and bikes

## Status
Accepted - 2026-11-18

## Context
Books (cover) and bikes need a photo. Three options were considered:

| Option | Database size & backup | Reading a photo | Control over the file | Complexity |
|---|---|---|---|---|
| A. External URL only | tiny | served by a third party | none: the link can break, change or disappear; no upload possible | lowest |
| B. Image in the database (`bytea` / BLOB) | grows with every photo; backups and restores get slow | every view goes through Python **and** PostgreSQL, no HTTP cache | full | medium |
| **C. File server + access point in the database** | tiny (one `VARCHAR`) | served directly by NGINX, cached by browsers | full | medium |

Book&Ride is a web/mobile API: photos are **read far more often than they are written**, can weigh
several MB, and both services (books, rentals) need them.

## Decision
**Option C**, with option A accepted as a fallback for books:
- The image file is written to a **file server**: a Docker volume `photos` that the services write
  (`/data/photos/books/`, `/data/photos/bikes/`) and the **gateway serves read-only on `/photos/`**.
- The database stores only the **access point**: `photo_url` (e.g. `/photos/books/book-1-3f9a0c2e1b7d.jpg`).
  A book may also point to an external `https://` URL (option A), validated by the schema.
- Upload: `PUT /books/{id}/photo` and `PUT /rentals/bikes/{id}/photo` (multipart, field `photo`),
  JPEG / PNG / WebP only (type **and** file signature checked → 415), max `MAX_PHOTO_MB` (5 MB → 413).
  Changing a book's photo requires an API key at the gateway; reading stays public.
- Every upload gets a **new unique file name**: photos can be cached for 7 days without ever showing an old one.
  The old file is deleted only after the database points to the new one.

## Consequences
+ PostgreSQL stays small and fast; backups are quick; no image bytes in SQL queries.
+ Reading a photo costs no Python and no database: NGINX serves the file, with browser caching.
+ Same pattern as production object storage: replacing the volume with **S3 / MinIO / Azure Blob**
  only changes `save_photo()` and the URL prefix — not the database schema nor the API.
- Two places to back up (database **and** `photos` volume) and to keep consistent: deleting a book
  or a photo also deletes its file; a crash between the two steps can leave an orphan file (harmless).
- The volume is shared by two services: acceptable for a lab; in production each service would use its
  own bucket on an object store.
- External URLs (option A) remain outside our control: the photo may disappear.


## Amendement (2026-12-09)
Dans le projet unifié, envoyer ou supprimer une photo exige le **rôle admin** (jeton JWT) et non plus une clé d'API à la passerelle ; il n'y a plus qu'un seul service qui écrit dans le volume `photos` (voir [ADR-004](ADR-004-unification.md)).
