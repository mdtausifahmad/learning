package dev.learning.shop.payment;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;

import org.junit.jupiter.api.Test;

class ChaosPolicyTest {

    @Test
    void rollsMapToFailureThenSlowThenOk() {
        assertThat(new ChaosPolicy(0.1, 0.2, () -> 0.05).next()).isEqualTo(ChaosPolicy.Outcome.FAIL);
        assertThat(new ChaosPolicy(0.1, 0.2, () -> 0.25).next()).isEqualTo(ChaosPolicy.Outcome.SLOW);
        assertThat(new ChaosPolicy(0.1, 0.2, () -> 0.50).next()).isEqualTo(ChaosPolicy.Outcome.OK);
    }

    @Test
    void rejectsRatesAboveOne() {
        assertThatIllegalArgumentException().isThrownBy(() -> new ChaosPolicy(0.6, 0.5, () -> 0));
    }
}
