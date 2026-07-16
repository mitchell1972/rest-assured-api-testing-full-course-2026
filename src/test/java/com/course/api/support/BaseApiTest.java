package com.course.api.support;

import io.restassured.RestAssured;
import io.restassured.builder.RequestSpecBuilder;
import io.restassured.builder.ResponseSpecBuilder;
import io.restassured.filter.log.LogDetail;
import io.restassured.http.ContentType;
import io.restassured.specification.RequestSpecification;
import io.restassured.specification.ResponseSpecification;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;

import static org.hamcrest.Matchers.lessThan;

public abstract class BaseApiTest {
    protected static TestApiServer api;
    protected static RequestSpecification jsonRequest;
    protected static ResponseSpecification successResponse;

    @BeforeAll
    static void startApi() throws Exception {
        api = new TestApiServer();
        api.start();

        RestAssured.baseURI = "http://127.0.0.1";
        RestAssured.port = api.port();
        RestAssured.enableLoggingOfRequestAndResponseIfValidationFails();

        jsonRequest = new RequestSpecBuilder()
                .setBasePath("/api")
                .setContentType(ContentType.JSON)
                .setAccept(ContentType.JSON)
                .addHeader("X-Test-Suite", "rest-assured-full-course")
                .log(LogDetail.METHOD)
                .build();

        successResponse = new ResponseSpecBuilder()
                .expectStatusCode(200)
                .expectContentType(ContentType.JSON)
                .expectResponseTime(lessThan(2_000L))
                .build();
    }

    @AfterAll
    static void stopApi() {
        RestAssured.reset();
        if (api != null) {
            api.stop();
        }
    }

    @BeforeEach
    void resetTestData() {
        api.resetData();
    }
}
