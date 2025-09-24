import sqlite3, datetime
from db import get_conn

class Repository:
    def create_user(self, username: str, password_hash: str, salt: bytes, is_admin: bool=False) -> int:
        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO users(username,password_hash,password_salt,is_admin,created_at) VALUES(?,?,?,?,?)",
                (username, password_hash, salt, 1 if is_admin else 0, datetime.datetime.utcnow().isoformat())
            )
            return cur.lastrowid

    def get_user_by_username(self, username: str):
        with get_conn() as conn:
            return conn.execute("SELECT id, username, password_hash, password_salt, is_admin FROM users WHERE username=?", (username,)).fetchone()

    def list_users(self) -> list:
        with get_conn() as conn:
            return conn.execute("SELECT id, username, is_admin, created_at FROM users ORDER BY id").fetchall()

    # Genres
    def ensure_genre(self, name: str) -> int:
        with get_conn() as conn:
            r = conn.execute("SELECT id FROM genres WHERE name=?", (name,)).fetchone()
            if r: return r[0]
            return conn.execute("INSERT INTO genres(name) VALUES(?)", (name,)).lastrowid

    def list_genres(self) -> list:
        with get_conn() as conn:
            return conn.execute("SELECT id, name FROM genres ORDER BY name").fetchall()

    # Books
    def add_book(self, title: str, author: str, genre_name: str, year: int, isbn: str, total_copies: int) -> int:
        genre_id = self.ensure_genre(genre_name) if genre_name else None
        with get_conn() as conn:
            return conn.execute("""
                INSERT INTO books(title,author,genre_id,year,isbn,total_copies,available_copies)
                VALUES(?,?,?,?,?,?,?)
            """, (title, author, genre_id, year, isbn, total_copies, total_copies)).lastrowid

    def update_book(self, book_id: int, title: str, author: str, genre_name: str, year: int, isbn: str, total_copies: int):
        genre_id = self.ensure_genre(genre_name) if genre_name else None
        with get_conn() as conn:
            avail = conn.execute("SELECT available_copies FROM books WHERE id=?", (book_id,)).fetchone()[0]
            if avail > total_copies: avail = total_copies
            conn.execute("""
                UPDATE books SET title=?, author=?, genre_id=?, year=?, isbn=?, total_copies=?, available_copies=?
                WHERE id=?
            """, (title, author, genre_id, year, isbn, total_copies, avail, book_id))

    def delete_book(self, book_id: int):
        with get_conn() as conn:
            conn.execute("DELETE FROM books WHERE id=?", (book_id,))

    def search_books(self, query: str="", genre: str|None=None) -> list:
        base = """
        SELECT b.id, b.title, b.author, IFNULL(g.name,''), IFNULL(b.year,''), IFNULL(b.isbn,''), b.total_copies, b.available_copies
        FROM books b
        LEFT JOIN genres g ON b.genre_id=g.id
        WHERE 1=1
        """
        params = []
        if query:
            base += " AND (b.title LIKE ? OR b.author LIKE ? OR b.isbn LIKE ?)"
            q = f"%{query}%"; params += [q,q,q]
        if genre:
            base += " AND g.name=?"; params.append(genre)
        base += " ORDER BY b.title"
        with get_conn() as conn:
            return conn.execute(base, params).fetchall()

    # Loans
    def loan_book(self, user_id: int, book_id: int, days: int=14) -> int:
        with get_conn() as conn:
            row = conn.execute("SELECT available_copies FROM books WHERE id=?", (book_id,)).fetchone()
            if not row or row[0] <= 0:
                raise ValueError("Nema dostupnih primeraka.")
            due = (datetime.datetime.utcnow() + datetime.timedelta(days=days)).isoformat()
            cur2 = conn.execute("INSERT INTO loans(user_id,book_id,loaned_at,due_at) VALUES(?,?,?,?)",
                               (user_id, book_id, datetime.datetime.utcnow().isoformat(), due))
            conn.execute("UPDATE books SET available_copies=available_copies-1 WHERE id=?", (book_id,))
            return cur2.lastrowid

    def return_book(self, loan_id: int):
        with get_conn() as conn:
            r = conn.execute("SELECT book_id, returned_at FROM loans WHERE id=?", (loan_id,)).fetchone()
        if not r: raise ValueError("Pozajmica ne postoji.")
        if r[1]: raise ValueError("Knjiga je već vraćena.")
        book_id = r[0]
        with get_conn() as conn:
            conn.execute("UPDATE loans SET returned_at=? WHERE id=?", (datetime.datetime.utcnow().isoformat(), loan_id))
            conn.execute("UPDATE books SET available_copies=available_copies+1 WHERE id=?", (book_id,))

    def list_active_loans(self):
        with get_conn() as conn:
            return conn.execute("""
                SELECT l.id, u.username, b.title, l.loaned_at, l.due_at
                FROM loans l
                JOIN users u ON l.user_id=u.id
                JOIN books b ON l.book_id=b.id
                WHERE l.returned_at IS NULL
                ORDER BY l.loaned_at DESC
            """).fetchall()

    def list_user_loans(self, user_id: int):
        with get_conn() as conn:
            return conn.execute("""
                SELECT l.id, b.title, l.loaned_at, l.due_at, l.returned_at
                FROM loans l
                JOIN books b ON l.book_id=b.id
                WHERE l.user_id=?
                ORDER BY l.loaned_at DESC
            """, (user_id,)).fetchall()

    def book_has_active_loans(self, book_id: int) -> bool:
        with get_conn() as conn:
            r = conn.execute("SELECT 1 FROM loans WHERE book_id=? AND returned_at IS NULL LIMIT 1", (book_id,)).fetchone()
            return r is not None

    def stats(self):
        with get_conn() as conn:
            users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
            loans = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
            top_genre = conn.execute("""
                SELECT g.name, COUNT(*) as c
                FROM books b
                JOIN genres g ON b.genre_id=g.id
                GROUP BY g.name
                ORDER BY c DESC
                LIMIT 1
            """).fetchone()
            return {"users": users, "books": books, "loans": loans, "top_genre": top_genre[0] if top_genre else "—"}
