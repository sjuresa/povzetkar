package com.povzetkar.quarkus.api.mapper;

import com.povzetkar.quarkus.api.dto.PublicSummaryDTO;
import com.povzetkar.quarkus.api.dto.SearchHitDTO;
import com.povzetkar.quarkus.api.dto.SummaryDTO;
import com.povzetkar.quarkus.model.ContentItem;
import com.povzetkar.quarkus.model.YouTubeVideo;
import com.povzetkar.quarkus.model.Summary;
import org.mapstruct.Mapper;
import org.mapstruct.Mapping;
import org.mapstruct.Named;

@Mapper(componentModel = "jakarta")
public interface SummaryMapper {

    @Mapping(target = "executiveSummary", expression = "java(entity.getExecutiveSummary())")
    @Mapping(target = "title", source = "contentItem.title")
    @Mapping(target = "sourceUrl", source = "contentItem.sourceUrl")
    @Mapping(target = "publishedAt", source = "contentItem.publishedAt")
    @Mapping(target = "durationSeconds", source = "contentItem", qualifiedByName = "mapDurationSeconds")
    @Mapping(target = "platform", expression = "java(mapPlatform(entity))")
    @Mapping(target = "authorName", source = "contentItem.authorName")
    @Mapping(target = "formattedDuration", source = "contentItem", qualifiedByName = "mapFormattedDuration")
    @Mapping(target = "uuid", source = "uuid")
    SummaryDTO toDTO(Summary entity);

    @Mapping(target = "title", source = "contentItem.title")
    @Mapping(target = "authorName", source = "contentItem.authorName")
    @Mapping(target = "sourceUrl", source = "contentItem.sourceUrl")
    @Mapping(target = "publishedAt", source = "contentItem.publishedAt")
    @Mapping(target = "summaryText", source = "summaryText")
    PublicSummaryDTO toPublicDTO(Summary entity);

    @Mapping(target = "contentItemId", source = "summary.contentItem.id")
    @Mapping(target = "title", source = "summary.contentItem.title")
    @Mapping(target = "url", source = "summary.contentItem.sourceUrl")
    @Mapping(target = "authorName", source = "summary.contentItem.authorName")
    @Mapping(target = "platform", expression = "java(mapPlatform(summary))")
    @Mapping(target = "publishedAt", source = "summary.contentItem.publishedAt")
    @Mapping(target = "durationSeconds", source = "summary.contentItem", qualifiedByName = "mapDurationSeconds")
    @Mapping(target = "summaryOverview", expression = "java(summary.getExecutiveSummary())")
    @Mapping(target = "score", source = "score")
    SearchHitDTO toSearchHit(Summary summary, double score);

    default String mapPlatform(Summary entity) {
        if (entity == null || entity.contentItem == null || entity.contentItem.contentSource == null) {
            return null;
        }
        return com.povzetkar.quarkus.model.SourceTypeEnum.fromId(entity.contentItem.contentSource.sourceTypeId).name();
    }

    @Named("mapDurationSeconds")
    default Long mapDurationSeconds(ContentItem entity) {
        if (entity instanceof YouTubeVideo yt && yt.duration != null) {
            return yt.duration.toSeconds();
        }
        return null;
    }

    @Named("mapFormattedDuration")
    default String mapFormattedDuration(ContentItem entity) {
        if (entity instanceof YouTubeVideo yt && yt.duration != null) {
            return yt.formattedDuration();
        }
        return null;
    }
}
