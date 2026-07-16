package com.course.api.tests;

import com.course.api.support.BaseApiTest;
import io.restassured.path.json.JsonPath;
import io.restassured.response.Response;
import org.junit.jupiter.api.Test;

import java.util.List;

import static io.restassured.RestAssured.given;
import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.allOf;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.everyItem;
import static org.hamcrest.Matchers.greaterThan;
import static org.hamcrest.Matchers.hasItem;
import static org.hamcrest.Matchers.hasKey;
import static org.hamcrest.Matchers.is;

class AssertionsAndExtractionTest extends BaseApiTest {
    @Test
    void combineStatusHeaderBodyAndResponseTimeAssertions() {
        given()
                .spec(jsonRequest)
        .when()
                .get("/books/1")
        .then()
                .statusCode(allOf(greaterThan(199), is(200)))
                .header("Content-Type", containsString("application/json"))
                .body("$", hasKey("title"))
                .body("genre", equalTo("software"))
                .time(org.hamcrest.Matchers.lessThan(2_000L));
    }

    @Test
    void extractCollectionsWithJsonPathAndApplyBusinessAssertions() {
        Response response = given()
                .spec(jsonRequest)
        .when()
                .get("/books")
        .then()
                .statusCode(200)
                .body("title", hasItem("Effective Java"))
                .body("year", everyItem(greaterThan(2000)))
                .extract()
                .response();

        JsonPath json = response.jsonPath();
        List<String> availableTitles = json.getList("findAll { it.available }.title");
        assertThat(availableTitles).containsExactly("Clean Code", "Effective Java");
    }
}
