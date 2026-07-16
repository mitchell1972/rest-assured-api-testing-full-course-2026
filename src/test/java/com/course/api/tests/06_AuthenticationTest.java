package com.course.api.tests;

import com.course.api.support.BaseApiTest;
import org.junit.jupiter.api.Test;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;

class AuthenticationTest extends BaseApiTest {
    @Test
    void preemptiveBasicAuthentication() {
        given()
                .spec(jsonRequest)
                .auth().preemptive().basic("student", "course123")
        .when()
                .get("/auth/basic")
        .then()
                .statusCode(200)
                .body("message", equalTo("Basic authentication accepted"));
    }

    @Test
    void bearerTokenAuthentication() {
        given()
                .spec(jsonRequest)
                .auth().oauth2("course-token-2026")
        .when()
                .get("/auth/bearer")
        .then()
                .statusCode(200)
                .body("scope", equalTo("books:read"));
    }

    @Test
    void missingCredentialsProduceAUsefulSecurityFailure() {
        given()
                .spec(jsonRequest)
        .when()
                .get("/auth/bearer")
        .then()
                .statusCode(401)
                .body("code", equalTo("UNAUTHENTICATED"));
    }
}
