import sqlite3

DB_NAME = "edumind.db"


def create_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Students table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_number TEXT UNIQUE,
            department TEXT,
            semester INTEGER
        )
    """)

    # Courses table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_name TEXT NOT NULL,
            course_code TEXT UNIQUE,
            department TEXT,
            credit_hours INTEGER
        )
    """)

    # Sample student records
    cursor.execute("""
        INSERT OR IGNORE INTO students
        (name, roll_number, department, semester)
        VALUES
        ('Ali', 'BSCS001', 'BSCS', 5),
        ('Ahmed', 'BSCS002', 'BSCS', 6),
        ('Sara', 'BBA001', 'BBA', 4),
        ('Usman', 'BSCS003', 'BSCS', 7)
    """)

    # Sample course records
    cursor.execute("""
        INSERT OR IGNORE INTO courses
        (course_name, course_code, department, credit_hours)
        VALUES
        ('Database Systems', 'CS301', 'BSCS', 3),
        ('Artificial Intelligence', 'CS401', 'BSCS', 3),
        ('Business Management', 'BA201', 'BBA', 3)
    """)

    conn.commit()
    conn.close()

    print("EduMind database created successfully!")


if __name__ == "__main__":
    create_database()