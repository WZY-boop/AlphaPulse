package com.alphapulse.common.i18n;

import com.alphapulse.common.exception.ErrorCode;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.List;
import java.util.Properties;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import static org.junit.jupiter.api.Assertions.assertTrue;

class MessageBundleCompletenessTest {

    private static final Pattern BUSINESS_EXCEPTION_KEY =
        Pattern.compile("new\\s+BusinessException\\([^\\)]*?\"([a-z][a-z0-9_.]+)\"");
    private static final Pattern ACCESS_DENIED_KEY =
        Pattern.compile("new\\s+AccessDeniedException\\(\"([a-z][a-z0-9_.]+)\"\\)");
    private static final Pattern VALIDATION_KEY =
        Pattern.compile("message\\s*=\\s*\"\\{([a-z][a-z0-9_.]+)}\"");

    @Test
    void shouldContainAllErrorCodeMessageKeys() throws IOException {
        Properties messages = loadMessages();
        for (ErrorCode errorCode : ErrorCode.values()) {
            assertTrue(
                messages.containsKey(errorCode.getMessageKey()),
                "Missing message key for ErrorCode: " + errorCode + " -> " + errorCode.getMessageKey()
            );
        }
    }

    @Test
    void shouldContainAllReferencedMessageKeys() throws IOException {
        Properties messages = loadMessages();
        Set<String> referencedKeys = collectReferencedKeys();
        List<String> missing = referencedKeys.stream()
            .filter(key -> !messages.containsKey(key))
            .sorted()
            .toList();

        assertTrue(
            missing.isEmpty(),
            "Missing keys in messages.properties:\n" + String.join("\n", missing)
        );
    }

    private Properties loadMessages() throws IOException {
        Properties properties = new Properties();
        try (InputStream input = Files.newInputStream(Path.of("src/main/resources/messages.properties"))) {
            properties.load(new java.io.InputStreamReader(input, StandardCharsets.UTF_8));
        }
        return properties;
    }

    private Set<String> collectReferencedKeys() throws IOException {
        Set<String> keys = new HashSet<>();
        Path root = Path.of("src/main/java/com/alphapulse");

        Files.walk(root)
            .filter(path -> path.toString().endsWith(".java"))
            .forEach(path -> collectKeysFromFile(path, keys));

        return keys;
    }

    private void collectKeysFromFile(Path path, Set<String> keys) {
        String content;
        try {
            content = Files.readString(path, StandardCharsets.UTF_8);
        } catch (IOException e) {
            throw new RuntimeException("Failed to read " + path, e);
        }

        collectByPattern(content, BUSINESS_EXCEPTION_KEY, keys);
        collectByPattern(content, ACCESS_DENIED_KEY, keys);
        collectByPattern(content, VALIDATION_KEY, keys);
    }

    private void collectByPattern(String content, Pattern pattern, Set<String> keys) {
        Matcher matcher = pattern.matcher(content);
        while (matcher.find()) {
            keys.add(matcher.group(1));
        }
    }
}
