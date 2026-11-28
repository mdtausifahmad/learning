package dev.learning.shop.payment;

import java.util.function.DoubleSupplier;

/**
 * Decides, per request, whether to inject a failure or a slow response, so the
 * pipeline has errors and >1.5 s traces for tail sampling and exemplars.
 */
public class ChaosPolicy {

    public enum Outcome { OK, FAIL, SLOW }

    private final double failureRate;
    private final double slowRate;
    private final DoubleSupplier random;

    public ChaosPolicy(double failureRate, double slowRate, DoubleSupplier random) {
        if (failureRate < 0 || slowRate < 0 || failureRate + slowRate > 1) {
            throw new IllegalArgumentException("rates must be >= 0 and sum to <= 1");
        }
        this.failureRate = failureRate;
        this.slowRate = slowRate;
        this.random = random;
    }

    public Outcome next() {
        double roll = random.getAsDouble();
        if (roll < failureRate) {
            return Outcome.FAIL;
        }
        if (roll < failureRate + slowRate) {
            return Outcome.SLOW;
        }
        return Outcome.OK;
    }
}
