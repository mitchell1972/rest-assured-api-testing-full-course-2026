package com.course.api.tests;

import com.course.api.support.BaseApiTest;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;

class DataDrivenTest extends BaseApiTest {
    @ParameterizedTest(name = "book {0} should be {1}")
    @CsvSource({
            "1, Clean Code",
            "2, Effective Java",
            "3, The Pragmatic Programmer"
    })
    void verifyMultipleExamplesWithoutCopyPaste(int id, String expectedTitle) {
        given()
                .spec(jsonRequest)
        .when()
                .get("/books/{id}", id)
        .then()
                .statusCode(200)
                .body("title", equalTo(expectedTitle));
    }

    @ParameterizedTest
    @ValueSource(ints = {-1, 0, 9999})
    void unknownIdentifiersReturnTheSameContract(int id) {
        given()
                .spec(jsonRequest)
        .when()
                .get("/books/{id}", id)
        .then()
                .statusCode(404)
                .body("code", equalTo("BOOK_NOT_FOUND"));
    }
}
