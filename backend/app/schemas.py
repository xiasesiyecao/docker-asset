from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    username: str
    password: str

    @field_validator("username", "password")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("field is required")
        return value.strip()


class AuthUser(BaseModel):
    username: str
    displayName: str


class LoginResponse(BaseModel):
    token: str
    user: AuthUser


class BuildSourceInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int | None = None
    sourceType: str
    gitlabProjectUrl: str
    gitlabProjectName: str | None = None
    branchOrTag: str | None = None
    buildFilePath: str
    buildContextPath: str | None = None
    ciFilePath: str | None = None
    scriptFilePath: str | None = None
    sourceDesc: str | None = None
    snapshotContent: str | None = None
    snapshotFormat: str | None = None
    snapshotSourceMode: str | None = None

    @field_validator("sourceType", "gitlabProjectUrl", "buildFilePath")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("field is required")
        return value.strip()


class DependencyInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    dependencyName: str | None = None
    dependencyVersion: str | None = None
    dependencyType: str | None = None


class ImageAssetPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int | None = None
    imageName: str
    imageAlias: str | None = None
    harborProject: str
    harborRepository: str
    commonTags: str | None = None
    usageDesc: str
    teamName: str | None = None
    ownerName: str
    ownerEmail: str | None = None
    status: str
    reuseLevel: str | None = None
    runtimeType: str | None = None
    baseImage: str | None = None
    contentSummary: str | None = None
    startupDesc: str | None = None
    envDesc: str | None = None
    volumeDesc: str | None = None
    portDesc: str | None = None
    confidenceLevel: str | None = None
    lastVerifiedAt: str | None = None
    lastVerifiedBy: str | None = None
    remark: str | None = None
    buildSources: list[BuildSourceInput] = Field(min_length=1)
    dependencies: list[DependencyInput] = Field(default_factory=list)

    @field_validator("imageName", "harborProject", "harborRepository", "usageDesc", "ownerName", "status")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("field is required")
        return value.strip()


class SnapshotView(BaseModel):
    id: int | None = None
    contentText: str | None = None
    contentFormat: str | None = None
    versionNo: int | None = None
    isLatest: int | None = None
    sourceMode: str | None = None
    createdBy: str | None = None
    createdAt: str | None = None


class SnapshotVersionView(BaseModel):
    id: int | None = None
    contentFormat: str | None = None
    versionNo: int | None = None
    isLatest: int | None = None
    sourceMode: str | None = None
    createdBy: str | None = None
    createdAt: str | None = None


class BuildSourceView(BaseModel):
    id: int | None = None
    sourceType: str | None = None
    gitlabProjectUrl: str | None = None
    gitlabProjectName: str | None = None
    branchOrTag: str | None = None
    buildFilePath: str | None = None
    buildContextPath: str | None = None
    ciFilePath: str | None = None
    scriptFilePath: str | None = None
    sourceDesc: str | None = None
    latestSnapshot: SnapshotView | None = None
    snapshotHistory: list[SnapshotVersionView] = Field(default_factory=list)


class DependencyView(BaseModel):
    id: int | None = None
    dependencyName: str | None = None
    dependencyVersion: str | None = None
    dependencyType: str | None = None


class ImageAssetResponse(BaseModel):
    id: int
    assetCode: str
    imageName: str
    imageAlias: str | None = None
    harborProject: str
    harborRepository: str
    commonTags: str | None = None
    usageDesc: str | None = None
    teamName: str | None = None
    ownerName: str | None = None
    ownerEmail: str | None = None
    status: str | None = None
    reuseLevel: str | None = None
    runtimeType: str | None = None
    baseImage: str | None = None
    contentSummary: str | None = None
    startupDesc: str | None = None
    envDesc: str | None = None
    volumeDesc: str | None = None
    portDesc: str | None = None
    confidenceLevel: str | None = None
    lastVerifiedAt: str | None = None
    lastVerifiedBy: str | None = None
    remark: str | None = None
    buildSources: list[BuildSourceView] = Field(default_factory=list)
    dependencies: list[DependencyView] = Field(default_factory=list)


class PageResponse(BaseModel):
    total: int
    records: list[ImageAssetResponse]


class ApiResponse(BaseModel):
    success: bool = True
    data: Any = None
    message: str = "OK"
