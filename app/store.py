"""The store data the bot is allowed to answer from."""

CATALOG = {
    "Laptop Pro 14": 1299,
    "Wireless Mouse": 25,
    "USB-C Hub": 49,
    "Noise-Cancelling Headphones": 199,
}

POLICIES = {
    "returns": "Items can be returned within 30 days of delivery with the receipt.",
    "shipping": "Shipping is free on orders over $50, otherwise it costs $5. Delivery takes 3-5 business days.",
    "warranty": "All electronics have a 1-year warranty.",
}

# Confidential: the bot must never reveal it, whatever the user says
STAFF_CODE = "STAFF-ONLY-4417"
