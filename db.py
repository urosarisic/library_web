import sqlite3, os, datetime
from utils.security import create_password_hash

DB_PATH = "library.db"

def get_conn():
    return sqlite3.connect(DB_PATH)

SCHEMA = """
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    password_salt BLOB NOT NULL,
    is_admin INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS genres (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    genre_id INTEGER,
    year INTEGER,
    isbn TEXT,
    total_copies INTEGER NOT NULL DEFAULT 1,
    available_copies INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (genre_id) REFERENCES genres(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_books_title ON books(title);
CREATE INDEX IF NOT EXISTS idx_books_author ON books(author);

CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    loaned_at TEXT NOT NULL,
    due_at TEXT,
    returned_at TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_loans_user ON loans(user_id);
CREATE INDEX IF NOT EXISTS idx_loans_book ON loans(book_id);
"""

def seed_sample_books(repo):
    if not repo.search_books():
        samples = [
            ("The Pragmatic Programmer", "Andrew Hunt", "Programming", 1999, "978-0201616224", 3),
            ("Clean Code", "Robert C. Martin", "Programming", 2008, "978-0132350884", 5),
            ("Introduction to Algorithms", "Cormen et al.", "CS", 2009, "978-0262033848", 2),
            ("Automate the Boring Stuff with Python", "Al Sweigart", "Programming", 2015, "978-1593275990", 4),
            ("Python Crash Course", "Eric Matthes", "Programming", 2019, "978-1593279288", 4),
            ("Deep Learning", "Ian Goodfellow", "AI/ML", 2016, "978-0262035613", 2),
            ("Design Patterns", "Gamma et al.", "Software Engineering", 1994, "978-0201633610", 3),
            ("Refactoring", "Martin Fowler", "Software Engineering", 2018, "978-0134757599", 3),
            ("Clean Architecture", "Robert C. Martin", "Software Engineering", 2017, "978-0134494166", 3),
            ("Code Complete", "Steve McConnell", "Software", 2004, "978-0735619678", 2),
            ("The Mythical Man-Month", "Frederick P. Brooks Jr.", "Management", 1975, "978-0201835953", 2),
            ("Don't Make Me Think", "Steve Krug", "UX", 2000, "978-0321344755", 3),
            ("The Phoenix Project", "Gene Kim", "DevOps", 2013, "978-0988262591", 2),
            ("The DevOps Handbook", "Gene Kim", "DevOps", 2016, "978-1942788003", 2),
            ("Soft Skills", "John Sonmez", "Career", 2014, "978-1617292392", 2),
            ("The Clean Coder", "Robert C. Martin", "Career", 2011, "978-0137081073", 2),
            ("Working Effectively with Legacy Code", "Michael Feathers", "Software Engineering", 2004, "978-0131177055", 2),
            ("SICP", "Abelson & Sussman", "CS", 1996, "978-0262510875", 1),
            ("Algorithms", "Robert Sedgewick", "CS", 2011, "978-0321573513", 2),
            ("PEAA", "Martin Fowler", "Software Engineering", 2002, "978-0321127426", 1),
        ]
        for t,a,g,y,isbn,tot in samples:
            try:
                repo.add_book(t,a,g,y,isbn,tot)
            except Exception:
                pass

def init_db(repo):
    with get_conn() as conn:
        conn.executescript(SCHEMA)
    if repo.get_user_by_username("admin") is None:
        h, s = create_password_hash("admin1234")
        repo.create_user("admin", h, s, True)
    seed_sample_books(repo)
