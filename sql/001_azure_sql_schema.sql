IF OBJECT_ID('dbo.users', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.users (
        id BIGINT IDENTITY(1,1) PRIMARY KEY,
        username NVARCHAR(100) NOT NULL UNIQUE,
        email NVARCHAR(320) NOT NULL UNIQUE,
        password_hash NVARCHAR(MAX) NOT NULL,
        role NVARCHAR(20) NOT NULL CHECK (role IN ('public', 'operator', 'admin')),
        status NVARCHAR(30) NOT NULL CHECK (status IN ('ACTIVE', 'PENDING_APPROVAL', 'DISABLED')),
        created_at DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET()
    );
END;

IF OBJECT_ID('dbo.tours', 'U') IS NULL
BEGIN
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
END;

IF OBJECT_ID('dbo.tour_departures', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.tour_departures (
        id BIGINT IDENTITY(1,1) PRIMARY KEY,
        tour_id BIGINT NOT NULL REFERENCES dbo.tours(id),
        departure_date DATE NOT NULL,
        capacity INT NOT NULL CHECK (capacity > 0),
        is_active BIT NOT NULL DEFAULT 1
    );
END;

IF OBJECT_ID('dbo.bookings', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.bookings (
        id BIGINT IDENTITY(1,1) PRIMARY KEY,
        public_user_id BIGINT NULL REFERENCES dbo.users(id),
        departure_id BIGINT NOT NULL REFERENCES dbo.tour_departures(id),
        customer_name NVARCHAR(200) NOT NULL,
        email NVARCHAR(320) NOT NULL,
        participants INT NOT NULL CHECK (participants > 0),
        status NVARCHAR(20) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'CONFIRMED', 'CANCELLED')),
        created_at DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET()
    );
END;

IF OBJECT_ID('dbo.booking_requests', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.booking_requests (
        id BIGINT IDENTITY(1,1) PRIMARY KEY,
        tour_id BIGINT NOT NULL REFERENCES dbo.tours(id),
        customer_name NVARCHAR(200) NOT NULL,
        email NVARCHAR(320) NOT NULL,
        participants INT NOT NULL CHECK (participants BETWEEN 1 AND 10),
        preferred_date NVARCHAR(50) NOT NULL,
        created_at DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET()
    );
END;