import uuid


class ShopperAgent:
    """
    Stub shopper – receives a list of ingredients and returns a mock
    confirmation that an order was placed.
    In a real implementation this would call Instacart, AWS Fresh,
    or a local grocery API.
    """

    def place_order(self, ingredients: list[str]) -> dict:
        if not ingredients:
            return {
                "status": "nothing-needed",
                "order_id": None,
                "ingredients": [],
                "message": "Pantry covers every ingredient — no order needed.",
            }
        # Mock response – in production this would be an HTTP call to a
        # grocery service and would handle authentication, error handling,
        # shipping options, etc.
        return {
            "status": "confirmed",
            "order_id": f"ord-{uuid.uuid4().hex[:10]}",
            "ingredients": ingredients,
            "message": "Your order has been placed. A confirmation email will be sent.",
        }
