package dev.learning.shop.payment;

import java.time.Duration;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Profile;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@Profile("payment")
public class PaymentController {

    public record PaymentRequest(String orderId, long amountCents) {
    }

    public record PaymentResponse(String paymentId, String status) {
    }

    private static final Logger log = LoggerFactory.getLogger(PaymentController.class);

    private final ChaosPolicy chaos;
    private final Duration slowDelay;

    public PaymentController(@Value("${shop.payment.failure-rate}") double failureRate,
                             @Value("${shop.payment.slow-rate}") double slowRate,
                             @Value("${shop.payment.slow-delay}") Duration slowDelay) {
        this.chaos = new ChaosPolicy(failureRate, slowRate, () -> ThreadLocalRandom.current().nextDouble());
        this.slowDelay = slowDelay;
    }

    @PostMapping("/api/payments")
    public PaymentResponse charge(@RequestBody PaymentRequest request) throws InterruptedException {
        switch (chaos.next()) {
            case FAIL -> {
                // A 5xx response marks the agent's SERVER span as ERROR, which
                // the tail-sampling `status_code` policy always keeps.
                log.error("card processor rejected orderId={} amountCents={}",
                        request.orderId(), request.amountCents());
                throw new ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR, "card processor error");
            }
            case SLOW -> {
                log.warn("card processor slow orderId={} delayMs={}", request.orderId(), slowDelay.toMillis());
                Thread.sleep(slowDelay);
            }
            case OK -> Thread.sleep(ThreadLocalRandom.current().nextLong(20, 120));
        }
        String paymentId = UUID.randomUUID().toString();
        log.info("payment captured orderId={} paymentId={}", request.orderId(), paymentId);
        return new PaymentResponse(paymentId, "CAPTURED");
    }
}
