package com.course.api.tests;

import com.course.api.model.Book;
import com.course.api.support.BaseApiTest;
import io.restassured.common.mapper.TypeRef;
import org.junit.jupiter.api.Test;

import java.util.List;

import static io.restassured.RestAssured.given;
import static io.restassured.module.jsv.JsonSchemaValidator.matchesJsonSchemaInClasspath;
import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.equalTo;

class SerializationAndSchemaTest extends BaseApiTest {
    @Test
    void serializeAJavaObjectAndDeserializeTheResponse() {
        Book input = new Book(null, "Reliable Tests", "Casey Quality", 2025, "testing", true);

        Book created = given()
                .spec(jsonRequest)
                .body(input)
        .when()
                .post("/books")
        .then()
                .statusCode(201)
                .body("title", equalTo("Reliable Tests"))
                .extract()
                .as(Book.class);

        assertThat(created.getId()).isPositive();
        assertThat(created.getAuthor()).isEqualTo("Casey Quality");
    }

    @Test
    void deserializeGenericCollectionsWithTypeRef() {
        List<Book> books = given()
                .spec(jsonRequest)
        .when()
                .get("/books")
        .then()
                .statusCode(200)
                .extract()
                .as(new TypeRef<>() {
                });

        assertThat(books).hasSize(3);
        assertThat(books).extracting(Book::getTitle).contains("Clean Code");
    }

    @Test
    void validateTheResponseContractWithJsonSchema() {
        given()
                .spec(jsonRequest)
        .when()
                .get("/books/1")
        .then()
                .statusCode(200)
                .body(matchesJsonSchemaInClasspath("schemas/book-schema.json"));
    }
}
