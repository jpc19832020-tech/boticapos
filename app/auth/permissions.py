from functools import wraps
from typing import Callable
from app.db.models import User
from app.core.session_manager import session_manager

# Define roles and their permissions
# This is a simplified representation. In a real app, this might be more granular
# and stored in a database or a more complex configuration.
PERMISSIONS = {
    "admin": {
        "can_sell": True,
        "can_open_close_own_cash": True,
        "can_view_stock": True,
        "can_modify_prices_costs": True,
        "can_authorize_discounts_cancellations": True,
        "can_configure_app": True,
        "can_manage_users": True,
        "can_manage_products": True,
        "can_manage_batches": True,
        "can_manage_suppliers": True,
        "can_manage_purchases": True,
        "can_manage_customers": True,
        "can_view_reports": True,
        "can_audit_log": True,
        "can_backup_restore": True,
    },
    "seller": {
        "can_sell": True,
        "can_open_close_own_cash": True,
        "can_view_stock": True,
        "can_modify_prices_costs": False,
        "can_authorize_discounts_cancellations": False,
        "can_configure_app": False,
        "can_manage_users": False,
        "can_manage_products": False,
        "can_manage_batches": False,
        "can_manage_suppliers": False,
        "can_manage_purchases": False,
        "can_manage_customers": True, # Can register new customers
        "can_view_reports": False,
        "can_audit_log": False,
        "can_backup_restore": False,
    }
}

def has_permission(permission_key: str) -> Callable:
    """
    Decorator to check if the current user has a specific permission.
    Raises an exception or returns False if permission is denied.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            current_user: User = session_manager.get_current_user()
            if not current_user:
                raise PermissionError("No active user session.")

            role_name = current_user.role.name if current_user.role else "default"
            
            if PERMISSIONS.get(role_name, {}).get(permission_key, False):
                return func(*args, **kwargs)
            else:
                raise PermissionError(f"Permission denied: {permission_key}")
        return wrapper
    return decorator

# Example usage (not part of the file, just for illustration)
# @has_permission("can_modify_prices_costs")
# def update_product_price(product_id, new_price):
#     # Logic to update product price
#     pass