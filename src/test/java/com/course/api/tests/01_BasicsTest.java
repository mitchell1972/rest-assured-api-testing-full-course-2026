package com.course.api.tests;

import com.course.api.support.BaseApiTest;
import io.restassured.RestAssured;
import io.restassured.response.Response;
import org.junit.jupiter.api.Test;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.notNullValue;

class BasicsTest extends BaseApiTest {
    @Test
    void healthCheckShowsTheCoreGivenWhenThenFlow() {
        given()
                .accept("application/json")
        .when()
                .get("/health")
        .then()
                .statusCode(200)
                .contentType("application/json")
                .header("X-Course-API", equalTo("rest-assured-full-course"))
                .body("status", equalTo("UP"))
                .body("timestamp", notNullValue());
    }

    @Test
    void listBooksWithStaticImportsAndHamcrestMatchers() {
        given()
                .spec(jsonRequest)
        .when()
                .get("/books")
        .then()
                .spec(successResponse)
                .body("$", hasSize(3))
                .body("[0].title", equalTo("Clean Code"));
    }

    @Test
    void captureAResponseForImperativeAssertionsAndDebugging() {
        Response response = RestAssured.get("/api/books/2");

        org.assertj.core.api.Assertions.assertThat(response.statusCode()).isEqualTo(200);
        org.assertj.core.api.Assertions.assertThat(response.jsonPath().getString("author"))
                .isEqualTo("Joshua Bloch");
    }
}
