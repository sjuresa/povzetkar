package com.povzetkar.quarkus.api.util;

import jakarta.ws.rs.BadRequestException;

import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.time.format.DateTimeParseException;

/**
 * A publication date range as clients give it — two optional UTC days, both inclusive — turned into the half-open
 * instants the queries use. Shared by the search endpoint and the MCP tools (POV-252). {@code null} is unbounded.
 */
public record PublishedRange(Instant from, Instant before) {

    /** @throws BadRequestException when a date is not yyyy-MM-dd or the range is inverted; never repeats the value */
    public static PublishedRange parse(String publishedFrom, String publishedTo) {
        LocalDate from = parseDate("publishedFrom", publishedFrom);
        LocalDate to = parseDate("publishedTo", publishedTo);
        if (from != null && to != null && from.isAfter(to)) {
            throw new BadRequestException("publishedFrom must not be after publishedTo");
        }
        return new PublishedRange(
                from == null ? null : from.atStartOfDay(ZoneOffset.UTC).toInstant(),
                to == null ? null : to.plusDays(1).atStartOfDay(ZoneOffset.UTC).toInstant());
    }

    private static LocalDate parseDate(String name, String value) {
        if (value == null) {
            return null;
        }
        try {
            LocalDate date = LocalDate.parse(value);
            // the upper bound also keeps plusDays(1) inside what LocalDate and the database can hold
            if (date.getYear() >= 1 && date.getYear() <= 9999) {
                return date;
            }
        } catch (DateTimeParseException _) {
            // reported below
        }
        throw new BadRequestException(name + " must be a date in the form yyyy-MM-dd");
    }
}
