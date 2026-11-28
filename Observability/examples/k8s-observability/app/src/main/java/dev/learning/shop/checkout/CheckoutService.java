package dev.learning.shop.checkout;

import io.opentelemetry.api.GlobalOpenTelemetry;
import io.opentelemetry.api.common.AttributeKey;
import io.opentelemetry.api.common.Attributes;
import io.opentelemetry.api.metrics.LongCounter;
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.instrumentation.annotations.SpanAttribute;
import io.opentelemetry.instrumentation.annotations.WithSpan;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.server.ResponseStatusException;

@Service
@Profile("checkout")
public class CheckoutService {

    private static final Logger log = LoggerFactory.getLogger(CheckoutService.class);
    private static final AttributeKey<String> OUTCOME = AttributeKey.stringKey("outcome");

    private final PaymentClient paymentClient;
    private final AuditService auditService;
    // A business metric through the OTel API. The agent's SDK exports it as
    // `shop_orders_total` after Prometheus' OTLP name translation.
    private final LongCounter orders = GlobalOpenTelemetry.getMeter("dev.learning.shop")
            .counterBuilder("shop.orders")
            .setDescription("Checkout attempts by outcome")
            .build();

    public CheckoutService(PaymentClient paymentClient, AuditService auditService) {
        this.paymentClient = paymentClient;
        this.auditService = auditService;
    }

    public CheckoutResponse checkout(CheckoutRequest request) {
        String orderId = UUID.randomUUID().toString();
        long total = priceCart(request.items(), request.amountCents());

        // Enrich the current SERVER span (created by the agent) with a
        // business identifier that is searchable in Tempo with TraceQL:
        //   { span.order.id = "..." }
        Span.current().setAttribute("order.id", orderId);
        log.info("checkout started orderId={} customerId={} totalCents={}",
                orderId, request.customerId(), total);

        try {
            PaymentClient.PaymentResponse payment = paymentClient.charge(orderId, total);
            orders.add(1, Attributes.of(OUTCOME, "paid"));
            auditService.record(orderId, "paid");
            log.info("checkout completed orderId={} paymentId={}", orderId, payment.paymentId());
            return new CheckoutResponse(orderId, payment.paymentId(), "PAID");
        } catch (RestClientResponseException e) {
            orders.add(1, Attributes.of(OUTCOME, "payment_failed"));
            auditService.record(orderId, "payment_failed");
            log.error("payment failed orderId={} status={}", orderId, e.getStatusCode().value());
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "payment failed", e);
        }
    }

    /**
     * {@code @WithSpan} makes the agent open an INTERNAL child span around this
     * method; {@code @SpanAttribute} records the argument on that span. Spans
     * like this show *where* time goes inside one service.
     */
    @WithSpan("checkout.price-cart")
    long priceCart(@SpanAttribute("cart.items") int items, long amountCents) {
        long discount = items >= 5 ? amountCents / 10 : 0;
        Span.current().setAttribute("cart.discount_cents", discount);
        return amountCents - discount;
    }
}
