"""align models to runtime schema

Revision ID: align_models_runtime
Revises: 3df9f7a32693
Create Date: 2025-09-12
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'align_models_runtime'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(conn, table: str, column: str) -> bool:
    insp = sa.inspect(conn)
    cols = [c['name'] for c in insp.get_columns(table)]
    return column in cols

def _has_table(conn, table: str) -> bool:
    insp = sa.inspect(conn)
    return table in insp.get_table_names()


def upgrade() -> None:
    bind = op.get_bind()
    # products: add price/cost if missing
    if not _has_column(bind, 'products', 'price'):
        op.add_column('products', sa.Column('price', sa.Float(), nullable=True))
        if _has_column(bind, 'products', 'price_sell'):
            op.execute("UPDATE products SET price = price_sell WHERE price IS NULL")
        op.execute("UPDATE products SET price = COALESCE(price,0)")
    if not _has_column(bind, 'products', 'cost'):
        op.add_column('products', sa.Column('cost', sa.Float(), nullable=True))
        if _has_column(bind, 'products', 'price_cost'):
            op.execute("UPDATE products SET cost = price_cost WHERE cost IS NULL")
        op.execute("UPDATE products SET cost = COALESCE(cost,0)")

    # sale_items: add price/discount if missing
    if not _has_column(bind, 'sale_items', 'price'):
        op.add_column('sale_items', sa.Column('price', sa.Float(), nullable=True))
        if _has_column(bind, 'sale_items', 'price_unit'):
            op.execute("UPDATE sale_items SET price = price_unit WHERE price IS NULL")
    if not _has_column(bind, 'sale_items', 'discount'):
        op.add_column('sale_items', sa.Column('discount', sa.Float(), nullable=True))
        if _has_column(bind, 'sale_items', 'discount_item'):
            op.execute("UPDATE sale_items SET discount = discount_item WHERE discount IS NULL")
        op.execute("UPDATE sale_items SET discount = COALESCE(discount,0)")

    # purchase_items: add cost if missing
    if not _has_column(bind, 'purchase_items', 'cost'):
        op.add_column('purchase_items', sa.Column('cost', sa.Float(), nullable=True))
        if _has_column(bind, 'purchase_items', 'price_unit_cost'):
            op.execute("UPDATE purchase_items SET cost = price_unit_cost WHERE cost IS NULL")
        op.execute("UPDATE purchase_items SET cost = COALESCE(cost,0)")

    # cash_drawers: add new fields if missing
    for col, typ in (
        ('opening_amount', sa.Float()),
        ('closing_amount', sa.Float()),
        ('opening_date', sa.DateTime()),
        ('closing_date', sa.DateTime()),
        ('status', sa.String()),
    ):
        if not _has_column(bind, 'cash_drawers', col):
            op.add_column('cash_drawers', sa.Column(col, typ, nullable=True))
    # default status
    op.execute("UPDATE cash_drawers SET status = COALESCE(status,'open')")

    # kardex_movements
    if not _has_table(bind, 'kardex_movements'):
        op.create_table(
            'kardex_movements',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('product_id', sa.Integer(), sa.ForeignKey('products.id')),
            sa.Column('batch_id', sa.Integer(), sa.ForeignKey('batches.id'), nullable=True),
            sa.Column('movement_type', sa.String(), nullable=False),
            sa.Column('quantity', sa.Integer(), nullable=False),
            sa.Column('stock_after_movement', sa.Integer(), nullable=False),
            sa.Column('movement_date', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP')),
            sa.Column('reference', sa.String(), nullable=True),
        )

    # suspended_sales
    if not _has_table(bind, 'suspended_sales'):
        op.create_table(
            'suspended_sales',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id')),
            sa.Column('customer_id', sa.Integer(), sa.ForeignKey('customers.id'), nullable=True),
            sa.Column('suspension_date', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP')),
            sa.Column('total_amount', sa.Float(), nullable=False),
            sa.Column('notes', sa.String(), nullable=True),
        )
    if not _has_table(bind, 'suspended_sale_items'):
        op.create_table(
            'suspended_sale_items',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('suspended_sale_id', sa.Integer(), sa.ForeignKey('suspended_sales.id')),
            sa.Column('product_id', sa.Integer(), sa.ForeignKey('products.id')),
            sa.Column('batch_id', sa.Integer(), sa.ForeignKey('batches.id')),
            sa.Column('quantity', sa.Integer(), nullable=False),
            sa.Column('price', sa.Float(), nullable=False),
            sa.Column('discount', sa.Float(), server_default='0'),
            sa.Column('subtotal', sa.Float(), nullable=False),
        )


def downgrade() -> None:
    # Non-destructive downgrade placeholder
    pass

