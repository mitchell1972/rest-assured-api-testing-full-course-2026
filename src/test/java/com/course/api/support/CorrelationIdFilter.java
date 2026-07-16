package com.course.api.support;

import io.restassured.filter.Filter;
import io.restassured.filter.FilterContext;
import io.restassured.response.Response;
import io.restassured.specification.FilterableRequestSpecification;
import io.restassured.specification.FilterableResponseSpecification;

import java.util.UUID;

public class CorrelationIdFilter implements Filter {
    @Override
    public Response filter(
            FilterableRequestSpecification request,
            FilterableResponseSpecification response,
            FilterContext context
    ) {
        request.header("X-Correlation-Id", "course-" + UUID.randomUUID());
        long started = System.nanoTime();
        Response actual = context.next(request, response);
        long elapsedMs = (System.nanoTime() - started) / 1_000_000;
        System.out.printf("%s %s -> %d (%d ms)%n",
                request.getMethod(), request.getURI(), actual.statusCode(), elapsedMs);
        return actual;
    }
}
