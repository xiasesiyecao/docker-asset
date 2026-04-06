package com.example.dockerasset.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;

import java.time.LocalDateTime;

@TableName("build_source_snapshot")
public class BuildSourceSnapshot {

    @TableId(type = IdType.AUTO)
    private Long id;
    private Long buildSourceId;
    private String contentText;
    private String contentFormat;
    private Integer versionNo;
    private Integer isLatest;
    private String sourceMode;
    private String createdBy;
    private LocalDateTime createdAt;

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public Long getBuildSourceId() { return buildSourceId; }
    public void setBuildSourceId(Long buildSourceId) { this.buildSourceId = buildSourceId; }
    public String getContentText() { return contentText; }
    public void setContentText(String contentText) { this.contentText = contentText; }
    public String getContentFormat() { return contentFormat; }
    public void setContentFormat(String contentFormat) { this.contentFormat = contentFormat; }
    public Integer getVersionNo() { return versionNo; }
    public void setVersionNo(Integer versionNo) { this.versionNo = versionNo; }
    public Integer getIsLatest() { return isLatest; }
    public void setIsLatest(Integer isLatest) { this.isLatest = isLatest; }
    public String getSourceMode() { return sourceMode; }
    public void setSourceMode(String sourceMode) { this.sourceMode = sourceMode; }
    public String getCreatedBy() { return createdBy; }
    public void setCreatedBy(String createdBy) { this.createdBy = createdBy; }
    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }
}
