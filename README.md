# Library Web (Flask + Bootstrap + SQLite)

## Funkcije
- Login/Registracija (min 6, veliko/malo/cifra/specijalni znak)
- Books: prikaz, pretraga, filter po žanru, dodavanje/izmena, brisanje (samo admin), pozajmica
- Loans: moje pozajmice + admin pregled aktivnih, vraćanje
- Stats: kartice sa metrikama
- SQLite baza sa seed adminom i ~20 knjiga

## Pokretanje
1) Instaliraj (poželjno u virtualenv):
```
pip install flask
```
2) Pokreni aplikaciju:
```
python app.py
```
3) Otvori u browseru: http://127.0.0.1:5000/

**Admin nalog:** `admin / admin1234` (promeni posle logovanja).

## Napomene
- Aplikacija koristi fajl `library.db` u istom direktorijumu (deljeno sa desktop verzijom je OK).
- Za produkciju: podesi `app.secret_key` na bezbednu vrednost.
