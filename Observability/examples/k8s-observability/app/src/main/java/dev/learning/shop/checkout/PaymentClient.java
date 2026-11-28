package dev.learning.shop.checkout;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

@Component
@Profile("checkout")
public class PaymentClient {

    public record PaymentRequest(String orderId, long amountCents) {
    }

    public record PaymentResponse(String paymentId, String status) {
    }

    private final RestClient restClient;

    // Build from the auto-configured RestClient.Builder, not RestClient.create():
    // Spring Boot's builder carries the shared HTTP client setup, and the agent
    // instruments the underlying HTTP client so every call becomes a CLIENT span
    // and injects the W3C `traceparent` header into the outgoing request.
    public PaymentClient(RestClient.Builder builder,
                         @Value("${shop.payment.base-url}") String paymentBaseUrl) {
        this.restClient = builder.baseUrl(paymentBaseUrl).build();
    }

    public PaymentResponse charge(String orderId, long amountCents) {
        return restClient.post()
                .uri("/api/payments")
                .body(new PaymentRequest(orderId, amountCents))
                .retrieve()
                .body(PaymentResponse.class);
    }
}
