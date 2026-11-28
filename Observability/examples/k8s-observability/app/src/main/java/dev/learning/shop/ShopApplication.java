package dev.learning.shop;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableAsync;

/**
 * One artifact, two services. The active Spring profile ({@code checkout} or
 * {@code payment}, set through {@code SPRING_PROFILES_ACTIVE}) decides which
 * controllers exist. The OpenTelemetry Java agent, attached with
 * {@code -javaagent}, does all signal export; this code only uses the API.
 */
@SpringBootApplication
@EnableAsync
public class ShopApplication {

    public static void main(String[] args) {
        SpringApplication.run(ShopApplication.class, args);
    }
}
