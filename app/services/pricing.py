# Pricing calculation service for Smart Cart

def calculate_cart_totals(cart_items):
    """
    Computes cart subtotal, discount, delivery fee, and grand total entirely server-side.
    cart_items: list of models.CartItem objects.
    """
    mrp_subtotal = 0
    selling_subtotal = 0

    for item in cart_items:
        qty = item.qty
        mrp = item.product.mrp
        selling = item.product.selling_price
        
        mrp_subtotal += mrp * qty
        selling_subtotal += selling * qty

    discount_total = mrp_subtotal - selling_subtotal
    
    # Flat delivery fee logic: Free above ₹499, otherwise flat ₹49
    delivery_fee = 0
    if len(cart_items) > 0 and selling_subtotal < 499:
        delivery_fee = 49

    total = selling_subtotal + delivery_fee

    return {
        "subtotal": mrp_subtotal,
        "discount_total": discount_total,
        "delivery_fee": delivery_fee,
        "total": total
    }
