BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001_initial_unified

CREATE TABLE learner_profiles (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    target_topic VARCHAR(255) NOT NULL, 
    age INTEGER, 
    age_band VARCHAR(32) NOT NULL, 
    prior_knowledge_level VARCHAR(32) NOT NULL, 
    pace VARCHAR(32) NOT NULL, 
    language VARCHAR(16) NOT NULL, 
    profile_payload JSON NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_learner_profiles_user_ref ON learner_profiles (user_ref);

CREATE TABLE rubrics (
    id VARCHAR(36) NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    passing_threshold FLOAT NOT NULL, 
    evaluation_methodology VARCHAR(64) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE TABLE rubric_criteria (
    id VARCHAR(36) NOT NULL, 
    rubric_id VARCHAR(36) NOT NULL, 
    name VARCHAR(255) NOT NULL, 
    description TEXT NOT NULL, 
    weight FLOAT NOT NULL, 
    levels_spec JSON NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(rubric_id) REFERENCES rubrics (id) ON DELETE CASCADE
);

CREATE INDEX ix_rubric_criteria_rubric_id ON rubric_criteria (rubric_id);

CREATE TABLE courses (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    profile_id VARCHAR(36), 
    topic VARCHAR(255) NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    description TEXT NOT NULL, 
    learning_outcomes JSON NOT NULL, 
    is_catalog_seed BOOLEAN NOT NULL, 
    status VARCHAR(32) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(profile_id) REFERENCES learner_profiles (id) ON DELETE SET NULL
);

CREATE INDEX ix_courses_user_ref ON courses (user_ref);

CREATE INDEX ix_courses_topic ON courses (topic);

CREATE TABLE course_modules (
    id VARCHAR(36) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    order_index INTEGER NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    description TEXT NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE
);

CREATE INDEX idx_course_modules_order ON course_modules (course_id, order_index);

CREATE TABLE course_levels (
    id VARCHAR(36) NOT NULL, 
    module_id VARCHAR(36) NOT NULL, 
    rubric_id VARCHAR(36), 
    order_index INTEGER NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    learning_objectives JSON NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(module_id) REFERENCES course_modules (id) ON DELETE CASCADE, 
    FOREIGN KEY(rubric_id) REFERENCES rubrics (id) ON DELETE SET NULL
);

CREATE INDEX idx_course_levels_order ON course_levels (module_id, order_index);

CREATE TABLE course_activities (
    id VARCHAR(36) NOT NULL, 
    level_id VARCHAR(36) NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    kind VARCHAR(64) NOT NULL, 
    instructions TEXT NOT NULL, 
    content_markdown TEXT, 
    estimated_minutes INTEGER NOT NULL, 
    extra_metadata JSON NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(level_id) REFERENCES course_levels (id) ON DELETE CASCADE
);

CREATE INDEX ix_course_activities_level_id ON course_activities (level_id);

CREATE TABLE glossary_terms (
    id VARCHAR(36) NOT NULL, 
    course_id VARCHAR(36), 
    topic VARCHAR(255) NOT NULL, 
    term VARCHAR(255) NOT NULL, 
    definition TEXT NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE
);

CREATE INDEX idx_glossary_topic_term ON glossary_terms (topic, term);

CREATE TABLE user_course_progress (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    level_id VARCHAR(36) NOT NULL, 
    status VARCHAR(32) NOT NULL, 
    mastery_score FLOAT, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_user_level_progress UNIQUE (user_ref, level_id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE, 
    FOREIGN KEY(level_id) REFERENCES course_levels (id) ON DELETE CASCADE
);

CREATE INDEX ix_user_course_progress_user_ref ON user_course_progress (user_ref);

CREATE TABLE user_activity_progress (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    activity_id VARCHAR(36) NOT NULL, 
    progress_ratio FLOAT NOT NULL, 
    artifacts JSON NOT NULL, 
    notes TEXT, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_user_activity_progress UNIQUE (user_ref, activity_id), 
    FOREIGN KEY(activity_id) REFERENCES course_activities (id) ON DELETE CASCADE
);

CREATE INDEX ix_user_activity_progress_user_ref ON user_activity_progress (user_ref);

CREATE TABLE evaluations (
    id VARCHAR(36) NOT NULL, 
    user_ref VARCHAR(128) NOT NULL, 
    course_id VARCHAR(36) NOT NULL, 
    level_id VARCHAR(36) NOT NULL, 
    rubric_id VARCHAR(36), 
    overall_score FLOAT NOT NULL, 
    objective_met BOOLEAN NOT NULL, 
    signal_payload JSON NOT NULL, 
    evaluated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(course_id) REFERENCES courses (id) ON DELETE CASCADE, 
    FOREIGN KEY(level_id) REFERENCES course_levels (id) ON DELETE CASCADE, 
    FOREIGN KEY(rubric_id) REFERENCES rubrics (id) ON DELETE SET NULL
);

CREATE INDEX ix_evaluations_user_ref ON evaluations (user_ref);

CREATE TABLE ai_traces (
    id VARCHAR(36) NOT NULL, 
    trace_id VARCHAR(64) NOT NULL, 
    agent_name VARCHAR(64) NOT NULL, 
    user_ref VARCHAR(128), 
    model_name VARCHAR(64) NOT NULL, 
    prompt_version VARCHAR(32) NOT NULL, 
    latency_ms INTEGER NOT NULL, 
    total_tokens INTEGER NOT NULL, 
    schema_valid BOOLEAN NOT NULL, 
    error_detail TEXT, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_ai_traces_trace_id ON ai_traces (trace_id);

CREATE INDEX ix_ai_traces_agent_name ON ai_traces (agent_name);

CREATE TABLE outbox_events (
    id VARCHAR(36) NOT NULL, 
    event_type VARCHAR(128) NOT NULL, 
    aggregate_id VARCHAR(128) NOT NULL, 
    trace_id VARCHAR(64), 
    payload JSON NOT NULL, 
    status VARCHAR(32) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    processed_at TIMESTAMP WITH TIME ZONE, 
    PRIMARY KEY (id)
);

CREATE INDEX idx_outbox_pending ON outbox_events (status, created_at);

INSERT INTO alembic_version (version_num) VALUES ('0001_initial_unified') RETURNING alembic_version.version_num;

-- Running upgrade 0001_initial_unified -> 0002_universal_ai_config

CREATE TABLE ai_provider_configs (
    id VARCHAR(36) NOT NULL, 
    capability VARCHAR(64) NOT NULL, 
    provider_type VARCHAR(32) NOT NULL, 
    base_url VARCHAR(255), 
    model_name VARCHAR(128) NOT NULL, 
    api_key_env_var VARCHAR(64), 
    is_active BOOLEAN NOT NULL, 
    priority INTEGER NOT NULL, 
    rate_limit_rpm INTEGER NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX idx_ai_provider_cap_prio ON ai_provider_configs (capability, is_active, priority);

ALTER TABLE courses ADD COLUMN parent_course_id VARCHAR(36);

ALTER TABLE courses ADD COLUMN generation_metadata JSON DEFAULT '{}' NOT NULL;

ALTER TABLE courses ADD CONSTRAINT fk_courses_parent_course_id FOREIGN KEY(parent_course_id) REFERENCES courses (id) ON DELETE SET NULL;

UPDATE alembic_version SET version_num='0002_universal_ai_config' WHERE alembic_version.version_num = '0001_initial_unified';

COMMIT;

