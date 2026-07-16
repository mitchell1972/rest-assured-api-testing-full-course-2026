package com.course.api.tests;

import com.course.api.support.BaseApiTest;
import io.restassured.http.Cookie;
import org.junit.jupiter.api.Test;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.everyItem;
import static org.hamcrest.Matchers.greaterThanOrEqualTo;
import static org.hamcrest.Matchers.hasSize;

class RequestInputsTest extends BaseApiTest {
    @Test
    void useQueryParametersWithoutConcatenatingUrls() {
        given()
                .spec(jsonRequest)
                .queryParam("author", "joshua")
                .queryParam("minYear", 2010)
        .when()
                .get("/search")
        .then()
                .statusCode(200)
                .body("$", hasSize(1))
                .body("[0].title", equalTo("Effective Java"))
                .body("year", everyItem(greaterThanOrEqualTo(2010)));
    }

    @Test
    void usePathParametersForReadableResourceUrls() {
        given()
                .spec(jsonRequest)
                .pathParam("bookId", 1)
        .when()
                .get("/books/{bookId}")
        .then()
                .statusCode(200)
                .header("ETag", equalTo("\"book-1\""))
                .body("id", equalTo(1));
    }

    @Test
    void captureAndReuseCookies() {
        String session = given()
                .spec(jsonRequest)
        .when()
                .get("/cookies")
        .then()
                .statusCode(200)
                .body("session", equalTo("created"))
                .extract()
                .cookie("course_session");

        given()
                .spec(jsonRequest)
                .cookie(new Cookie.Builder("course_session", session).build())
        .when()
                .get("/cookies")
        .then()
                .statusCode(200)
                .body("session", equalTo("reused"));
    }
}
