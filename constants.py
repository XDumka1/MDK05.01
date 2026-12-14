"""Справочники статусов, ролей и допустимых переходов."""

ROLE_MANAGER = "manager"
ROLE_CASHIER = "cashier"
ROLE_COOK = "cook"

ROLE_LABELS = {
    ROLE_MANAGER: "Менеджер",
    ROLE_CASHIER: "Кассир",
    ROLE_COOK: "Повар",
}

STATUS_ACCEPTED = "accepted"
STATUS_PREPARING = "preparing"
STATUS_READY = "ready"
STATUS_DELIVERING = "delivering"
STATUS_COMPLETED = "completed"
STATUS_CANCELLED = "cancelled"

STATUS_LABELS = {
    STATUS_ACCEPTED: "Принят",
    STATUS_PREPARING: "Готовится",
    STATUS_READY: "Готов",
    STATUS_DELIVERING: "В доставке",
    STATUS_COMPLETED: "Завершён",
    STATUS_CANCELLED: "Отменён",
}

STATUS_BADGES = {
    STATUS_ACCEPTED: "secondary",
    STATUS_PREPARING: "warning",
    STATUS_READY: "info",
    STATUS_DELIVERING: "primary",
    STATUS_COMPLETED: "success",
    STATUS_CANCELLED: "danger",
}

ACTIVE_STATUSES = (STATUS_ACCEPTED, STATUS_PREPARING, STATUS_READY, STATUS_DELIVERING)

ORDER_TYPE_PICKUP = "pickup"
ORDER_TYPE_DELIVERY = "delivery"

ORDER_TYPE_LABELS = {
    ORDER_TYPE_PICKUP: "Самовывоз",
    ORDER_TYPE_DELIVERY: "Доставка",
}

# Из какого статуса в какие можно перейти.
STATUS_TRANSITIONS = {
    STATUS_ACCEPTED: (STATUS_PREPARING, STATUS_CANCELLED),
    STATUS_PREPARING: (STATUS_READY, STATUS_CANCELLED),
    STATUS_READY: (STATUS_DELIVERING, STATUS_COMPLETED, STATUS_CANCELLED),
    STATUS_DELIVERING: (STATUS_COMPLETED, STATUS_CANCELLED),
    STATUS_COMPLETED: (),
    STATUS_CANCELLED: (),
}

# Действия повара (остальное доступно кассиру и менеджеру).
COOK_ACTIONS = (STATUS_PREPARING, STATUS_READY)
