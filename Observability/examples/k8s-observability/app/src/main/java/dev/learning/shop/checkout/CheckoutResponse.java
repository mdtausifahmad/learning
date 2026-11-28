package dev.learning.shop.checkout;

public record CheckoutResponse(String orderId, String paymentId, String status) {
}
