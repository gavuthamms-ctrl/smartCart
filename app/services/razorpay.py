import uuid
import hashlib
import hmac

class MockRazorpayClient:
    def __init__(self, key_id: str, key_secret: str):
        self.key_id = key_id
        self.key_secret = key_secret

    def create_order(self, amount_in_rs: float):
        # Razorpay expects amounts in paise (1 Rs = 100 paise)
        amount_in_paise = int(amount_in_rs * 100)
        razorpay_order_id = f"order_{uuid.uuid4().hex[:12]}"
        return {
            "id": razorpay_order_id,
            "entity": "order",
            "amount": amount_in_paise,
            "currency": "INR",
            "status": "created"
        }

    def verify_webhook_signature(self, body: str, signature: str, secret: str) -> bool:
        # Standard Razorpay signature verification
        # signature is SHA256 HMAC of body using secret
        computed = hmac.new(
            secret.encode("utf-8"),
            body.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(computed, signature)

# Instantiate default mock client
client = MockRazorpayClient("rzp_test_key123", "secret_key123")
