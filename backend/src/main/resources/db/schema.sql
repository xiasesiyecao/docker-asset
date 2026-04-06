CREATE TABLE IF NOT EXISTS image_asset (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    asset_code VARCHAR(64) NOT NULL UNIQUE,
    image_name VARCHAR(255) NOT NULL,
    image_alias VARCHAR(255),
    harbor_project VARCHAR(255) NOT NULL,
    harbor_repository VARCHAR(255) NOT NULL,
    common_tags VARCHAR(500),
    usage_desc TEXT,
    team_name VARCHAR(255),
    owner_name VARCHAR(100) NOT NULL,
    owner_email VARCHAR(255),
    status VARCHAR(32) NOT NULL DEFAULT 'draft',
    reuse_level VARCHAR(32) DEFAULT 'recommended',
    runtime_type VARCHAR(64),
    base_image VARCHAR(255),
    content_summary TEXT,
    startup_desc TEXT,
    env_desc TEXT,
    volume_desc TEXT,
    port_desc VARCHAR(255),
    confidence_level VARCHAR(32) DEFAULT 'medium',
    last_verified_at DATETIME NULL,
    last_verified_by VARCHAR(100),
    remark TEXT,
    created_by VARCHAR(100) NOT NULL,
    created_at DATETIME NOT NULL,
    updated_by VARCHAR(100) NOT NULL,
    updated_at DATETIME NOT NULL,
    is_deleted TINYINT NOT NULL DEFAULT 0
);

CREATE INDEX idx_image_name ON image_asset (image_name);
CREATE INDEX idx_harbor_repo ON image_asset (harbor_project, harbor_repository);
CREATE INDEX idx_owner_name ON image_asset (owner_name);
CREATE INDEX idx_status ON image_asset (status);
CREATE INDEX idx_runtime_type ON image_asset (runtime_type);

CREATE TABLE IF NOT EXISTS build_source (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    image_asset_id BIGINT NOT NULL,
    source_type VARCHAR(32) NOT NULL,
    gitlab_project_url VARCHAR(500) NOT NULL,
    gitlab_project_name VARCHAR(255),
    branch_or_tag VARCHAR(255),
    build_file_path VARCHAR(500) NOT NULL,
    build_context_path VARCHAR(500),
    ci_file_path VARCHAR(500),
    script_file_path VARCHAR(500),
    source_desc TEXT,
    created_by VARCHAR(100) NOT NULL,
    created_at DATETIME NOT NULL,
    updated_by VARCHAR(100) NOT NULL,
    updated_at DATETIME NOT NULL,
    is_deleted TINYINT NOT NULL DEFAULT 0,
    CONSTRAINT fk_build_source_asset FOREIGN KEY (image_asset_id) REFERENCES image_asset (id)
);

CREATE INDEX idx_build_source_asset_id ON build_source (image_asset_id);
CREATE INDEX idx_build_source_project_name ON build_source (gitlab_project_name);
CREATE INDEX idx_build_source_type ON build_source (source_type);

CREATE TABLE IF NOT EXISTS build_source_snapshot (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    build_source_id BIGINT NOT NULL,
    content_text LONGTEXT NOT NULL,
    content_format VARCHAR(32) NOT NULL,
    version_no INT NOT NULL,
    is_latest TINYINT NOT NULL DEFAULT 1,
    source_mode VARCHAR(32) NOT NULL DEFAULT 'manual_input',
    created_by VARCHAR(100) NOT NULL,
    created_at DATETIME NOT NULL,
    CONSTRAINT fk_snapshot_build_source FOREIGN KEY (build_source_id) REFERENCES build_source (id)
);

CREATE INDEX idx_snapshot_build_source_id ON build_source_snapshot (build_source_id);
CREATE INDEX idx_snapshot_latest ON build_source_snapshot (build_source_id, is_latest);

CREATE TABLE IF NOT EXISTS image_dependency_tag (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    image_asset_id BIGINT NOT NULL,
    dependency_name VARCHAR(100) NOT NULL,
    dependency_version VARCHAR(100),
    dependency_type VARCHAR(64),
    created_by VARCHAR(100) NOT NULL,
    created_at DATETIME NOT NULL,
    CONSTRAINT fk_dependency_asset FOREIGN KEY (image_asset_id) REFERENCES image_asset (id)
);

CREATE INDEX idx_dependency_asset_id ON image_dependency_tag (image_asset_id);
CREATE INDEX idx_dependency_name ON image_dependency_tag (dependency_name);

CREATE TABLE IF NOT EXISTS asset_change_log (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    image_asset_id BIGINT NOT NULL,
    operation_type VARCHAR(32) NOT NULL,
    changed_fields TEXT,
    change_remark TEXT,
    created_by VARCHAR(100) NOT NULL,
    created_at DATETIME NOT NULL,
    CONSTRAINT fk_change_log_asset FOREIGN KEY (image_asset_id) REFERENCES image_asset (id)
);

CREATE INDEX idx_change_log_asset_id ON asset_change_log (image_asset_id);
