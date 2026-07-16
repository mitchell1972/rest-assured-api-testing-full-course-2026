package com.course.api.tests;

import com.course.api.model.Book;
import com.course.api.support.BaseApiTest;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;

class CrudWorkflowTest extends BaseApiTest {
    @Test
    void createReadUpdatePatchAndDeleteAResource() {
        Book input = new Book(null, "API Testing Patterns", "A. Tester", 2026, "testing", true);

        int id = given()
                .spec(jsonRequest)
                .body(input)
        .when()
                .post("/books")
        .then()
                .statusCode(201)
                .header("Location", equalTo("/api/books/4"))
                .body("title", equalTo("API Testing Patterns"))
                .extract()
                .path("id");

        given()
                .spec(jsonRequest)
                .pathParam("id", id)
        .when()
                .get("/books/{id}")
        .then()
                .statusCode(200)
                .body("author", equalTo("A. Tester"));

        Book replacement = new Book(null, "Modern API Testing", "A. Tester", 2026, "testing", true);
        given()
                .spec(jsonRequest)
                .body(replacement)
        .when()
                .put("/books/{id}", id)
        .then()
                .statusCode(200)
                .body("title", equalTo("Modern API Testing"));

        given()
                .spec(jsonRequest)
                .body(Map.of("available", false))
        .when()
                .patch("/books/{id}", id)
        .then()
                .statusCode(200)
                .body("available", equalTo(false));

        given()
                .spec(jsonRequest)
        .when()
                .delete("/books/{id}", id)
        .then()
                .statusCode(204);

        given()
                .spec(jsonRequest)
        .when()
                .get("/books/{id}", id)
        .then()
                .statusCode(404)
                .body("code", equalTo("BOOK_NOT_FOUND"));
    }
}
