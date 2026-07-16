package com.course.api.tests;

import com.course.api.support.BaseApiTest;
import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.greaterThan;
import static org.hamcrest.Matchers.lessThan;

class MultipartXmlAndTimingTest extends BaseApiTest {
    @Test
    void uploadAFileAsMultipartFormData() {
        given()
                .basePath("/api")
                .multiPart("file", "books.csv",
                        "title,author\nClean Code,Robert C. Martin".getBytes(StandardCharsets.UTF_8),
                        "text/csv")
                .multiPart("purpose", "course-demo")
        .when()
                .post("/upload")
        .then()
                .statusCode(201)
                .body("receivedBytes", greaterThan(40));
    }

    @Test
    void validateXmlWithXmlPathAndGroovyExpressions() {
        given()
                .accept("application/xml")
        .when()
                .get("/api/xml")
        .then()
                .statusCode(200)
                .contentType("application/xml")
                .body("catalog.book.size()", equalTo(2))
                .body("catalog.book.find { it.@id == '2' }.title", equalTo("Effective Java"));
    }

    @Test
    void enforceAResponseTimeBudgetWithoutTreatingItAsLoadTesting() {
        given()
                .spec(jsonRequest)
                .queryParam("ms", 30)
        .when()
                .get("/slow")
        .then()
                .statusCode(200)
                .time(lessThan(1_000L));
    }
}
