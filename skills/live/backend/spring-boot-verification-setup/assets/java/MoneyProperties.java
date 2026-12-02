package com.example.pricing; // adjust

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.json.JsonMapper;
import net.jqwik.api.*;
import net.jqwik.api.constraints.IntRange;

import java.math.BigDecimal;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

/** Example properties: invariant, round-trip, idempotency. Replace the domain types with yours. */
class MoneyProperties {

    private final ObjectMapper mapper = JsonMapper.builder().findAndAddModules().build();

    @Property
    void order_total_is_never_negative(@ForAll("lines") List<Line> lines, @ForAll @IntRange(min = 0, max = 100) int discountPercent) {
        BigDecimal total = PriceCalculator.total(lines, discountPercent);   // your production code
        assertThat(total).isGreaterThanOrEqualTo(BigDecimal.ZERO);
    }

    @Property
    void order_dto_survives_json_round_trip(@ForAll("orders") OrderDto dto) throws Exception {
        OrderDto back = mapper.readValue(mapper.writeValueAsString(dto), OrderDto.class);
        assertThat(back).isEqualTo(dto);
    }

    @Property
    void applying_the_same_payment_event_twice_equals_once(@ForAll("paymentEvents") PaymentEvent event) {
        var once = new Ledger().apply(event);
        var twice = new Ledger().apply(event).apply(event);
        assertThat(twice.balance()).isEqualByComparingTo(once.balance());
    }

    @Provide Arbitrary<List<Line>> lines() {
        Arbitrary<BigDecimal> price = Arbitraries.bigDecimals().between(BigDecimal.ZERO, new BigDecimal("10000")).ofScale(2);
        Arbitrary<Integer> qty = Arbitraries.integers().between(1, 50);
        return Combinators.combine(price, qty).as(Line::new).list().ofMaxSize(20);
    }

    @Provide Arbitrary<OrderDto> orders() { /* build from your DTO's fields */ return Arbitraries.of(OrderDto.sample()); }
    @Provide Arbitrary<PaymentEvent> paymentEvents() { /* ids, amounts, types */ return Arbitraries.of(PaymentEvent.sample()); }
}
