-- ============================================================================
-- Docket -- reference schema
-- ----------------------------------------------------------------------------
-- You do NOT need to run this file. `python setup.py` creates these same
-- tables automatically from backend/models.py (SQLAlchemy's db.create_all()).
--
-- This file exists so you can see the database structure in plain SQL, or
-- run it by hand if you ever want to set up the database without Python.
-- If you change a table here, make the matching change in models.py too --
-- they describe the same six tables two different ways.
-- ============================================================================

CREATE TABLE IF NOT EXISTS companies (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(150) NOT NULL,
    contact_name   VARCHAR(150) NOT NULL,
    email          VARCHAR(150) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    industry       VARCHAR(100),
    company_size   VARCHAR(50),
    created_at     DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS interviewers (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    full_name         VARCHAR(150) NOT NULL,
    email             VARCHAR(150) NOT NULL UNIQUE,
    password_hash     VARCHAR(255) NOT NULL,
    expertise         VARCHAR(150),
    years_experience  INT DEFAULT 0,
    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS candidates (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    name              VARCHAR(150) NOT NULL,
    email             VARCHAR(150),
    position_applied  VARCHAR(150)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS interviews (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    candidate_id      INT NOT NULL,
    company_id        INT NOT NULL,
    interviewer_id    INT NOT NULL,
    position          VARCHAR(150) NOT NULL,
    interview_type    VARCHAR(50) DEFAULT 'Technical',
    scheduled_date    DATE NOT NULL,
    scheduled_time    TIME NOT NULL,
    duration_minutes  INT DEFAULT 45,
    mode              VARCHAR(50) DEFAULT 'Online',
    notes             TEXT,
    status            VARCHAR(20) DEFAULT 'pending',
    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (candidate_id) REFERENCES candidates(id),
    FOREIGN KEY (company_id) REFERENCES companies(id),
    FOREIGN KEY (interviewer_id) REFERENCES interviewers(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS availability_slots (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    interviewer_id  INT NOT NULL,
    day_of_week     TINYINT NOT NULL,   -- 0 = Monday ... 6 = Sunday
    start_time      TIME NOT NULL,
    end_time        TIME NOT NULL,
    is_available    BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (interviewer_id) REFERENCES interviewers(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS feedback (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    interview_id    INT NOT NULL UNIQUE,
    rating          TINYINT,
    strengths       TEXT,
    improvements    TEXT,
    recommendation  VARCHAR(50),
    FOREIGN KEY (interview_id) REFERENCES interviews(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
