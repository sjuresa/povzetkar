package com.povzetkar.quarkus.api.mapper;

import com.povzetkar.quarkus.api.dto.PublicSummaryDTO;
import com.povzetkar.quarkus.api.dto.SearchHitDTO;
import com.povzetkar.quarkus.api.dto.SearchPassageDTO;
import com.povzetkar.quarkus.api.dto.SummaryDTO;
import com.povzetkar.quarkus.model.ContentItem;
import com.povzetkar.quarkus.model.YouTubeVideo;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.service.ContentSearchService;
import org.mapstruct.Mapper;
import org.mapstruct.Mapping;
import org.mapstruct.Named;

import java.util.List;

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

    /** A search hit (POV-254): item fields, the summary's overview when there is one, passages with a timed link. */
    default SearchHitDTO toSearchHit(ContentSearchService.Hit hit) {
        ContentItem item = hit.item();
        List<SearchPassageDTO> passages = hit.passages().stream()
                .map(p -> new SearchPassageDTO(p.text(), p.startSeconds(), timedUrl(item.sourceUrl, p.startSeconds()),
                        p.score()))
                .toList();
        return new SearchHitDTO(item.id, item.title, item.sourceUrl, item.authorName, platformOf(item),
                item.publishedAt, mapDurationSeconds(item), hit.summaryOverview(), hit.summaryScore(), passages,
                hit.score());
    }

    /** The URL with {@code t=<seconds>s}, YouTube's start-time parameter. */
    static String timedUrl(String url, int startSeconds) {
        if (url == null) {
            return null;
        }
        return url + (url.contains("?") ? "&" : "?") + "t=" + startSeconds + "s";
    }

    @Named("platformOf")
    default String platformOf(ContentItem item) {
        if (item == null || item.contentSource == null) {
            return null;
        }
        return com.povzetkar.quarkus.model.SourceTypeEnum.fromId(item.contentSource.sourceTypeId).name();
    }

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
