package com.course.api.tests;

import com.course.api.support.BaseApiTest;
import com.course.api.support.CorrelationIdFilter;
import io.restassured.builder.RequestSpecBuilder;
import io.restassured.specification.RequestSpecification;
import org.junit.jupiter.api.Test;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;

class SpecificationsAndFiltersTest extends BaseApiTest {
    @Test
    void composeReusableSpecificationsAndCrossCuttingFilters() {
        RequestSpecification booksApi = new RequestSpecBuilder()
                .addRequestSpecification(jsonRequest)
                .setBasePath("/api/books")
                .addFilter(new CorrelationIdFilter())
                .build();

        given()
                .spec(booksApi)
        .when()
                .get("/{id}", 3)
        .then()
                .spec(successResponse)
                .body("title", equalTo("The Pragmatic Programmer"));
    }
}
