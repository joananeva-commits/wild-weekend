import os

import sqlite3

import pyodbc

from werkzeug.security import generate_password_hash
 
SQLITE_PATH = os.environ.get("SQLITE_PATH", "tourism.db")

CONN_STR = os.environ["MSSQL_CONN_STR"]

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin123!")
 
SCHEMA_SQL = """

IF OBJECT_ID('dbo.users', 'U') IS NULL

CREATE TABLE dbo.users (

    id BIGINT IDENTITY(1,1) PRIMARY KEY,

    username NVARCHAR(100) NOT NULL UNIQUE,

    email NVARCHAR(320) NOT NULL UNIQUE,

    password_hash NVARCHAR(MAX) NOT NULL,

    role NVARCHAR(20) NOT NULL CHECK (role IN (N'public', N'operator', N'admin')),

    status NVARCHAR(30) NOT NULL CHECK (status IN (N'ACTIVE', N'PENDING_APPROVAL', N'DISABLED')),

    created_at DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET()

);
 
IF OBJECT_ID('dbo.tours', 'U') IS NULL

CREATE TABLE dbo.tours (

    id BIGINT IDENTITY(1,1) PRIMARY KEY,

    operator_id BIGINT NULL REFERENCES dbo.users(id),

    code NVARCHAR(100) NOT NULL UNIQUE,

    name NVARCHAR(200) NOT NULL,

    location NVARCHAR(200) NOT NULL,

    description NVARCHAR(MAX) NOT NULL,

    price DECIMAL(10,2) NOT NULL CHECK (price >= 0),

    capacity INT NOT NULL CHECK (capacity > 0),

    latitude FLOAT NULL,

    longitude FLOAT NULL,

    map_query NVARCHAR(MAX) NULL,

    image_url NVARCHAR(MAX) NULL,

    is_active BIT NOT NULL DEFAULT 1

);
 
IF OBJECT_ID('dbo.tour_departures', 'U') IS NULL

CREATE TABLE dbo.tour_departures (

    id BIGINT IDENTITY(1,1) PRIMARY KEY,

    tour_id BIGINT NOT NULL,

    departure_date DATE NOT NULL,

    capacity INT NOT NULL CHECK (capacity > 0),

    is_active BIT NOT NULL DEFAULT 1,

    CONSTRAINT fk_departure_tour FOREIGN KEY (tour_id) REFERENCES dbo.tours(id)

);
 
IF OBJECT_ID('dbo.bookings', 'U') IS NULL

CREATE TABLE dbo.bookings (

    id BIGINT IDENTITY(1,1) PRIMARY KEY,

    public_user_id BIGINT NOT NULL REFERENCES dbo.users(id),

    departure_id BIGINT NOT NULL,

    customer_name NVARCHAR(200) NOT NULL,

    email NVARCHAR(320) NOT NULL,

    participants INT NOT NULL CHECK (participants > 0),

    status NVARCHAR(20) NOT NULL DEFAULT N'PENDING'

        CHECK (status IN (N'PENDING', N'CONFIRMED', N'CANCELLED')),

    created_at DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET(),

    CONSTRAINT fk_booking_departure FOREIGN KEY (departure_id) REFERENCES dbo.tour_departures(id)

);

"""
 
def table_exists(cur, name):

    return cur.execute(

        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",

        (name,)

    ).fetchone() is not None
 
def main():

    sq = sqlite3.connect(SQLITE_PATH)

    sq.row_factory = sqlite3.Row
 
    conn = pyodbc.connect(CONN_STR)

    cur = conn.cursor()
 
    for stmt in [s.strip() for s in SCHEMA_SQL.split(";") if s.strip()]:

        cur.execute(stmt)

    conn.commit()
 
    if table_exists(cur=sq, name="users"):

        users = sq.execute("SELECT * FROM users ORDER BY id").fetchall()

        if users:

            cur.execute("SET IDENTITY_INSERT dbo.users ON")

            for r in users:

                cur.execute(

                    """

                    IF NOT EXISTS (SELECT 1 FROM dbo.users WHERE id = ?)

                    INSERT INTO dbo.users (id, username, email, password_hash, role, status, created_at)

                    VALUES (?, ?, ?, ?, ?, ?, SYSDATETIMEOFFSET())

                    """,

                    r["id"], r["id"], r["username"], r["email"], r["password_hash"], r["role"], r["status"]

                )

            cur.execute("SET IDENTITY_INSERT dbo.users OFF")

            conn.commit()
 
    admin_hash = generate_password_hash(ADMIN_PASSWORD)

    existing_admin = cur.execute(

        "SELECT TOP 1 id FROM dbo.users WHERE role = N'admin' ORDER BY id"

    ).fetchone()

    if existing_admin:

        cur.execute(

            "UPDATE dbo.users SET username = ?, password_hash = ?, status = N'ACTIVE' WHERE id = ?",

            ADMIN_USERNAME, admin_hash, existing_admin[0]

        )

    else:

        cur.execute(

            "INSERT INTO dbo.users (username, email, password_hash, role, status) VALUES (?, ?, ?, N'admin', N'ACTIVE')",

            ADMIN_USERNAME, "admin@example.com", admin_hash

        )

    conn.commit()
 
    if table_exists(sq, "tours"):

        tours = sq.execute("SELECT * FROM tours ORDER BY id").fetchall()

        if tours:

            cur.execute("SET IDENTITY_INSERT dbo.tours ON")

            for r in tours:

                cur.execute(

                    """

                    IF NOT EXISTS (SELECT 1 FROM dbo.tours WHERE id = ?)

                    INSERT INTO dbo.tours

                        (id, operator_id, code, name, location, description, price, capacity, latitude, longitude, map_query, image_url, is_active)

                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                    """,

                    r["id"], r["id"], r["operator_id"], r["code"], r["name"], r["location"], r["description"],

                    r["price"], r["capacity"], r["latitude"], r["longitude"], r["map_query"], r["image_url"], int(bool(r["is_active"]))

                )

            cur.execute("SET IDENTITY_INSERT dbo.tours OFF")

            conn.commit()
 
    if table_exists(sq, "tour_departures"):

        deps = sq.execute("SELECT * FROM tour_departures ORDER BY id").fetchall()

        if deps:

            cur.execute("SET IDENTITY_INSERT dbo.tour_departures ON")

            for r in deps:

                cur.execute(

                    """

                    IF NOT EXISTS (SELECT 1 FROM dbo.tour_departures WHERE id = ?)

                    INSERT INTO dbo.tour_departures (id, tour_id, departure_date, capacity, is_active)

                    VALUES (?, ?, ?, ?, ?)

                    """,

                    r["id"], r["id"], r["tour_id"], r["departure_date"], r["capacity"], int(bool(r["is_active"]))

                )

            cur.execute("SET IDENTITY_INSERT dbo.tour_departures OFF")

            conn.commit()
 
    if table_exists(sq, "bookings"):

        bookings = sq.execute("SELECT * FROM bookings ORDER BY id").fetchall()

        if bookings:

            cur.execute("SET IDENTITY_INSERT dbo.bookings ON")

            for r in bookings:

                cur.execute(

                    """

                    IF NOT EXISTS (SELECT 1 FROM dbo.bookings WHERE id = ?)

                    INSERT INTO dbo.bookings (id, public_user_id, departure_id, customer_name, email, participants, status)

                    VALUES (?, ?, ?, ?, ?, ?, ?)

                    """,

                    r["id"], r["id"], r["public_user_id"], r["departure_id"], r["customer_name"], r["email"], r["participants"], r["status"]

                )

            cur.execute("SET IDENTITY_INSERT dbo.bookings OFF")

            conn.commit()
 
    sq.close()

    conn.close()

    print("Done.")
 
if __name__ == "__main__":

    main()
 