from app.generated.models import Order


def get_order(order_id: str) -> Order:
    return Order(id=order_id)
