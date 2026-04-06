from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time
from collections import defaultdict
from datetime import datetime
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.status import HTTP_401_UNAUTHORIZED, HTTP_404_NOT_FOUND, HTTP_422_UNPROCESSABLE_ENTITY

from app.database import get_connection, init_db
from app.schemas import (
    ApiResponse,
    AuthUser,
    BuildSourceInput,
    BuildSourceView,
    DependencyView,
    ImageAssetPayload,
    ImageAssetResponse,
    LoginRequest,
    LoginResponse,
    PageResponse,
    SnapshotVersionView,
    SnapshotView,
)

STATUS_OPTIONS = ["draft", "confirmed", "pending_verify", "deprecated"]
REUSE_LEVEL_OPTIONS = ["recommended", "cautious", "not_recommended"]
CONFIDENCE_OPTIONS = ["high", "medium", "low"]
RUNTIME_OPTIONS = ["java", "python", "nodejs", "go", "nginx", "base", "other"]
SOURCE_TYPE_OPTIONS = ["dockerfile", "custom_build_config", "ci_config", "shell_script", "other"]
CONTENT_FORMAT_OPTIONS = ["dockerfile", "yaml", "shell", "plain_text"]
SOURCE_MODE_OPTIONS = ["manual_input", "copied_from_gitlab"]
DEPENDENCY_TYPE_OPTIONS = ["runtime", "tool", "middleware", "client", "other"]
ADMIN_USERNAME = os.getenv("DOCKER_ASSET_ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("DOCKER_ASSET_ADMIN_PASSWORD", "admin123456")
AUTH_SECRET = os.getenv("DOCKER_ASSET_AUTH_SECRET", "docker-asset-dev-secret")
TOKEN_TTL_SECONDS = int(os.getenv("DOCKER_ASSET_TOKEN_TTL_SECONDS", "43200"))

app = FastAPI(title="Docker Asset Backend", docs_url="/swagger-ui.html")


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.exception_handler(HTTPException)
async def handle_http_exception(_, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=ApiResponse(success=False, message=str(exc.detail)).model_dump(),
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_exception(_, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=HTTP_422_UNPROCESSABLE_ENTITY,
        content=ApiResponse(success=False, message=str(exc)).model_dump(),
    )


def success(data: Any = None, message: str = "OK") -> dict[str, Any]:
    return ApiResponse(data=data, message=message).model_dump()


def now_text() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def normalize_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def normalize_datetime_text(value: str | None) -> str | None:
    cleaned = normalize_text(value)
    if cleaned is None:
        return None
    try:
        return datetime.fromisoformat(cleaned).replace(microsecond=0).isoformat()
    except ValueError as exc:
        raise HTTPException(HTTP_422_UNPROCESSABLE_ENTITY, "Invalid lastVerifiedAt format") from exc


def default_value(value: str | None, fallback: str) -> str:
    return normalize_text(value) or fallback


def default_operator(owner_name: str | None) -> str:
    return normalize_text(owner_name) or "system"


def generate_asset_code() -> str:
    return "IMG-" + datetime.now().strftime("%Y%m%d%H%M%S%f")


def create_token(username: str) -> str:
    expires_at = int(time.time()) + TOKEN_TTL_SECONDS
    payload = f"{username}:{expires_at}"
    payload_bytes = payload.encode("utf-8")
    encoded = base64.urlsafe_b64encode(payload_bytes).decode("utf-8").rstrip("=")
    signature = hmac.new(AUTH_SECRET.encode("utf-8"), encoded.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{encoded}.{signature}"


def decode_token(token: str) -> str:
    try:
        encoded, signature = token.split(".", 1)
    except ValueError as exc:
        raise HTTPException(HTTP_401_UNAUTHORIZED, "Invalid token") from exc

    expected_signature = hmac.new(
        AUTH_SECRET.encode("utf-8"),
        encoded.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(signature, expected_signature):
        raise HTTPException(HTTP_401_UNAUTHORIZED, "Invalid token")

    padding = "=" * (-len(encoded) % 4)
    try:
        payload = base64.urlsafe_b64decode(f"{encoded}{padding}").decode("utf-8")
        username, expires_at_text = payload.rsplit(":", 1)
        expires_at = int(expires_at_text)
    except Exception as exc:
        raise HTTPException(HTTP_401_UNAUTHORIZED, "Invalid token") from exc

    if expires_at < int(time.time()):
        raise HTTPException(HTTP_401_UNAUTHORIZED, "Login expired")
    return username


def require_auth(authorization: str | None = Header(default=None)) -> str:
    if authorization is None:
        raise HTTPException(HTTP_401_UNAUTHORIZED, "Please login first")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(HTTP_401_UNAUTHORIZED, "Invalid authorization header")
    return decode_token(token)


def to_asset_response(row: dict[str, Any]) -> ImageAssetResponse:
    return ImageAssetResponse(
        id=row["id"],
        assetCode=row["asset_code"],
        imageName=row["image_name"],
        imageAlias=row["image_alias"],
        harborProject=row["harbor_project"],
        harborRepository=row["harbor_repository"],
        commonTags=row["common_tags"],
        usageDesc=row["usage_desc"],
        teamName=row["team_name"],
        ownerName=row["owner_name"],
        ownerEmail=row["owner_email"],
        status=row["status"],
        reuseLevel=row["reuse_level"],
        runtimeType=row["runtime_type"],
        baseImage=row["base_image"],
        contentSummary=row["content_summary"],
        startupDesc=row["startup_desc"],
        envDesc=row["env_desc"],
        volumeDesc=row["volume_desc"],
        portDesc=row["port_desc"],
        confidenceLevel=row["confidence_level"],
        lastVerifiedAt=row["last_verified_at"],
        lastVerifiedBy=row["last_verified_by"],
        remark=row["remark"],
    )


def to_snapshot_view(row: dict[str, Any]) -> SnapshotView:
    return SnapshotView(
        id=row["id"],
        contentText=row["content_text"],
        contentFormat=row["content_format"],
        versionNo=row["version_no"],
        isLatest=row["is_latest"],
        sourceMode=row["source_mode"],
        createdBy=row["created_by"],
        createdAt=row["created_at"],
    )


def to_snapshot_history_item(row: dict[str, Any]) -> SnapshotVersionView:
    return SnapshotVersionView(
        id=row["id"],
        contentFormat=row["content_format"],
        versionNo=row["version_no"],
        isLatest=row["is_latest"],
        sourceMode=row["source_mode"],
        createdBy=row["created_by"],
        createdAt=row["created_at"],
    )


def load_snapshot_map(connection, source_ids: list[int]) -> dict[int, list[dict[str, Any]]]:
    if not source_ids:
        return {}
    placeholders = ",".join("?" for _ in source_ids)
    rows = connection.execute(
        f"""
        SELECT *
        FROM build_source_snapshot
        WHERE build_source_id IN ({placeholders})
        ORDER BY version_no DESC
        """,
        source_ids,
    ).fetchall()
    snapshot_map: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        snapshot_map[row["build_source_id"]].append(dict(row))
    return snapshot_map


def load_build_sources(connection, asset_id: int) -> list[BuildSourceView]:
    source_rows = connection.execute(
        """
        SELECT *
        FROM build_source
        WHERE image_asset_id = ? AND is_deleted = 0
        ORDER BY id ASC
        """,
        (asset_id,),
    ).fetchall()
    source_ids = [row["id"] for row in source_rows]
    snapshot_map = load_snapshot_map(connection, source_ids)
    build_sources: list[BuildSourceView] = []
    for source_row in source_rows:
        snapshots = snapshot_map.get(source_row["id"], [])
        latest_snapshot = next((row for row in snapshots if row["is_latest"] == 1), snapshots[0] if snapshots else None)
        build_sources.append(
            BuildSourceView(
                id=source_row["id"],
                sourceType=source_row["source_type"],
                gitlabProjectUrl=source_row["gitlab_project_url"],
                gitlabProjectName=source_row["gitlab_project_name"],
                branchOrTag=source_row["branch_or_tag"],
                buildFilePath=source_row["build_file_path"],
                buildContextPath=source_row["build_context_path"],
                ciFilePath=source_row["ci_file_path"],
                scriptFilePath=source_row["script_file_path"],
                sourceDesc=source_row["source_desc"],
                latestSnapshot=to_snapshot_view(latest_snapshot) if latest_snapshot else None,
                snapshotHistory=[to_snapshot_history_item(row) for row in snapshots],
            )
        )
    return build_sources


def load_dependencies(connection, asset_id: int) -> list[DependencyView]:
    rows = connection.execute(
        """
        SELECT *
        FROM image_dependency_tag
        WHERE image_asset_id = ?
        ORDER BY id ASC
        """,
        (asset_id,),
    ).fetchall()
    return [
        DependencyView(
            id=row["id"],
            dependencyName=row["dependency_name"],
            dependencyVersion=row["dependency_version"],
            dependencyType=row["dependency_type"],
        )
        for row in rows
    ]


def sync_snapshot(connection, build_source_id: int, source: BuildSourceInput, operator: str, current_time: str) -> None:
    snapshot_content = normalize_text(source.snapshotContent)
    if snapshot_content is None:
        return
    latest_row = connection.execute(
        """
        SELECT *
        FROM build_source_snapshot
        WHERE build_source_id = ? AND is_latest = 1
        ORDER BY version_no DESC
        LIMIT 1
        """,
        (build_source_id,),
    ).fetchone()
    snapshot_format = default_value(source.snapshotFormat, "plain_text")
    source_mode = default_value(source.snapshotSourceMode, "manual_input")
    if latest_row and (
        snapshot_content == latest_row["content_text"]
        and snapshot_format == latest_row["content_format"]
        and source_mode == latest_row["source_mode"]
    ):
        return
    if latest_row:
        connection.execute(
            "UPDATE build_source_snapshot SET is_latest = 0 WHERE id = ?",
            (latest_row["id"],),
        )
    next_version = 1 if latest_row is None else latest_row["version_no"] + 1
    connection.execute(
        """
        INSERT INTO build_source_snapshot (
            build_source_id, content_text, content_format, version_no, is_latest, source_mode, created_by, created_at
        )
        VALUES (?, ?, ?, ?, 1, ?, ?, ?)
        """,
        (build_source_id, snapshot_content, snapshot_format, next_version, source_mode, operator, current_time),
    )


def sync_build_sources(connection, asset_id: int, payload: ImageAssetPayload) -> None:
    current_time = now_text()
    operator = default_operator(payload.ownerName)
    existing_rows = connection.execute(
        """
        SELECT *
        FROM build_source
        WHERE image_asset_id = ? AND is_deleted = 0
        """,
        (asset_id,),
    ).fetchall()
    existing_map = {row["id"]: dict(row) for row in existing_rows}
    keep_ids: set[int] = set()

    for source in payload.buildSources:
        source_type = source.sourceType.strip()
        gitlab_project_url = source.gitlabProjectUrl.strip()
        build_file_path = source.buildFilePath.strip()
        if source.id is not None and source.id in existing_map:
            build_source_id = source.id
            connection.execute(
                """
                UPDATE build_source
                SET source_type = ?, gitlab_project_url = ?, gitlab_project_name = ?, branch_or_tag = ?,
                    build_file_path = ?, build_context_path = ?, ci_file_path = ?, script_file_path = ?,
                    source_desc = ?, updated_by = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    source_type,
                    gitlab_project_url,
                    normalize_text(source.gitlabProjectName),
                    normalize_text(source.branchOrTag),
                    build_file_path,
                    normalize_text(source.buildContextPath),
                    normalize_text(source.ciFilePath),
                    normalize_text(source.scriptFilePath),
                    normalize_text(source.sourceDesc),
                    operator,
                    current_time,
                    build_source_id,
                ),
            )
        else:
            cursor = connection.execute(
                """
                INSERT INTO build_source (
                    image_asset_id, source_type, gitlab_project_url, gitlab_project_name, branch_or_tag,
                    build_file_path, build_context_path, ci_file_path, script_file_path, source_desc,
                    created_by, created_at, updated_by, updated_at, is_deleted
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    asset_id,
                    source_type,
                    gitlab_project_url,
                    normalize_text(source.gitlabProjectName),
                    normalize_text(source.branchOrTag),
                    build_file_path,
                    normalize_text(source.buildContextPath),
                    normalize_text(source.ciFilePath),
                    normalize_text(source.scriptFilePath),
                    normalize_text(source.sourceDesc),
                    operator,
                    current_time,
                    operator,
                    current_time,
                ),
            )
            build_source_id = cursor.lastrowid
        keep_ids.add(build_source_id)
        sync_snapshot(connection, build_source_id, source, operator, current_time)

    delete_ids = [row["id"] for row in existing_rows if row["id"] not in keep_ids]
    if delete_ids:
        placeholders = ",".join("?" for _ in delete_ids)
        connection.execute(
            f"DELETE FROM build_source_snapshot WHERE build_source_id IN ({placeholders})",
            delete_ids,
        )
        connection.execute(f"DELETE FROM build_source WHERE id IN ({placeholders})", delete_ids)


def sync_dependencies(connection, asset_id: int, payload: ImageAssetPayload) -> None:
    connection.execute("DELETE FROM image_dependency_tag WHERE image_asset_id = ?", (asset_id,))
    current_time = now_text()
    operator = default_operator(payload.ownerName)
    for dependency in payload.dependencies:
        dependency_name = normalize_text(dependency.dependencyName)
        if dependency_name is None:
            continue
        connection.execute(
            """
            INSERT INTO image_dependency_tag (
                image_asset_id, dependency_name, dependency_version, dependency_type, created_by, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                asset_id,
                dependency_name,
                normalize_text(dependency.dependencyVersion),
                normalize_text(dependency.dependencyType),
                operator,
                current_time,
            ),
        )


def save_asset_fields(payload: ImageAssetPayload) -> dict[str, Any]:
    current_time = now_text()
    operator = default_operator(payload.ownerName)
    return {
        "image_name": payload.imageName.strip(),
        "image_alias": normalize_text(payload.imageAlias),
        "harbor_project": payload.harborProject.strip(),
        "harbor_repository": payload.harborRepository.strip(),
        "common_tags": normalize_text(payload.commonTags),
        "usage_desc": payload.usageDesc.strip(),
        "team_name": normalize_text(payload.teamName),
        "owner_name": payload.ownerName.strip(),
        "owner_email": normalize_text(payload.ownerEmail),
        "status": payload.status.strip(),
        "reuse_level": default_value(payload.reuseLevel, "recommended"),
        "runtime_type": normalize_text(payload.runtimeType),
        "base_image": normalize_text(payload.baseImage),
        "content_summary": normalize_text(payload.contentSummary),
        "startup_desc": normalize_text(payload.startupDesc),
        "env_desc": normalize_text(payload.envDesc),
        "volume_desc": normalize_text(payload.volumeDesc),
        "port_desc": normalize_text(payload.portDesc),
        "confidence_level": default_value(payload.confidenceLevel, "medium"),
        "last_verified_at": normalize_datetime_text(payload.lastVerifiedAt),
        "last_verified_by": normalize_text(payload.lastVerifiedBy),
        "remark": normalize_text(payload.remark),
        "updated_by": operator,
        "updated_at": current_time,
        "created_by": operator,
        "created_at": current_time,
    }


@app.get("/api/health")
def health():
    return success({"status": "ok"})


@app.post("/api/auth/login")
def login(payload: LoginRequest):
    if payload.username != ADMIN_USERNAME or payload.password != ADMIN_PASSWORD:
        raise HTTPException(HTTP_401_UNAUTHORIZED, "用户名或密码错误")
    user = AuthUser(username=ADMIN_USERNAME, displayName="系统管理员")
    response = LoginResponse(token=create_token(user.username), user=user)
    return success(response.model_dump(), "Login success")


@app.get("/api/auth/me")
def get_current_user(username: str = Depends(require_auth)):
    return success(AuthUser(username=username, displayName="系统管理员").model_dump())


@app.get("/api/assets")
def page_assets(
    current: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    keyword: str | None = None,
    harborProject: str | None = None,
    status: str | None = None,
    ownerName: str | None = None,
    runtimeType: str | None = None,
    _: str = Depends(require_auth),
):
    filters = ["is_deleted = 0"]
    values: list[Any] = []
    if normalize_text(harborProject):
        filters.append("harbor_project = ?")
        values.append(normalize_text(harborProject))
    if normalize_text(status):
        filters.append("status = ?")
        values.append(normalize_text(status))
    if normalize_text(ownerName):
        filters.append("owner_name = ?")
        values.append(normalize_text(ownerName))
    if normalize_text(runtimeType):
        filters.append("runtime_type = ?")
        values.append(normalize_text(runtimeType))
    if normalize_text(keyword):
        keyword_value = f"%{normalize_text(keyword)}%"
        filters.append(
            "(image_name LIKE ? OR image_alias LIKE ? OR harbor_repository LIKE ? OR usage_desc LIKE ?)"
        )
        values.extend([keyword_value, keyword_value, keyword_value, keyword_value])
    where_clause = " AND ".join(filters)
    offset = (current - 1) * size
    with get_connection() as connection:
        total = connection.execute(
            f"SELECT COUNT(*) AS total FROM image_asset WHERE {where_clause}",
            values,
        ).fetchone()["total"]
        rows = connection.execute(
            f"""
            SELECT *
            FROM image_asset
            WHERE {where_clause}
            ORDER BY updated_at DESC
            LIMIT ? OFFSET ?
            """,
            [*values, size, offset],
        ).fetchall()
    records = [to_asset_response(dict(row)).model_dump() for row in rows]
    return success(PageResponse(total=total, records=records).model_dump())


@app.get("/api/assets/{asset_id}")
def get_asset_detail(asset_id: int, _: str = Depends(require_auth)):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM image_asset
            WHERE id = ? AND is_deleted = 0
            """,
            (asset_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(HTTP_404_NOT_FOUND, f"Asset not found: {asset_id}")
        detail = to_asset_response(dict(row))
        detail.buildSources = load_build_sources(connection, asset_id)
        detail.dependencies = load_dependencies(connection, asset_id)
    return success(detail.model_dump())


@app.post("/api/assets")
def create_asset(payload: ImageAssetPayload, _: str = Depends(require_auth)):
    asset_fields = save_asset_fields(payload)
    asset_code = generate_asset_code()
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO image_asset (
                asset_code, image_name, image_alias, harbor_project, harbor_repository, common_tags, usage_desc,
                team_name, owner_name, owner_email, status, reuse_level, runtime_type, base_image, content_summary,
                startup_desc, env_desc, volume_desc, port_desc, confidence_level, last_verified_at, last_verified_by,
                remark, created_by, created_at, updated_by, updated_at, is_deleted
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                asset_code,
                asset_fields["image_name"],
                asset_fields["image_alias"],
                asset_fields["harbor_project"],
                asset_fields["harbor_repository"],
                asset_fields["common_tags"],
                asset_fields["usage_desc"],
                asset_fields["team_name"],
                asset_fields["owner_name"],
                asset_fields["owner_email"],
                asset_fields["status"],
                asset_fields["reuse_level"],
                asset_fields["runtime_type"],
                asset_fields["base_image"],
                asset_fields["content_summary"],
                asset_fields["startup_desc"],
                asset_fields["env_desc"],
                asset_fields["volume_desc"],
                asset_fields["port_desc"],
                asset_fields["confidence_level"],
                asset_fields["last_verified_at"],
                asset_fields["last_verified_by"],
                asset_fields["remark"],
                asset_fields["created_by"],
                asset_fields["created_at"],
                asset_fields["updated_by"],
                asset_fields["updated_at"],
            ),
        )
        asset_id = cursor.lastrowid
        sync_build_sources(connection, asset_id, payload)
        sync_dependencies(connection, asset_id, payload)
    return success(asset_id, "Created")


@app.put("/api/assets/{asset_id}")
def update_asset(asset_id: int, payload: ImageAssetPayload, _: str = Depends(require_auth)):
    asset_fields = save_asset_fields(payload)
    with get_connection() as connection:
        existing = connection.execute(
            "SELECT id, created_by, created_at FROM image_asset WHERE id = ? AND is_deleted = 0",
            (asset_id,),
        ).fetchone()
        if existing is None:
            raise HTTPException(HTTP_404_NOT_FOUND, f"Asset not found: {asset_id}")
        connection.execute(
            """
            UPDATE image_asset
            SET image_name = ?, image_alias = ?, harbor_project = ?, harbor_repository = ?, common_tags = ?,
                usage_desc = ?, team_name = ?, owner_name = ?, owner_email = ?, status = ?, reuse_level = ?,
                runtime_type = ?, base_image = ?, content_summary = ?, startup_desc = ?, env_desc = ?,
                volume_desc = ?, port_desc = ?, confidence_level = ?, last_verified_at = ?, last_verified_by = ?,
                remark = ?, updated_by = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                asset_fields["image_name"],
                asset_fields["image_alias"],
                asset_fields["harbor_project"],
                asset_fields["harbor_repository"],
                asset_fields["common_tags"],
                asset_fields["usage_desc"],
                asset_fields["team_name"],
                asset_fields["owner_name"],
                asset_fields["owner_email"],
                asset_fields["status"],
                asset_fields["reuse_level"],
                asset_fields["runtime_type"],
                asset_fields["base_image"],
                asset_fields["content_summary"],
                asset_fields["startup_desc"],
                asset_fields["env_desc"],
                asset_fields["volume_desc"],
                asset_fields["port_desc"],
                asset_fields["confidence_level"],
                asset_fields["last_verified_at"],
                asset_fields["last_verified_by"],
                asset_fields["remark"],
                asset_fields["updated_by"],
                asset_fields["updated_at"],
                asset_id,
            ),
        )
        sync_build_sources(connection, asset_id, payload)
        sync_dependencies(connection, asset_id, payload)
    return success(None, "Updated")


@app.get("/api/assets/metadata/options")
def get_metadata(_: str = Depends(require_auth)):
    return success(
        {
            "statusOptions": STATUS_OPTIONS,
            "reuseLevelOptions": REUSE_LEVEL_OPTIONS,
            "confidenceOptions": CONFIDENCE_OPTIONS,
            "runtimeOptions": RUNTIME_OPTIONS,
            "sourceTypeOptions": SOURCE_TYPE_OPTIONS,
            "contentFormatOptions": CONTENT_FORMAT_OPTIONS,
            "sourceModeOptions": SOURCE_MODE_OPTIONS,
            "dependencyTypeOptions": DEPENDENCY_TYPE_OPTIONS,
        }
    )
