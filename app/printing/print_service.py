from typing import Optional

from PySide6.QtGui import QPainter, QTextOption
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core import user_settings
from app.db.models import SessionLocal, Sale, SaleItem, Product, Payment


def _resolve_printer_name(pref_key: str, fallback_env: str) -> Optional[str]:
    name = user_settings.get(pref_key) or getattr(settings, fallback_env, None)
    return name


def _get_printer_by_name(name: Optional[str]) -> QPrinter:
    printer = QPrinter(QPrinter.HighResolution)
    if name:
        for info in QPrinterInfo.availablePrinters():
            if info.printerName() == name:
                printer.setPrinterName(name)
                break
    return printer


def print_sale_ticket_80mm(sale_id: int) -> bool:
    db: Session = SessionLocal()
    try:
        sale: Sale = db.query(Sale).get(sale_id)
        if not sale:
            return False
        items = sale.sale_items
        pays = sale.payments

        printer_name = _resolve_printer_name("PRINTER_80MM_NAME", "PRINTER_80MM_NAME")
        printer = _get_printer_by_name(printer_name)
        # 80mm roll approx width in points; set a small custom page
        printer.setPaperSize(QPrinter.Custom)
        printer.setPageSizeMM((80, 200))  # height grows; painter handles
        painter = QPainter(printer)
        if not painter.begin(printer):
            return False

        y = 20
        line_h = 18
        opt = QTextOption()
        opt.setWrapMode(QTextOption.NoWrap)

        def draw(text: str, x: int = 10, bold: bool = False):
            nonlocal y
            if bold:
                painter.setFont(painter.font())
            painter.drawText(x, y, text)
            y += line_h

        draw(settings.BOTICA_NAME or "BOTICA", bold=True)
        draw(f"RUC: {settings.BOTICA_RUC}")
        draw(settings.BOTICA_ADDRESS)
        draw(f"Tel: {settings.BOTICA_PHONE}")
        draw("-" * 32)
        draw(f"Venta #{sale.id}")
        draw("Producto        Cant  P.Unit  Subt")
        for it in items:
            prod: Product = it.product
            subtotal = it.subtotal
            draw(f"{prod.name[:12]:12} {it.quantity:>3}  {it.price:>6.2f} {subtotal:>6.2f}")
        draw("-" * 32)
        draw(f"Total: {sale.total_amount:.2f}")
        draw(f"Desc.: {sale.discount_amount:.2f}")
        draw(f"Pagar: {sale.final_amount:.2f}", bold=True)
        for p in pays:
            draw(f"{p.payment_method}: {p.amount:.2f}")
        draw("Gracias por su compra!")

        painter.end()
        return True
    finally:
        db.close()


def print_sale_a4(sale_id: int) -> bool:
    db: Session = SessionLocal()
    try:
        sale: Sale = db.query(Sale).get(sale_id)
        if not sale:
            return False
        items = sale.sale_items
        pays = sale.payments

        printer_name = _resolve_printer_name("PRINTER_A4_NAME", "PRINTER_A4_NAME")
        printer = _get_printer_by_name(printer_name)
        printer.setPaperSize(QPrinter.A4)
        painter = QPainter(printer)
        if not painter.begin(printer):
            return False

        y = 50
        line_h = 22

        def draw(text: str, x: int = 40, bold: bool = False):
            nonlocal y
            painter.drawText(x, y, text)
            y += line_h

        draw(settings.BOTICA_NAME or "BOTICA", bold=True)
        draw(f"RUC: {settings.BOTICA_RUC}")
        draw(settings.BOTICA_ADDRESS)
        draw(f"Tel: {settings.BOTICA_PHONE}")
        draw("=" * 64)
        draw(f"Venta #{sale.id}")
        draw("Producto                      Cant   P.Unit    Subt")
        for it in items:
            prod: Product = it.product
            draw(f"{prod.name[:26]:26}  {it.quantity:>3}   {it.price:>7.2f}  {it.subtotal:>7.2f}")
        draw("-" * 64)
        draw(f"Total: {sale.total_amount:.2f}")
        draw(f"Descuento: {sale.discount_amount:.2f}")
        draw(f"A pagar: {sale.final_amount:.2f}", bold=True)
        for p in pays:
            draw(f"{p.payment_method}: {p.amount:.2f}")
        draw("Gracias por su compra!")

        painter.end()
        return True
    finally:
        db.close()

