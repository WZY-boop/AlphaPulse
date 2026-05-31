package com.alphapulse.logging;

import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import static org.junit.jupiter.api.Assertions.assertTrue;

class LogSchemaGuardTest {

    private static final Pattern LOG_MESSAGE_PATTERN =
        Pattern.compile("(?:log|logger)\\.(?:info|warn|error|debug)\\s*\\(\\s*\"([^\"]+)\"");

    @Test
    void shouldUseStructuredLogTemplate() throws IOException {
        Path root = Path.of("src/main/java/com/alphapulse");
        List<String> violations = new ArrayList<>();

        Files.walk(root)
            .filter(path -> path.toString().endsWith(".java"))
            .forEach(path -> validateLogTemplates(path, violations));

        assertTrue(
            violations.isEmpty(),
            "Found log templates that do not follow schema (event/requestId/userId/resourceId/result):\n"
                + String.join("\n", violations)
        );
    }

    @Test
    void shouldExposeSchemaFieldsInLogbackEncoder() throws IOException {
        String xml = Files.readString(
            Path.of("src/main/resources/logback-spring.xml"),
            StandardCharsets.UTF_8
        );

        assertTrue(xml.contains("\"event\""), "logback schema must include event field");
        assertTrue(xml.contains("\"requestId\""), "logback schema must include requestId field");
        assertTrue(xml.contains("\"userId\""), "logback schema must include userId field");
        assertTrue(xml.contains("\"resourceId\""), "logback schema must include resourceId field");
        assertTrue(xml.contains("\"result\""), "logback schema must include result field");
    }

    private void validateLogTemplates(Path path, List<String> violations) {
        String content;
        try {
            content = Files.readString(path, StandardCharsets.UTF_8);
        } catch (IOException e) {
            throw new RuntimeException("Failed to read " + path, e);
        }

        Matcher matcher = LOG_MESSAGE_PATTERN.matcher(content);
        while (matcher.find()) {
            String message = matcher.group(1);
            if (isSchemaCompliant(message)) {
                continue;
            }
            violations.add(path + " -> " + message);
        }
    }

    private boolean isSchemaCompliant(String message) {
        return message.contains("event=")
            && message.contains("requestId={}")
            && message.contains("userId={}")
            && message.contains("resourceId={}")
            && message.contains("result={}");
    }
}
