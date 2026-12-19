package com.povzetkar.quarkus.api;
 
import com.povzetkar.quarkus.model.BaseAuditableEntity;
import com.povzetkar.quarkus.model.ContentScope;
import com.povzetkar.quarkus.model.Topic;
import com.povzetkar.quarkus.model.User;
import com.povzetkar.quarkus.service.UserContextService;
import jakarta.persistence.OptimisticLockException;
import jakarta.ws.rs.BadRequestException;
import jakarta.ws.rs.InternalServerErrorException;
import jakarta.ws.rs.NotAuthorizedException;

import java.util.Optional;

public abstract class BaseApiResource {

    private static final String NOT_AUTHENTICATED = "User must be authenticated";

    protected final UserContextService userContextService;

    protected BaseApiResource() {
        this.userContextService = null;
    }

    protected BaseApiResource(UserContextService userContextService) {
        this.userContextService = userContextService;
    }

    protected User getAuthenticatedUser() {
        return userContextService.getCurrentUser()
                .orElseThrow(() -> new NotAuthorizedException(NOT_AUTHENTICATED));
    }

    protected User getContentViewingUser() {
        return userContextService.getContentViewingUser()
                .orElseThrow(() -> new NotAuthorizedException(NOT_AUTHENTICATED));
    }

    protected ContentScope getContentScope() {
        return userContextService.getContentScope()
                .orElseThrow(() -> new NotAuthorizedException(NOT_AUTHENTICATED));
    }

    /** The topic if the scope may see it: any topic for an unrestricted scope, otherwise the user's own. */
    protected Optional<Topic> findTopicInScope(Long topicId, ContentScope scope) {
        return scope.isUnrestricted() ? Topic.findByIdOptional(topicId) : userContextService.findOwnedTopic(topicId);
    }

    protected void checkOptimisticLock(BaseAuditableEntity entity, String ifMatchHeader) {
        if (ifMatchHeader == null || ifMatchHeader.isBlank()) {
            // The OptimisticLockingFilter should have already caught this for external requests.
            // This indicates a programming error (e.g., filter not registered, or internal call missing header).
            throw new InternalServerErrorException("Programming error: checkOptimisticLock called without If-Match header.");
        }

        String cleanVersion = ifMatchHeader.replaceFirst("^W/", "").replace("\"", "").trim();
        try {
            int clientVersion = Integer.parseInt(cleanVersion);
            if (entity.version == null || entity.version != clientVersion) {
                throw new OptimisticLockException("Entity version mismatch. Expected: " + entity.version + ", but got: " + clientVersion);
            }
        } catch (NumberFormatException _) {
            // If the header isn't a valid integer, reject it as a bad request.
            throw new BadRequestException("Invalid If-Match header format. Expected an integer version.");
        }
    }
}
