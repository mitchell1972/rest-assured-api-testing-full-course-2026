package com.course.api.support;

import com.course.api.model.Book;
import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.sun.net.httpserver.Headers;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;

public final class TestApiServer {
    private final Gson gson = new Gson();
    private final Map<Integer, Book> books = new ConcurrentHashMap<>();
    private final AtomicInteger nextId = new AtomicInteger(4);
    private HttpServer server;

    public void start() throws IOException {
        resetData();
        server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/health", this::health);
        server.createContext("/api/books", this::books);
        server.createContext("/api/search", this::search);
        server.createContext("/api/auth/basic", this::basicAuth);
        server.createContext("/api/auth/bearer", this::bearerAuth);
        server.createContext("/api/cookies", this::cookies);
        server.createContext("/api/upload", this::upload);
        server.createContext("/api/xml", this::xml);
        server.createContext("/api/slow", this::slow);
        server.setExecutor(Executors.newCachedThreadPool());
        server.start();
    }

    public void stop() {
        if (server != null) {
            server.stop(0);
        }
    }

    public int port() {
        return server.getAddress().getPort();
    }

    public void resetData() {
        books.clear();
        books.put(1, new Book(1, "Clean Code", "Robert C. Martin", 2008, "software", true));
        books.put(2, new Book(2, "Effective Java", "Joshua Bloch", 2018, "software", true));
        books.put(3, new Book(3, "The Pragmatic Programmer", "David Thomas", 2019, "software", false));
        nextId.set(4);
    }

    private void health(HttpExchange exchange) throws IOException {
        if (!method(exchange, "GET")) {
            return;
        }
        JsonObject body = new JsonObject();
        body.addProperty("status", "UP");
        body.addProperty("timestamp", Instant.now().toString());
        sendJson(exchange, 200, body);
    }

    private void books(HttpExchange exchange) throws IOException {
        String suffix = exchange.getRequestURI().getPath().substring("/api/books".length());
        if (suffix.isBlank() || "/".equals(suffix)) {
            booksCollection(exchange);
            return;
        }

        String idPart = suffix.startsWith("/") ? suffix.substring(1) : suffix;
        try {
            int id = Integer.parseInt(idPart);
            bookResource(exchange, id);
        } catch (NumberFormatException exception) {
            error(exchange, 400, "INVALID_ID", "Book id must be an integer");
        }
    }

    private void booksCollection(HttpExchange exchange) throws IOException {
        switch (exchange.getRequestMethod()) {
            case "GET" -> {
                List<Book> response = books.values().stream()
                        .sorted(Comparator.comparing(Book::getId))
                        .toList();
                sendJson(exchange, 200, response);
            }
            case "POST" -> {
                Book input = parseBook(exchange);
                if (input == null || invalidBook(input)) {
                    error(exchange, 400, "VALIDATION_ERROR", "title, author, year and genre are required");
                    return;
                }
                int id = nextId.getAndIncrement();
                input.setId(id);
                if (input.getAvailable() == null) {
                    input.setAvailable(true);
                }
                books.put(id, input);
                exchange.getResponseHeaders().set("Location", "/api/books/" + id);
                sendJson(exchange, 201, input);
            }
            default -> methodNotAllowed(exchange, "GET, POST");
        }
    }

    private void bookResource(HttpExchange exchange, int id) throws IOException {
        Book existing = books.get(id);
        switch (exchange.getRequestMethod()) {
            case "GET" -> {
                if (existing == null) {
                    notFound(exchange, id);
                    return;
                }
                exchange.getResponseHeaders().set("ETag", "\"book-" + id + "\"");
                sendJson(exchange, 200, existing);
            }
            case "PUT" -> {
                if (existing == null) {
                    notFound(exchange, id);
                    return;
                }
                Book replacement = parseBook(exchange);
                if (replacement == null || invalidBook(replacement)) {
                    error(exchange, 400, "VALIDATION_ERROR", "A complete book body is required");
                    return;
                }
                replacement.setId(id);
                if (replacement.getAvailable() == null) {
                    replacement.setAvailable(existing.getAvailable());
                }
                books.put(id, replacement);
                sendJson(exchange, 200, replacement);
            }
            case "PATCH" -> {
                if (existing == null) {
                    notFound(exchange, id);
                    return;
                }
                JsonObject patch = JsonParser.parseString(readBody(exchange)).getAsJsonObject();
                if (patch.has("title")) {
                    existing.setTitle(patch.get("title").getAsString());
                }
                if (patch.has("available")) {
                    existing.setAvailable(patch.get("available").getAsBoolean());
                }
                books.put(id, existing);
                sendJson(exchange, 200, existing);
            }
            case "DELETE" -> {
                if (existing == null) {
                    notFound(exchange, id);
                    return;
                }
                books.remove(id);
                sendEmpty(exchange, 204);
            }
            default -> methodNotAllowed(exchange, "GET, PUT, PATCH, DELETE");
        }
    }

    private void search(HttpExchange exchange) throws IOException {
        if (!method(exchange, "GET")) {
            return;
        }
        Map<String, String> query = query(exchange.getRequestURI());
        String author = query.getOrDefault("author", "").toLowerCase();
        int minYear = parseInteger(query.get("minYear"), 0);
        List<Book> result = books.values().stream()
                .filter(book -> book.getAuthor().toLowerCase().contains(author))
                .filter(book -> book.getYear() >= minYear)
                .sorted(Comparator.comparing(Book::getId))
                .toList();
        sendJson(exchange, 200, result);
    }

    private void basicAuth(HttpExchange exchange) throws IOException {
        if (!method(exchange, "GET")) {
            return;
        }
        String expected = "Basic " + java.util.Base64.getEncoder()
                .encodeToString("student:course123".getBytes(StandardCharsets.UTF_8));
        if (!expected.equals(exchange.getRequestHeaders().getFirst("Authorization"))) {
            exchange.getResponseHeaders().set("WWW-Authenticate", "Basic realm=\"course\"");
            error(exchange, 401, "UNAUTHENTICATED", "Valid Basic authentication is required");
            return;
        }
        sendJson(exchange, 200, Map.of("message", "Basic authentication accepted"));
    }

    private void bearerAuth(HttpExchange exchange) throws IOException {
        if (!method(exchange, "GET")) {
            return;
        }
        if (!"Bearer course-token-2026".equals(exchange.getRequestHeaders().getFirst("Authorization"))) {
            error(exchange, 401, "UNAUTHENTICATED", "A valid bearer token is required");
            return;
        }
        sendJson(exchange, 200, Map.of("scope", "books:read", "subject", "course-student"));
    }

    private void cookies(HttpExchange exchange) throws IOException {
        if (!method(exchange, "GET")) {
            return;
        }
        String session = exchange.getRequestHeaders().getFirst("Cookie");
        if (session == null || !session.contains("course_session=active")) {
            exchange.getResponseHeaders().add("Set-Cookie", "course_session=active; Path=/; HttpOnly; SameSite=Lax");
            sendJson(exchange, 200, Map.of("session", "created"));
            return;
        }
        sendJson(exchange, 200, Map.of("session", "reused"));
    }

    private void upload(HttpExchange exchange) throws IOException {
        if (!method(exchange, "POST")) {
            return;
        }
        String contentType = exchange.getRequestHeaders().getFirst("Content-Type");
        byte[] body = exchange.getRequestBody().readAllBytes();
        if (contentType == null || !contentType.startsWith("multipart/form-data") || body.length == 0) {
            error(exchange, 400, "INVALID_UPLOAD", "A multipart file is required");
            return;
        }
        sendJson(exchange, 201, Map.of("receivedBytes", body.length, "contentType", contentType));
    }

    private void xml(HttpExchange exchange) throws IOException {
        if (!method(exchange, "GET")) {
            return;
        }
        String body = """
                <?xml version="1.0" encoding="UTF-8"?>
                <catalog>
                  <book id="1">
                    <title>Clean Code</title>
                    <available>true</available>
                  </book>
                  <book id="2">
                    <title>Effective Java</title>
                    <available>true</available>
                  </book>
                </catalog>
                """;
        send(exchange, 200, "application/xml; charset=utf-8", body.getBytes(StandardCharsets.UTF_8));
    }

    private void slow(HttpExchange exchange) throws IOException {
        if (!method(exchange, "GET")) {
            return;
        }
        int milliseconds = Math.min(parseInteger(query(exchange.getRequestURI()).get("ms"), 25), 500);
        try {
            Thread.sleep(milliseconds);
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
        }
        sendJson(exchange, 200, Map.of("sleptMs", milliseconds));
    }

    private Book parseBook(HttpExchange exchange) {
        try {
            return gson.fromJson(readBody(exchange), Book.class);
        } catch (RuntimeException | IOException exception) {
            return null;
        }
    }

    private boolean invalidBook(Book book) {
        return blank(book.getTitle())
                || blank(book.getAuthor())
                || book.getYear() == null
                || book.getYear() < 1450
                || book.getYear() > 2100
                || blank(book.getGenre());
    }

    private boolean blank(String value) {
        return value == null || value.isBlank();
    }

    private String readBody(HttpExchange exchange) throws IOException {
        return new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
    }

    private Map<String, String> query(URI uri) {
        Map<String, String> values = new LinkedHashMap<>();
        String rawQuery = uri.getRawQuery();
        if (rawQuery == null || rawQuery.isBlank()) {
            return values;
        }
        for (String pair : rawQuery.split("&")) {
            String[] parts = pair.split("=", 2);
            String key = URLDecoder.decode(parts[0], StandardCharsets.UTF_8);
            String value = parts.length == 2
                    ? URLDecoder.decode(parts[1], StandardCharsets.UTF_8)
                    : "";
            values.put(key, value);
        }
        return values;
    }

    private int parseInteger(String value, int fallback) {
        try {
            return value == null ? fallback : Integer.parseInt(value);
        } catch (NumberFormatException exception) {
            return fallback;
        }
    }

    private boolean method(HttpExchange exchange, String allowed) throws IOException {
        if (!allowed.equals(exchange.getRequestMethod())) {
            methodNotAllowed(exchange, allowed);
            return false;
        }
        return true;
    }

    private void notFound(HttpExchange exchange, int id) throws IOException {
        error(exchange, 404, "BOOK_NOT_FOUND", "No book exists with id " + id);
    }

    private void methodNotAllowed(HttpExchange exchange, String allowed) throws IOException {
        exchange.getResponseHeaders().set("Allow", allowed);
        error(exchange, 405, "METHOD_NOT_ALLOWED", "Supported methods: " + allowed);
    }

    private void error(HttpExchange exchange, int status, String code, String message) throws IOException {
        sendJson(exchange, status, Map.of("code", code, "message", message, "status", status));
    }

    private void sendJson(HttpExchange exchange, int status, Object value) throws IOException {
        send(exchange, status, "application/json; charset=utf-8",
                gson.toJson(value).getBytes(StandardCharsets.UTF_8));
    }

    private void sendEmpty(HttpExchange exchange, int status) throws IOException {
        addCommonHeaders(exchange.getResponseHeaders());
        exchange.sendResponseHeaders(status, -1);
        exchange.close();
    }

    private void send(HttpExchange exchange, int status, String contentType, byte[] body) throws IOException {
        Headers headers = exchange.getResponseHeaders();
        addCommonHeaders(headers);
        headers.set("Content-Type", contentType);
        exchange.sendResponseHeaders(status, body.length);
        exchange.getResponseBody().write(body);
        exchange.close();
    }

    private void addCommonHeaders(Headers headers) {
        headers.set("X-Course-API", "rest-assured-full-course");
        headers.set("Cache-Control", "no-store");
    }
}
