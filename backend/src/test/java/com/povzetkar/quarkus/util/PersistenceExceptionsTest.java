package com.povzetkar.quarkus.util;

import jakarta.persistence.PersistenceException;
import org.hibernate.exception.ConstraintViolationException;
import org.junit.jupiter.api.Test;

import java.sql.SQLException;

import static org.assertj.core.api.Assertions.assertThat;

class PersistenceExceptionsTest {

    private static ConstraintViolationException violation() {
        return new ConstraintViolationException("duplicate", new SQLException("dup", "23505"), "uc_content_item_id");
    }

    @Test
    void recognisesTheViolationItself() {
        assertThat(PersistenceExceptions.isConstraintViolation(violation())).isTrue();
    }

    @Test
    void recognisesADirectCause() {
        assertThat(PersistenceExceptions.isConstraintViolation(new PersistenceException("wrapped", violation()))).isTrue();
    }

    @Test
    void recognisesADeeperCause() {
        Throwable twice = new RuntimeException("commit failed", new PersistenceException("flush", violation()));

        assertThat(PersistenceExceptions.isConstraintViolation(twice)).isTrue();
    }

    @Test
    void otherFailuresAreNotViolations() {
        assertThat(PersistenceExceptions.isConstraintViolation(new PersistenceException("other", new SQLException("x"))))
                .isFalse();
        assertThat(PersistenceExceptions.isConstraintViolation(null)).isFalse();
    }

    @Test
    void stopsOnACauseCycle() {
        RuntimeException a = new RuntimeException("a");
        RuntimeException b = new RuntimeException("b", a);
        a.initCause(b);

        assertThat(PersistenceExceptions.isConstraintViolation(a)).isFalse();
    }
}
