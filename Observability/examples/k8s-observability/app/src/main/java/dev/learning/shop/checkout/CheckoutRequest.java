package dev.learning.shop.checkout;

public record CheckoutRequest(String customerId, int items, long amountCents) {
}
