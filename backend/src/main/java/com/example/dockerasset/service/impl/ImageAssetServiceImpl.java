package com.example.dockerasset.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.example.dockerasset.common.PageResponse;
import com.example.dockerasset.dto.ImageAssetDetailResponse;
import com.example.dockerasset.dto.ImageAssetQuery;
import com.example.dockerasset.dto.ImageAssetSaveRequest;
import com.example.dockerasset.entity.BuildSource;
import com.example.dockerasset.entity.BuildSourceSnapshot;
import com.example.dockerasset.entity.ImageAsset;
import com.example.dockerasset.entity.ImageDependencyTag;
import com.example.dockerasset.mapper.BuildSourceMapper;
import com.example.dockerasset.mapper.BuildSourceSnapshotMapper;
import com.example.dockerasset.mapper.ImageAssetMapper;
import com.example.dockerasset.mapper.ImageDependencyTagMapper;
import com.example.dockerasset.service.ImageAssetService;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

@Service
public class ImageAssetServiceImpl implements ImageAssetService {

    private final ImageAssetMapper imageAssetMapper;
    private final BuildSourceMapper buildSourceMapper;
    private final BuildSourceSnapshotMapper buildSourceSnapshotMapper;
    private final ImageDependencyTagMapper dependencyTagMapper;

    public ImageAssetServiceImpl(ImageAssetMapper imageAssetMapper,
                                 BuildSourceMapper buildSourceMapper,
                                 BuildSourceSnapshotMapper buildSourceSnapshotMapper,
                                 ImageDependencyTagMapper dependencyTagMapper) {
        this.imageAssetMapper = imageAssetMapper;
        this.buildSourceMapper = buildSourceMapper;
        this.buildSourceSnapshotMapper = buildSourceSnapshotMapper;
        this.dependencyTagMapper = dependencyTagMapper;
    }

    @Override
    public PageResponse<ImageAssetDetailResponse> page(ImageAssetQuery query) {
        Page<ImageAsset> page = new Page<>(query.getCurrent(), query.getSize());
        LambdaQueryWrapper<ImageAsset> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(StringUtils.hasText(query.getHarborProject()), ImageAsset::getHarborProject, query.getHarborProject());
        wrapper.eq(StringUtils.hasText(query.getStatus()), ImageAsset::getStatus, query.getStatus());
        wrapper.eq(StringUtils.hasText(query.getOwnerName()), ImageAsset::getOwnerName, query.getOwnerName());
        wrapper.eq(StringUtils.hasText(query.getRuntimeType()), ImageAsset::getRuntimeType, query.getRuntimeType());
        if (StringUtils.hasText(query.getKeyword())) {
            wrapper.and(w -> w.like(ImageAsset::getImageName, query.getKeyword())
                .or().like(ImageAsset::getImageAlias, query.getKeyword())
                .or().like(ImageAsset::getHarborRepository, query.getKeyword())
                .or().like(ImageAsset::getUsageDesc, query.getKeyword()));
        }
        wrapper.orderByDesc(ImageAsset::getUpdatedAt);
        Page<ImageAsset> result = imageAssetMapper.selectPage(page, wrapper);
        List<ImageAssetDetailResponse> records = result.getRecords().stream()
            .map(this::toSimpleView)
            .collect(Collectors.toList());
        return new PageResponse<>(result.getTotal(), records);
    }

    @Override
    public ImageAssetDetailResponse detail(Long id) {
        ImageAsset asset = imageAssetMapper.selectById(id);
        if (asset == null) {
            return null;
        }
        ImageAssetDetailResponse response = toSimpleView(asset);
        response.setBuildSources(loadBuildSources(id));
        response.setDependencies(loadDependencies(id));
        return response;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public Long create(ImageAssetSaveRequest request) {
        ImageAsset asset = new ImageAsset();
        fillAsset(asset, request);
        asset.setAssetCode(generateAssetCode());
        imageAssetMapper.insert(asset);
        syncBuildSources(asset.getId(), request);
        syncDependencies(asset.getId(), request);
        return asset.getId();
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void update(Long id, ImageAssetSaveRequest request) {
        ImageAsset existing = imageAssetMapper.selectById(id);
        if (existing == null) {
            throw new IllegalArgumentException("Asset not found: " + id);
        }
        fillAsset(existing, request);
        existing.setUpdatedAt(LocalDateTime.now());
        imageAssetMapper.updateById(existing);
        syncBuildSources(id, request);
        syncDependencies(id, request);
    }

    @Override
    public Map<String, Object> metadata() {
        Map<String, Object> data = new LinkedHashMap<>();
        data.put("statusOptions", List.of("draft", "confirmed", "pending_verify", "deprecated"));
        data.put("reuseLevelOptions", List.of("recommended", "cautious", "not_recommended"));
        data.put("confidenceOptions", List.of("high", "medium", "low"));
        data.put("runtimeOptions", List.of("java", "python", "nodejs", "go", "nginx", "base", "other"));
        data.put("sourceTypeOptions", List.of("dockerfile", "custom_build_config", "ci_config", "shell_script", "other"));
        data.put("contentFormatOptions", List.of("dockerfile", "yaml", "shell", "plain_text"));
        data.put("sourceModeOptions", List.of("manual_input", "copied_from_gitlab"));
        data.put("dependencyTypeOptions", List.of("runtime", "tool", "middleware", "client", "other"));
        return data;
    }

    private void fillAsset(ImageAsset asset, ImageAssetSaveRequest request) {
        LocalDateTime now = LocalDateTime.now();
        if (asset.getCreatedAt() == null) {
            asset.setCreatedAt(now);
            asset.setCreatedBy(defaultOperator(request.getOwnerName()));
        }
        asset.setImageName(request.getImageName());
        asset.setImageAlias(request.getImageAlias());
        asset.setHarborProject(request.getHarborProject());
        asset.setHarborRepository(request.getHarborRepository());
        asset.setCommonTags(request.getCommonTags());
        asset.setUsageDesc(request.getUsageDesc());
        asset.setTeamName(request.getTeamName());
        asset.setOwnerName(request.getOwnerName());
        asset.setOwnerEmail(request.getOwnerEmail());
        asset.setStatus(request.getStatus());
        asset.setReuseLevel(defaultValue(request.getReuseLevel(), "recommended"));
        asset.setRuntimeType(request.getRuntimeType());
        asset.setBaseImage(request.getBaseImage());
        asset.setContentSummary(request.getContentSummary());
        asset.setStartupDesc(request.getStartupDesc());
        asset.setEnvDesc(request.getEnvDesc());
        asset.setVolumeDesc(request.getVolumeDesc());
        asset.setPortDesc(request.getPortDesc());
        asset.setConfidenceLevel(defaultValue(request.getConfidenceLevel(), "medium"));
        asset.setLastVerifiedAt(request.getLastVerifiedAt());
        asset.setLastVerifiedBy(request.getLastVerifiedBy());
        asset.setRemark(request.getRemark());
        asset.setUpdatedAt(now);
        asset.setUpdatedBy(defaultOperator(request.getOwnerName()));
        asset.setIsDeleted(0);
    }

    private void syncBuildSources(Long assetId, ImageAssetSaveRequest request) {
        LocalDateTime now = LocalDateTime.now();
        String operator = defaultOperator(request.getOwnerName());
        List<BuildSource> existingSources = buildSourceMapper.selectList(new QueryWrapper<BuildSource>().eq("image_asset_id", assetId));
        Map<Long, BuildSource> existingSourceMap = existingSources.stream()
            .filter(item -> item.getId() != null)
            .collect(Collectors.toMap(BuildSource::getId, item -> item));
        Set<Long> keepIds = new HashSet<>();

        for (ImageAssetSaveRequest.BuildSourceInput input : request.getBuildSources()) {
            BuildSource source = input.getId() == null ? null : existingSourceMap.get(input.getId());
            boolean isNew = source == null;
            if (isNew) {
                source = new BuildSource();
                source.setImageAssetId(assetId);
                source.setCreatedAt(now);
                source.setCreatedBy(operator);
                source.setIsDeleted(0);
            }
            source.setSourceType(input.getSourceType());
            source.setGitlabProjectUrl(input.getGitlabProjectUrl());
            source.setGitlabProjectName(input.getGitlabProjectName());
            source.setBranchOrTag(input.getBranchOrTag());
            source.setBuildFilePath(input.getBuildFilePath());
            source.setBuildContextPath(input.getBuildContextPath());
            source.setCiFilePath(input.getCiFilePath());
            source.setScriptFilePath(input.getScriptFilePath());
            source.setSourceDesc(input.getSourceDesc());
            source.setUpdatedAt(now);
            source.setUpdatedBy(operator);
            if (isNew) {
                buildSourceMapper.insert(source);
            } else {
                buildSourceMapper.updateById(source);
            }
            keepIds.add(source.getId());
            syncSnapshot(source.getId(), input, operator, now);
        }

        List<Long> deleteIds = existingSources.stream()
            .map(BuildSource::getId)
            .filter(existingId -> !keepIds.contains(existingId))
            .collect(Collectors.toList());
        if (!deleteIds.isEmpty()) {
            buildSourceSnapshotMapper.delete(new QueryWrapper<BuildSourceSnapshot>().in("build_source_id", deleteIds));
            buildSourceMapper.delete(new QueryWrapper<BuildSource>().in("id", deleteIds));
        }
    }

    private void syncDependencies(Long assetId, ImageAssetSaveRequest request) {
        dependencyTagMapper.delete(new QueryWrapper<ImageDependencyTag>().eq("image_asset_id", assetId));
        if (request.getDependencies() == null) {
            return;
        }
        LocalDateTime now = LocalDateTime.now();
        for (ImageAssetSaveRequest.DependencyInput input : request.getDependencies()) {
            if (!StringUtils.hasText(input.getDependencyName())) {
                continue;
            }
            ImageDependencyTag dependency = new ImageDependencyTag();
            dependency.setImageAssetId(assetId);
            dependency.setDependencyName(input.getDependencyName());
            dependency.setDependencyVersion(input.getDependencyVersion());
            dependency.setDependencyType(input.getDependencyType());
            dependency.setCreatedBy(defaultOperator(request.getOwnerName()));
            dependency.setCreatedAt(now);
            dependencyTagMapper.insert(dependency);
        }
    }

    private void syncSnapshot(Long buildSourceId,
                              ImageAssetSaveRequest.BuildSourceInput input,
                              String operator,
                              LocalDateTime now) {
        String snapshotContent = input.getSnapshotContent();
        if (!StringUtils.hasText(snapshotContent)) {
            return;
        }
        BuildSourceSnapshot latest = buildSourceSnapshotMapper.selectOne(
            new QueryWrapper<BuildSourceSnapshot>()
                .eq("build_source_id", buildSourceId)
                .eq("is_latest", 1)
                .orderByDesc("version_no")
                .last("limit 1"));

        String format = defaultValue(input.getSnapshotFormat(), "plain_text");
        String sourceMode = defaultValue(input.getSnapshotSourceMode(), "manual_input");
        if (latest != null
            && snapshotContent.equals(latest.getContentText())
            && format.equals(latest.getContentFormat())
            && sourceMode.equals(latest.getSourceMode())) {
            return;
        }

        if (latest != null) {
            latest.setIsLatest(0);
            buildSourceSnapshotMapper.updateById(latest);
        }

        BuildSourceSnapshot snapshot = new BuildSourceSnapshot();
        snapshot.setBuildSourceId(buildSourceId);
        snapshot.setContentText(snapshotContent);
        snapshot.setContentFormat(format);
        snapshot.setVersionNo(latest == null ? 1 : latest.getVersionNo() + 1);
        snapshot.setIsLatest(1);
        snapshot.setSourceMode(sourceMode);
        snapshot.setCreatedBy(operator);
        snapshot.setCreatedAt(now);
        buildSourceSnapshotMapper.insert(snapshot);
    }

    private List<ImageAssetDetailResponse.BuildSourceView> loadBuildSources(Long assetId) {
        List<BuildSource> sources = buildSourceMapper.selectList(new QueryWrapper<BuildSource>()
            .eq("image_asset_id", assetId)
            .orderByAsc("id"));
        Map<Long, List<BuildSourceSnapshot>> snapshotMap = loadSnapshotMap(
            sources.stream().map(BuildSource::getId).collect(Collectors.toList()));

        return sources.stream()
            .map(source -> {
                ImageAssetDetailResponse.BuildSourceView view = new ImageAssetDetailResponse.BuildSourceView();
                view.setId(source.getId());
                view.setSourceType(source.getSourceType());
                view.setGitlabProjectUrl(source.getGitlabProjectUrl());
                view.setGitlabProjectName(source.getGitlabProjectName());
                view.setBranchOrTag(source.getBranchOrTag());
                view.setBuildFilePath(source.getBuildFilePath());
                view.setBuildContextPath(source.getBuildContextPath());
                view.setCiFilePath(source.getCiFilePath());
                view.setScriptFilePath(source.getScriptFilePath());
                view.setSourceDesc(source.getSourceDesc());
                List<BuildSourceSnapshot> snapshots = snapshotMap.getOrDefault(source.getId(), List.of());
                view.setLatestSnapshot(toLatestSnapshot(snapshots));
                view.setSnapshotHistory(toSnapshotHistory(snapshots));
                return view;
            })
            .collect(Collectors.toList());
    }

    private Map<Long, List<BuildSourceSnapshot>> loadSnapshotMap(List<Long> sourceIds) {
        if (sourceIds.isEmpty()) {
            return Map.of();
        }
        List<BuildSourceSnapshot> snapshots = buildSourceSnapshotMapper.selectList(
            new QueryWrapper<BuildSourceSnapshot>()
                .in("build_source_id", sourceIds)
                .orderByDesc("version_no"));
        return snapshots.stream().collect(Collectors.groupingBy(
            BuildSourceSnapshot::getBuildSourceId,
            HashMap::new,
            Collectors.toList()));
    }

    private ImageAssetDetailResponse.SnapshotView toLatestSnapshot(List<BuildSourceSnapshot> snapshots) {
        return snapshots.stream()
            .filter(item -> item.getIsLatest() != null && item.getIsLatest() == 1)
            .findFirst()
            .map(this::toSnapshotView)
            .orElseGet(() -> snapshots.stream()
                .max(Comparator.comparing(BuildSourceSnapshot::getVersionNo))
                .map(this::toSnapshotView)
                .orElse(null));
    }

    private List<ImageAssetDetailResponse.SnapshotVersionView> toSnapshotHistory(List<BuildSourceSnapshot> snapshots) {
        return snapshots.stream()
            .sorted(Comparator.comparing(BuildSourceSnapshot::getVersionNo).reversed())
            .map(snapshot -> {
                ImageAssetDetailResponse.SnapshotVersionView view = new ImageAssetDetailResponse.SnapshotVersionView();
                view.setId(snapshot.getId());
                view.setContentFormat(snapshot.getContentFormat());
                view.setVersionNo(snapshot.getVersionNo());
                view.setIsLatest(snapshot.getIsLatest());
                view.setSourceMode(snapshot.getSourceMode());
                view.setCreatedBy(snapshot.getCreatedBy());
                view.setCreatedAt(snapshot.getCreatedAt());
                return view;
            })
            .collect(Collectors.toList());
    }

    private ImageAssetDetailResponse.SnapshotView toSnapshotView(BuildSourceSnapshot snapshot) {
        ImageAssetDetailResponse.SnapshotView view = new ImageAssetDetailResponse.SnapshotView();
        view.setId(snapshot.getId());
        view.setContentText(snapshot.getContentText());
        view.setContentFormat(snapshot.getContentFormat());
        view.setVersionNo(snapshot.getVersionNo());
        view.setIsLatest(snapshot.getIsLatest());
        view.setSourceMode(snapshot.getSourceMode());
        view.setCreatedBy(snapshot.getCreatedBy());
        view.setCreatedAt(snapshot.getCreatedAt());
        return view;
    }

    private List<ImageAssetDetailResponse.DependencyView> loadDependencies(Long assetId) {
        return dependencyTagMapper.selectList(new QueryWrapper<ImageDependencyTag>().eq("image_asset_id", assetId)).stream()
            .map(tag -> {
                ImageAssetDetailResponse.DependencyView view = new ImageAssetDetailResponse.DependencyView();
                view.setId(tag.getId());
                view.setDependencyName(tag.getDependencyName());
                view.setDependencyVersion(tag.getDependencyVersion());
                view.setDependencyType(tag.getDependencyType());
                return view;
            })
            .collect(Collectors.toList());
    }

    private ImageAssetDetailResponse toSimpleView(ImageAsset asset) {
        ImageAssetDetailResponse response = new ImageAssetDetailResponse();
        response.setId(asset.getId());
        response.setAssetCode(asset.getAssetCode());
        response.setImageName(asset.getImageName());
        response.setImageAlias(asset.getImageAlias());
        response.setHarborProject(asset.getHarborProject());
        response.setHarborRepository(asset.getHarborRepository());
        response.setCommonTags(asset.getCommonTags());
        response.setUsageDesc(asset.getUsageDesc());
        response.setTeamName(asset.getTeamName());
        response.setOwnerName(asset.getOwnerName());
        response.setOwnerEmail(asset.getOwnerEmail());
        response.setStatus(asset.getStatus());
        response.setReuseLevel(asset.getReuseLevel());
        response.setRuntimeType(asset.getRuntimeType());
        response.setBaseImage(asset.getBaseImage());
        response.setContentSummary(asset.getContentSummary());
        response.setStartupDesc(asset.getStartupDesc());
        response.setEnvDesc(asset.getEnvDesc());
        response.setVolumeDesc(asset.getVolumeDesc());
        response.setPortDesc(asset.getPortDesc());
        response.setConfidenceLevel(asset.getConfidenceLevel());
        response.setLastVerifiedAt(asset.getLastVerifiedAt());
        response.setLastVerifiedBy(asset.getLastVerifiedBy());
        response.setRemark(asset.getRemark());
        response.setBuildSources(new ArrayList<>());
        response.setDependencies(new ArrayList<>());
        return response;
    }

    private String generateAssetCode() {
        return "IMG-" + LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMddHHmmss"));
    }

    private String defaultOperator(String ownerName) {
        return StringUtils.hasText(ownerName) ? ownerName : "system";
    }

    private String defaultValue(String value, String fallback) {
        return StringUtils.hasText(value) ? value : fallback;
    }
}
