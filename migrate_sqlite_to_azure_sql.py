import os
import sqlite3
from pathlib import Path
import pyodbc


def main():
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL environment variable is required.")

    sqlite_conn = sqlite3.connect("tourism.db")
    sqlite_conn.row_factory = sqlite3.Row
    sql_conn = pyodbc.connect(database_url)

    try:
        cur = sql_conn.cursor()

        # 1. Създаване на таблиците от sql/001_azure_sql_schema.sql
        schema_sql = Path("sql/001_azure_sql_schema.sql").read_text(encoding="utf-8")
        cur.execute(schema_sql)

        # 2. users
        users = sqlite_conn.execute(
            "SELECT id, username, email, password_hash, role, status, created_at FROM users ORDER BY id"
        ).fetchall()
        if users:
            cur.execute("SET IDENTITY_INSERT dbo.users ON")
            for r in users:
                cur.execute("SELECT 1 FROM dbo.users WHERE id = ?", (r["id"],))
                if not cur.fetchone():
                    cur.execute(
                        """
                        INSERT INTO dbo.users (id, username, email, password_hash, role, status, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (r["id"], r["username"], r["email"], r["password_hash"], r["role"], r["status"], r["created_at"]),
                    )
            cur.execute("SET IDENTITY_INSERT dbo.users OFF")

        # 3. tours
        tours = sqlite_conn.execute("SELECT * FROM tours ORDER BY id").fetchall()
        if tours:
            cur.execute("SET IDENTITY_INSERT dbo.tours ON")
            for r in tours:
                keys = r.keys()
                cur.execute("SELECT 1 FROM dbo.tours WHERE id = ?", (r["id"],))
                if not cur.fetchone():
                    cur.execute(
                        """
                        INSERT INTO dbo.tours (
                            id, operator_id, code, name, location, description,
                            price, capacity, latitude, longitude, map_query, image_url, is_active
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            r["id"],
                            r["operator_id"] if "operator_id" in keys else None,
                            r["code"],
                            r["name"],
                            r["location"] if "location" in keys and r["location"] else "",
                            r["description"] if "description" in keys and r["description"] else "",
                            r["price"],
                            r["capacity"] if "capacity" in keys and r["capacity"] else 10,
                            r["latitude"] if "latitude" in keys else None,
                            r["longitude"] if "longitude" in keys else None,
                            r["map_query"] if "map_query" in keys else None,
                            r["image_url"] if "image_url" in keys else None,
                            1 if r["is_active"] else 0,
                        ),
                    )
            cur.execute("SET IDENTITY_INSERT dbo.tours OFF")

        # 4. tour_departures
        departures = sqlite_conn.execute("SELECT * FROM tour_departures ORDER BY id").fetchall()
        if departures:
            cur.execute("SET IDENTITY_INSERT dbo.tour_departures ON")
            for r in departures:
                cur.execute("SELECT 1 FROM dbo.tour_departures WHERE id = ?", (r["id"],))
                if not cur.fetchone():
                    cur.execute(
                        """
                        INSERT INTO dbo.tour_departures (id, tour_id, departure_date, capacity, is_active)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (r["id"], r["tour_id"], r["departure_date"], r["capacity"], 1 if r["is_active"] else 0),
                    )
            cur.execute("SET IDENTITY_INSERT dbo.tour_departures OFF")

        # 5. bookings
        bookings = sqlite_conn.execute("SELECT * FROM bookings ORDER BY id").fetchall()
        if bookings:
            cur.execute("SET IDENTITY_INSERT dbo.bookings ON")
            for r in bookings:
                keys = r.keys()
                cur.execute("SELECT 1 FROM dbo.bookings WHERE id = ?", (r["id"],))
                if not cur.fetchone():
                    cur.execute(
                        """
                        INSERT INTO dbo.bookings (
                            id, public_user_id, departure_id, customer_name, email, participants, status, created_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            r["id"],
                            r["public_user_id"] if "public_user_id" in keys else None,
                            r["departure_id"],
                            r["customer_name"],
                            r["email"],
                            r["participants"],
                            r["status"],
                            r["created_at"],
                        ),
                    )
            cur.execute("SET IDENTITY_INSERT dbo.bookings OFF")

        sql_conn.commit()
        print("Migration to Azure SQL completed successfully!")
    except Exception:
        sql_conn.rollback()
        raise
    finally:
        sqlite_conn.close()
        sql_conn.close()


if __name__ == "__main__":
    main()