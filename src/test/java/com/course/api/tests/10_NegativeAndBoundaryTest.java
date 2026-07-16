package com.course.api.tests;

import com.course.api.support.BaseApiTest;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.equalTo;

class NegativeAndBoundaryTest extends BaseApiTest {
    @Test
    void rejectAnIncompleteRequestBody() {
        given()
                .spec(jsonRequest)
                .body(Map.of("title", "Missing fields"))
        .when()
                .post("/books")
        .then()
                .statusCode(400)
                .body("code", equalTo("VALIDATION_ERROR"))
                .body("message", containsString("required"));
    }

    @Test
    void rejectAValueOutsideTheBusinessBoundary() {
        given()
                .spec(jsonRequest)
                .body(Map.of(
                        "title", "Impossible Book",
                        "author", "Boundary Tester",
                        "year", 1200,
                        "genre", "testing"
                ))
        .when()
                .post("/books")
        .then()
                .statusCode(400)
                .body("code", equalTo("VALIDATION_ERROR"));
    }

    @Test
    void rejectAnUnsupportedHttpMethodAndExposeTheAllowHeader() {
        given()
                .spec(jsonRequest)
        .when()
                .post("/books/1")
        .then()
                .statusCode(405)
                .header("Allow", equalTo("GET, PUT, PATCH, DELETE"))
                .body("code", equalTo("METHOD_NOT_ALLOWED"));
    }
}
