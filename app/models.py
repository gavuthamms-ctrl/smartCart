import datetime
from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, DateTime, Text, Enum, Float, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base

class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, index=True, nullable=False)
    parent_id = Column(Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=True)
    return_window_days = Column(Integer, default=7)

    # Self-referential relationship
    parent = relationship("Category", remote_side=[id], backref="children")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, nullable=True)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="customer") # enum values: guest, customer, admin, supplier
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    addresses = relationship("Address", back_populates="user", cascade="all, delete-orphan")
    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")

class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_token = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True) # Nullable for guest sessions
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)

    user = relationship("User", back_populates="sessions")

class Seller(Base):
    __tablename__ = "sellers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    type = Column(String, default="smart_cart_direct") # enum: smart_cart_direct, third_party
    status = Column(String, default="active") # enum: active, suspended

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash = Column(String, unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False)

    user = relationship("User")

class Address(Base):
    __tablename__ = "addresses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    pincode = Column(String, nullable=False)
    line1 = Column(Text, nullable=False)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    is_default = Column(Boolean, default=False)

    user = relationship("User", back_populates="addresses")

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    brand = Column(String, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    seller_id = Column(Integer, ForeignKey("sellers.id", ondelete="SET NULL"), nullable=True)
    description = Column(Text, nullable=True)
    specs_json = Column(Text, nullable=True) # JSON specifications dictionary
    mrp = Column(Integer, nullable=False)
    selling_price = Column(Integer, nullable=False)
    discount_percent = Column(Integer, default=0)
    rating_avg = Column(Float, default=0.0)
    rating_count = Column(Integer, default=0)
    units_sold_7d = Column(Integer, default=0)
    is_deal = Column(Boolean, default=False)
    deal_end_time = Column(DateTime, nullable=True)
    active = Column(Boolean, default=True)
    slug = Column(String, unique=True, index=True, nullable=True)
    hsn_code = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


    category = relationship("Category")
    seller = relationship("Seller")
    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="product", cascade="all, delete-orphan")

class ProductVariant(Base):
    __tablename__ = "product_variants"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    color = Column(String, nullable=False)
    sku = Column(String, unique=True, index=True, nullable=False)
    stock_qty = Column(Integer, default=0)
    image_urls_json = Column(Text, nullable=False) # JSON list of image strings

    product = relationship("Product", back_populates="variants")

class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    rating = Column(Integer, nullable=False) # 1-5
    text = Column(Text, nullable=False)
    photo_url = Column(String, nullable=True)
    verified_purchase = Column(Boolean, default=False)
    status = Column(String, default="visible") # visible/flagged/removed
    seller_response_text = Column(Text, nullable=True)
    seller_responded_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    product = relationship("Product", back_populates="reviews")
    user = relationship("User")

class HomepageSlide(Base):
    __tablename__ = "homepage_slides"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String, nullable=False) # enum: hero / feature
    image_url = Column(String, nullable=False)
    headline = Column(String, nullable=False)
    subheadline = Column(String, nullable=True)
    discount_label = Column(String, nullable=True)
    link_target = Column(String, nullable=False)
    sort_order = Column(Integer, default=0)
    active = Column(Boolean, default=True)

class Subscriber(Base):
    __tablename__ = "subscribers"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class Offer(Base):
    __tablename__ = "offers"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    seller_id = Column(Integer, ForeignKey("sellers.id", ondelete="CASCADE"), nullable=False)
    price = Column(Float, nullable=False)
    stock = Column(Integer, default=0)
    fulfillment_speed_days = Column(Integer, default=3)

    product = relationship("Product", back_populates="offers" if hasattr(Product, "offers") else None)
    seller = relationship("Seller")

class Cart(Base):
    __tablename__ = "carts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    session_id = Column(String, nullable=True) # string token from guest
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User")
    items = relationship("CartItem", back_populates="cart", cascade="all, delete-orphan")

class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint('cart_id', 'variant_id', name='uq_cart_variant'),
    )

    id = Column(Integer, primary_key=True, index=True)
    cart_id = Column(Integer, ForeignKey("carts.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    offer_id = Column(Integer, ForeignKey("offers.id", ondelete="CASCADE"), nullable=False)
    variant_id = Column(Integer, ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=False)
    qty = Column(Integer, default=1, nullable=False)
    price_at_add_time = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    cart = relationship("Cart", back_populates="items")
    product = relationship("Product")
    offer = relationship("Offer")
    variant = relationship("ProductVariant")

class Coupon(Base):
    __tablename__ = "coupons"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True, nullable=False)
    type = Column(String, nullable=False) # flat, percent, free_shipping
    value = Column(Float, nullable=False)
    max_discount_cap = Column(Float, nullable=True)
    min_cart_value = Column(Float, default=0.0)
    category_restriction = Column(String, nullable=True) # category slug or name
    payment_method_restriction = Column(String, nullable=True) # payment gateway / card type
    starts_at = Column(DateTime, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    usage_limit_total = Column(Integer, nullable=False)
    usage_limit_per_user = Column(Integer, default=1)
    times_used = Column(Integer, default=0)
    active = Column(Boolean, default=True)

class CouponRedemption(Base):
    __tablename__ = "coupon_redemptions"

    id = Column(Integer, primary_key=True, index=True)
    coupon_id = Column(Integer, ForeignKey("coupons.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=True) # nullable until order created
    discount_amount = Column(Float, default=0.0, nullable=False)
    redeemed_at = Column(DateTime, default=datetime.datetime.utcnow)

    coupon = relationship("Coupon")
    user = relationship("User")
    order = relationship("Order")

class FlashSale(Base):
    __tablename__ = "flash_sales"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    flash_price = Column(Float, nullable=False)
    allocated_stock = Column(Integer, nullable=False)
    remaining_stock = Column(Integer, nullable=False)
    per_user_limit = Column(Integer, default=1)
    starts_at = Column(DateTime, nullable=False)
    expires_at = Column(DateTime, nullable=False)

    product = relationship("Product")

class WishlistItem(Base):
    __tablename__ = "wishlist_items"
    __table_args__ = (
        UniqueConstraint('user_id', 'product_id', name='uq_user_product_wishlist'),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    product = relationship("Product")
    user = relationship("User")

class StockNotification(Base):
    __tablename__ = "stock_notifications"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    variant_id = Column(Integer, ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=False)
    email = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    product = relationship("Product")
    variant = relationship("ProductVariant")



class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    address_id = Column(Integer, ForeignKey("addresses.id", ondelete="SET NULL"), nullable=True)
    status = Column(String, default="placed") # enum: placed/confirmed/packed/shipped/out_for_delivery/delivered/cancelled/returned/refunded
    payment_method = Column(String, nullable=False) # enum: cod/upi/card/netbanking
    payment_status = Column(String, default="pending") # enum: pending/paid/failed/refunded
    subtotal = Column(Float, nullable=False)
    discount_total = Column(Float, default=0.0)
    delivery_fee = Column(Float, default=0.0)
    tax_amount = Column(Float, default=0.0) # intra CGST/SGST or inter IGST
    total = Column(Float, nullable=False)
    coupon_code = Column(String, nullable=True)
    razorpay_order_id = Column(String, nullable=True)
    razorpay_payment_id = Column(String, nullable=True)
    placed_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User")
    address = relationship("Address")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    history = relationship("OrderStatusHistory", back_populates="order", cascade="all, delete-orphan")

class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    offer_id = Column(Integer, ForeignKey("offers.id", ondelete="SET NULL"), nullable=True)
    variant_id = Column(Integer, ForeignKey("product_variants.id", ondelete="SET NULL"), nullable=True)
    qty = Column(Integer, default=1, nullable=False)
    price_at_purchase = Column(Float, nullable=False)
    hsn_code = Column(String, nullable=True)
    supplier_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True) # Module 6 maps this
    tracking_id = Column(String, nullable=True)
    item_status = Column(String, default="placed")

    order = relationship("Order", back_populates="items")
    product = relationship("Product")
    offer = relationship("Offer")
    variant = relationship("ProductVariant")
    supplier = relationship("User")

class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    shiprocket_shipment_id = Column(String, nullable=True)
    awb_number = Column(String, nullable=True)
    carrier_name = Column(String, nullable=True)
    status = Column(String, default="created") # created, picked_up, in_transit, out_for_delivery, delivered, rto
    estimated_delivery_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    order = relationship("Order")

class ShipmentStatusEvent(Base):
    __tablename__ = "shipment_status_events"

    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(Integer, ForeignKey("shipments.id", ondelete="CASCADE"), nullable=False)
    status = Column(String, nullable=False)
    raw_webhook_payload = Column(Text, nullable=True) # JSON raw payload
    received_at = Column(DateTime, default=datetime.datetime.utcnow)

    shipment = relationship("Shipment")

class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    invoice_number = Column(String, unique=True, nullable=False) # e.g. INV-2026-0001
    gstin = Column(String, nullable=False)
    tax_breakdown = Column(Text, nullable=True) # JSON structure: cgst, sgst, igst amounts
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)

    order = relationship("Order")

class OrderStatusHistory(Base):
    __tablename__ = "order_status_history"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    status = Column(String, nullable=False)
    changed_at = Column(DateTime, default=datetime.datetime.utcnow)
    note = Column(Text, nullable=True)

    order = relationship("Order", back_populates="history")

class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    gateway_ref = Column(String, nullable=True)
    amount = Column(Integer, nullable=False)
    status = Column(String, default="initiated") # initiated/success/failed
    raw_response_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    order = relationship("Order")

class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    contact_email = Column(String, nullable=False)
    contact_phone = Column(String, nullable=False)
    dispatch_pincode = Column(String, nullable=False)
    avg_dispatch_days = Column(Integer, default=3, nullable=False)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class SupplierProduct(Base):
    __tablename__ = "supplier_products"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    cost_price = Column(Integer, nullable=False)

    supplier = relationship("Supplier")
    product = relationship("Product")


class ProductView(Base):
    __tablename__ = "product_views"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    session_id = Column(String, nullable=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    viewed_at = Column(DateTime, default=datetime.datetime.utcnow)

    product = relationship("Product")
    user = relationship("User")

class SearchQuery(Base):
    __tablename__ = "search_queries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    session_id = Column(String, nullable=True)
    query_text = Column(String, nullable=False)
    result_count = Column(Integer, default=0)
    clicked_product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    product = relationship("Product")
    user = relationship("User")

class ProductQuestion(Base):
    __tablename__ = "product_questions"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    question_text = Column(Text, nullable=False)
    status = Column(String, default="visible") # visible/flagged/removed
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    product = relationship("Product")
    user = relationship("User")
    answers = relationship("ProductAnswer", back_populates="question", cascade="all, delete-orphan")

class ProductAnswer(Base):
    __tablename__ = "product_answers"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("product_questions.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    answer_text = Column(Text, nullable=False)
    is_seller_answer = Column(Boolean, default=False)
    upvotes = Column(Integer, default=0)
    status = Column(String, default="visible") # visible/flagged/removed
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    question = relationship("ProductQuestion", back_populates="answers")
    user = relationship("User")

class AnswerUpvote(Base):
    __tablename__ = "answer_upvotes"

    id = Column(Integer, primary_key=True, index=True)
    answer_id = Column(Integer, ForeignKey("product_answers.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    session_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class ReturnRequest(Base):
    __tablename__ = "return_requests"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    order_item_id = Column(Integer, ForeignKey("order_items.id", ondelete="CASCADE"), nullable=False)
    reason_code = Column(String, nullable=False) # enum: defective, wrong_item, not_as_described, changed_mind, damaged_transit
    return_type = Column(String, default="refund") # refund / replacement
    photo_urls_json = Column(Text, nullable=True) # JSON list of photos
    status = Column(String, default="requested") # requested, approved, rejected, pickup_scheduled, picked_up, received, refunded, replaced
    shiprocket_reverse_pickup_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    order = relationship("Order")
    order_item = relationship("OrderItem")

class WalletCredit(Base):
    __tablename__ = "wallet_credits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Float, nullable=False)
    source_return_request_id = Column(Integer, ForeignKey("return_requests.id", ondelete="SET NULL"), nullable=True)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User")
    return_request = relationship("ReturnRequest")

class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="SET NULL"), nullable=True)
    category = Column(String, nullable=False) # order_issue, product_question, return_refund, payment_issue, other
    status = Column(String, default="open") # open, awaiting_customer, awaiting_admin, resolved, closed
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User")
    order = relationship("Order")
    messages = relationship("SupportTicketMessage", back_populates="ticket", cascade="all, delete-orphan")

class SupportTicketMessage(Base):
    __tablename__ = "support_ticket_messages"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False)
    sender_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    sender_role = Column(String, nullable=False) # customer / admin
    message_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    ticket = relationship("SupportTicket", back_populates="messages")
    sender = relationship("User")

class FraudFlag(Base):
    __tablename__ = "fraud_flags"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    rule_triggered = Column(String, nullable=False) # velocity, address_mismatch, cod_history, other
    details_json = Column(Text, nullable=True) # JSON details
    status = Column(String, default="pending_review") # pending_review, approved, cancelled, verification_requested
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)

    order = relationship("Order")

class ReviewFlag(Base):
    __tablename__ = "review_flags"

    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False)
    flagged_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    reason = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    review = relationship("Review")
    user = relationship("User")

class NotificationJob(Base):
    __tablename__ = "notification_jobs"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String, nullable=False) # order_confirmation, shipment_update, return_update, ticket_reply, abandoned_cart, campaign
    channel = Column(String, nullable=False) # email, sms, push
    recipient_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    payload_json = Column(Text, nullable=False) # JSON payload
    status = Column(String, default="queued") # queued, sent, failed, retrying
    attempts = Column(Integer, default=0)
    last_attempt_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    recipient = relationship("User")

class MarketingPreference(Base):
    __tablename__ = "marketing_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    marketing_opt_in = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User")

class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    segment_filter_json = Column(Text, nullable=False) # JSON segmentation criteria
    channel = Column(String, nullable=False) # email, sms, push
    message_content = Column(Text, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    created_by = relationship("User")

class AbandonedCartReminder(Base):
    __tablename__ = "abandoned_cart_reminders"

    id = Column(Integer, primary_key=True, index=True)
    cart_id = Column(Integer, ForeignKey("carts.id", ondelete="CASCADE"), nullable=False)
    reminder_stage = Column(Integer, default=1) # 1 or 2
    sent_at = Column(DateTime, default=datetime.datetime.utcnow)

    cart = relationship("Cart")





