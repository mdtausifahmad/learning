package dev.learning.shop.checkout;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;

@Service
@Profile("checkout")
public class AuditService {

    private static final Logger log = LoggerFactory.getLogger(AuditService.class);

    /**
     * Runs on a Spring task-executor thread, not the request thread. Trace
     * context lives in a ThreadLocal, so it would normally be lost here. The
     * agent wraps tasks submitted to executors and restores the submitting
     * thread's context, so this log line carries the request's trace_id.
     */
    @Async
    public void record(String orderId, String outcome) {
        log.info("audit recorded orderId={} outcome={}", orderId, outcome);
    }
}
