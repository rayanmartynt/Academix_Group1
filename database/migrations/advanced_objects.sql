-- ============================================================
-- Academix - Advanced Database Objects
-- Indexes, Views, Functions, Triggers, Procedures
-- Run once against the Academix database.
-- ============================================================

BEGIN;

-- ============================================================
-- 1. INDEXES (performance on foreign keys & common lookups)
-- ============================================================
CREATE INDEX IF NOT EXISTS ix_users_username ON users(username);
CREATE INDEX IF NOT EXISTS ix_users_email ON users(email);
CREATE INDEX IF NOT EXISTS ix_users_role ON users(role);
CREATE INDEX IF NOT EXISTS ix_students_user ON students(user_id);
CREATE INDEX IF NOT EXISTS ix_students_number ON students(student_number);
CREATE INDEX IF NOT EXISTS ix_students_status ON students(status);
CREATE INDEX IF NOT EXISTS ix_lecturers_user ON lecturers(user_id);
CREATE INDEX IF NOT EXISTS ix_officers_user ON examination_officers(user_id);
CREATE INDEX IF NOT EXISTS ix_courses_code ON courses(course_code);
CREATE INDEX IF NOT EXISTS ix_courses_status ON courses(status);
CREATE INDEX IF NOT EXISTS ix_reg_student ON course_registrations(student_id);
CREATE INDEX IF NOT EXISTS ix_reg_course ON course_registrations(course_id);
CREATE INDEX IF NOT EXISTS ix_reg_session_sem ON course_registrations(session_id, semester_id);
CREATE INDEX IF NOT EXISTS ix_reg_status ON course_registrations(status);
CREATE INDEX IF NOT EXISTS ix_assess_course ON assessments(course_id, session_id, semester_id);
CREATE INDEX IF NOT EXISTS ix_scores_assessment ON assessment_scores(assessment_id);
CREATE INDEX IF NOT EXISTS ix_scores_reg ON assessment_scores(registration_id);
CREATE INDEX IF NOT EXISTS ix_results_status ON course_results(status);
CREATE INDEX IF NOT EXISTS ix_results_reg ON course_results(registration_id);
CREATE INDEX IF NOT EXISTS ix_audit_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS ix_audit_time ON audit_logs(timestamp);
CREATE INDEX IF NOT EXISTS ix_notifications_user ON notifications(user_id, is_read);
CREATE INDEX IF NOT EXISTS ix_assign_lecturer ON lecturer_course_assignments(lecturer_id);
CREATE INDEX IF NOT EXISTS ix_assign_course ON lecturer_course_assignments(course_id, session_id, semester_id);
CREATE INDEX IF NOT EXISTS ix_appeals_student ON result_appeals(student_id);
CREATE INDEX IF NOT EXISTS ix_history_student ON academic_history(student_id, session_id, semester_id);

-- ============================================================
-- 2. VIEWS
-- ============================================================

-- Published results joined to student/course/session/semester
DROP VIEW IF EXISTS v_published_results;
CREATE VIEW v_published_results AS
SELECT
    r.result_id,
    r.registration_id,
    r.session_id,
    r.semester_id,
    r.total_score,
    r.grade_symbol,
    r.grade_points,
    r.credit_units,
    r.status,
    reg.student_id,
    s.student_number,
    s.first_name || ' ' || s.last_name AS student_name,
    c.course_id,
    c.course_code,
    c.title AS course_title,
    c.credit_units AS course_credits,
    sess.name AS session_name,
    sem.name AS semester_name,
    r.updated_at AS published_at
FROM course_results r
JOIN course_registrations reg ON r.registration_id = reg.registration_id
JOIN students s ON reg.student_id = s.student_id
JOIN courses c ON reg.course_id = c.course_id
JOIN academic_sessions sess ON r.session_id = sess.session_id
JOIN semesters sem ON r.semester_id = sem.semester_id
WHERE r.status = 'Published';

-- Course roster: students registered for a course in a term
DROP VIEW IF EXISTS v_course_roster;
CREATE VIEW v_course_roster AS
SELECT
    reg.registration_id,
    reg.course_id,
    c.course_code,
    c.title AS course_title,
    reg.student_id,
    s.student_number,
    s.first_name || ' ' || s.last_name AS student_name,
    reg.session_id,
    reg.semester_id,
    reg.status AS registration_status,
    r.result_id,
    r.total_score,
    r.grade_symbol,
    r.grade_points,
    r.status AS result_status
FROM course_registrations reg
JOIN students s ON reg.student_id = s.student_id
JOIN courses c ON reg.course_id = c.course_id
LEFT JOIN course_results r ON r.registration_id = reg.registration_id;

-- Lecturer's assigned courses with student counts
DROP VIEW IF EXISTS v_lecturer_courses;
CREATE VIEW v_lecturer_courses AS
SELECT
    la.assignment_id,
    la.lecturer_id,
    l.staff_number,
    l.first_name || ' ' || l.last_name AS lecturer_name,
    la.course_id,
    c.course_code,
    c.title AS course_title,
    c.credit_units,
    la.session_id,
    sess.name AS session_name,
    la.semester_id,
    sem.name AS semester_name,
    (SELECT COUNT(*) FROM course_registrations reg
      WHERE reg.course_id = la.course_id
        AND reg.session_id = la.session_id
        AND reg.semester_id = la.semester_id
        AND reg.status = 'Registered') AS student_count
FROM lecturer_course_assignments la
JOIN lecturers l ON la.lecturer_id = l.lecturer_id
JOIN courses c ON la.course_id = c.course_id
JOIN academic_sessions sess ON la.session_id = sess.session_id
JOIN semesters sem ON la.semester_id = sem.semester_id;

-- Student transcript-ready view (published only, with running CGPA inputs)
DROP VIEW IF EXISTS v_student_transcript;
CREATE VIEW v_student_transcript AS
SELECT
    s.student_id,
    s.student_number,
    s.first_name || ' ' || s.last_name AS student_name,
    s.admission_year,
    sess.name AS session_name,
    sem.name AS semester_name,
    c.course_code,
    c.title AS course_title,
    c.credit_units,
    r.total_score,
    r.grade_symbol,
    r.grade_points,
    r.status
FROM students s
JOIN course_registrations reg ON s.student_id = reg.student_id
JOIN course_results r ON r.registration_id = reg.registration_id
JOIN courses c ON reg.course_id = c.course_id
JOIN academic_sessions sess ON r.session_id = sess.session_id
JOIN semesters sem ON r.semester_id = sem.semester_id
WHERE r.status = 'Published';

-- Pending workflow queue
DROP VIEW IF EXISTS v_result_workflow_queue;
CREATE VIEW v_result_workflow_queue AS
SELECT
    r.result_id,
    r.registration_id,
    c.course_code,
    c.title AS course_title,
    s.student_number,
    s.first_name || ' ' || s.last_name AS student_name,
    r.status,
    r.total_score,
    r.grade_symbol,
    r.grade_points,
    r.session_id,
    r.semester_id,
    r.updated_at
FROM course_results r
JOIN course_registrations reg ON r.registration_id = reg.registration_id
JOIN students s ON reg.student_id = s.student_id
JOIN courses c ON reg.course_id = c.course_id
WHERE r.status IN ('Submitted', 'Under Review');

-- ============================================================
-- 3. FUNCTIONS
-- ============================================================

-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION fn_set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Calculate CGPA for a student across published results
CREATE OR REPLACE FUNCTION fn_student_cgpa(p_student_id BIGINT)
RETURNS NUMERIC AS $$
DECLARE
    v_credits BIGINT;
    v_points NUMERIC;
BEGIN
    SELECT COALESCE(SUM(r.credit_units), 0),
           COALESCE(SUM(r.credit_units * r.grade_points), 0)
      INTO v_credits, v_points
      FROM v_student_transcript t
      JOIN course_registrations reg ON t.student_id = reg.student_id
      JOIN course_results r ON r.registration_id = reg.registration_id
     WHERE t.student_id = p_student_id
       AND r.status = 'Published';
    IF v_credits = 0 THEN
        RETURN 0;
    END IF;
    RETURN ROUND(v_points / v_credits, 2);
END;
$$ LANGUAGE plpgsql STABLE;

-- Get grade for a percentage under a grading policy
CREATE OR REPLACE FUNCTION fn_grade_for_percentage(
    p_policy_id BIGINT,
    p_percentage NUMERIC
) RETURNS TEXT AS $$
DECLARE
    v_grade TEXT;
BEGIN
    SELECT grade_symbol INTO v_grade
      FROM grade_definitions
     WHERE policy_id = p_policy_id
       AND p_percentage >= min_percentage
       AND p_percentage <= max_percentage
     LIMIT 1;
    RETURN v_grade;
END;
$$ LANGUAGE plpgsql STABLE;

-- ============================================================
-- 4. TRIGGERS
-- ============================================================

-- updated_at maintenance on key tables
DO $$
DECLARE t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'users','students','lecturers','examination_officers','courses',
        'course_registrations','assessments','assessment_scores',
        'course_results','grading_policies','grade_definitions',
        'academic_sessions','semesters','institutions','system_settings'
    ] LOOP
        EXECUTE format('DROP TRIGGER IF EXISTS trg_%I_updated_at ON %I', t, t);
        EXECUTE format(
            'CREATE TRIGGER trg_%I_updated_at BEFORE UPDATE ON %I
             FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at()', t, t);
    END LOOP;
END $$;

-- Prevent deletion of published results
CREATE OR REPLACE FUNCTION fn_block_published_delete()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.status = 'Published' THEN
        RAISE EXCEPTION 'Published results cannot be deleted (result_id=%)', OLD.result_id;
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_results_no_delete ON course_results;
CREATE TRIGGER trg_results_no_delete
    BEFORE DELETE ON course_results
    FOR EACH ROW EXECUTE FUNCTION fn_block_published_delete();

-- Prevent direct modification of published result scores unless a
-- controlled correction session flag is set (used by correction service)
CREATE OR REPLACE FUNCTION fn_guard_published_update()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.status = 'Published'
       AND (NEW.total_score IS DISTINCT FROM OLD.total_score
            OR NEW.grade_symbol IS DISTINCT FROM OLD.grade_symbol
            OR NEW.grade_points IS DISTINCT FROM OLD.grade_points)
       AND COALESCE(current_setting('app.allow_correction', true), 'off') <> 'on' THEN
        RAISE EXCEPTION 'Published results are immutable; use the correction workflow (result_id=%)', OLD.result_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_results_guard ON course_results;
CREATE TRIGGER trg_results_guard
    BEFORE UPDATE ON course_results
    FOR EACH ROW EXECUTE FUNCTION fn_guard_published_update();

-- Auto-audit result status transitions (supplements app-level audit logs)
CREATE OR REPLACE FUNCTION fn_audit_result_transition()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.status IS DISTINCT FROM NEW.status THEN
        INSERT INTO audit_logs (user_id, username, role, action, entity_type, entity_id, previous_value, new_value, reason, timestamp)
        VALUES (
            NULL, 'system', 'system',
            'RESULT_STATUS_CHANGED',
            'course_result',
            NEW.result_id,
            OLD.status,
            NEW.status,
            'trigger',
            NOW()
        );
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_results_audit ON course_results;
CREATE TRIGGER trg_results_audit
    AFTER UPDATE ON course_results
    FOR EACH ROW EXECUTE FUNCTION fn_audit_result_transition();

-- ============================================================
-- 5. PROCEDURES (transactional batch operations)
-- ============================================================

-- Publish all approved results for a course/term in one transaction
CREATE OR REPLACE PROCEDURE sp_publish_course_results(
    p_course_id BIGINT,
    p_session_id BIGINT,
    p_semester_id BIGINT
)
LANGUAGE plpgsql AS $$
BEGIN
    -- Guard: only Approved results may be published
    IF EXISTS (
        SELECT 1 FROM course_results r
        JOIN course_registrations reg ON r.registration_id = reg.registration_id
        WHERE reg.course_id = p_course_id
          AND r.session_id = p_session_id
          AND r.semester_id = p_semester_id
          AND r.status NOT IN ('Approved', 'Published')
    ) THEN
        RAISE EXCEPTION 'Not all results are approved for this course/term';
    END IF;

    UPDATE course_results r
       SET status = 'Published'
      FROM course_registrations reg
     WHERE r.registration_id = reg.registration_id
       AND reg.course_id = p_course_id
       AND r.session_id = p_session_id
       AND r.semester_id = p_semester_id
       AND r.status = 'Approved';
END;
$$;

-- Bulk approve submitted results for a course/term
CREATE OR REPLACE PROCEDURE sp_approve_course_results(
    p_course_id BIGINT,
    p_session_id BIGINT,
    p_semester_id BIGINT
)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE course_results r
       SET status = 'Approved'
      FROM course_registrations reg
     WHERE r.registration_id = reg.registration_id
       AND reg.course_id = p_course_id
       AND r.session_id = p_session_id
       AND r.semester_id = p_semester_id
       AND r.status = 'Under Review';
END;
$$;

COMMIT;
