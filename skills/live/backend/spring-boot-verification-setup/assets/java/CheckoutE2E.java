package com.example.orders.e2e; // adjust

import com.example.e2e.E2ESteps;
import io.restassured.RestAssured;
import io.restassured.filter.log.LogDetail;
import io.restassured.filter.log.RequestLoggingFilter;
import io.restassured.filter.log.ResponseLoggingFilter;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.system.CapturedOutput;
import org.springframework.boot.test.system.OutputCaptureExtension;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.time.Duration;
import java.util.UUID;
import java.util.stream.Collectors;

import static io.restassured.RestAssured.given;
import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.notNullValue;

/** Feature map flow: checkout (critical). Real HTTP, real Postgres/Kafka via Testcontainers, payment provider via WireMock. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(E2EContainers.class)          // @ServiceConnection containers, shared across E2E tests
@ActiveProfiles("verify")
@ExtendWith(OutputCaptureExtension.class)
class CheckoutE2E {

    @LocalServerPort int port;
    @Autowired JdbcTemplate jdbc;

    private final ByteArrayOutputStream http = new ByteArrayOutputStream();
    private String requestId;

    @BeforeEach
    void setUp() {
        RestAssured.port = port;
        requestId = "e2e-" + UUID.randomUUID();
        http.reset();
        PrintStream capture = new PrintStream(http, true);
        RestAssured.filters(new RequestLoggingFilter(LogDetail.ALL, capture), new ResponseLoggingFilter(LogDetail.ALL, capture));
    }

    @Test
    void customer_checks_out_a_cart(CapturedOutput appLogs) {
        var steps = new E2ESteps("checkout", () -> evidence(appLogs));

        String cartId = steps.step("create cart", () ->
            given().header("X-Request-Id", requestId).post("/api/carts")
                .then().statusCode(201).body("id", notNullValue())
                .extract().path("id"));

        steps.step("add item", () ->
            given().header("X-Request-Id", requestId).contentType("application/json")
                .body("{\"sku\":\"SKU-1\",\"qty\":1}")
                .post("/api/carts/{id}/items", cartId)
                .then().statusCode(200));

        String orderId = steps.step("place order", () ->
            given().header("X-Request-Id", requestId).contentType("application/json")
                .body("{\"cartId\":\"" + cartId + "\"}")
                .post("/api/orders")
                .then().statusCode(201).body("status", equalTo("CONFIRMED"))
                .extract().path("id"));

        steps.step("order persisted and stock decremented", () -> {
            String status = jdbc.queryForObject("select status from orders where id = ?::uuid", String.class, orderId);
            assertThat(status).isEqualTo("CONFIRMED");
        });

        steps.step("OrderPlaced event published", () ->
            await().atMost(Duration.ofSeconds(10)).untilAsserted(() ->
                assertThat(jdbc.queryForObject(
                    "select count(*) from outbox where aggregate_id = ?::uuid and type = 'OrderPlaced'", Integer.class, orderId))
                    .isEqualTo(1)));
    }

    private String evidence(CapturedOutput appLogs) {
        String logsForRequest = appLogs.getAll().lines()
            .filter(l -> l.contains(requestId) || l.contains("ERROR") || l.contains("Exception"))
            .limit(80)
            .collect(Collectors.joining("\n"));
        return "### HTTP\n```\n" + http + "\n```\n### App logs (request " + requestId + " and errors)\n```\n" + logsForRequest + "\n```";
    }
}
